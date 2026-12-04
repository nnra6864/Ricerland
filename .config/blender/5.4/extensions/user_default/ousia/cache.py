"""Bakes kept between exports, in the add-on's user folder, by what they were made from."""

import hashlib
import json
import math
import os
import shutil
import struct
import time
import zlib
from pathlib import Path

import bpy
import numpy

# Changed when bakes of the same things come out differently.
VERSION = 2
KEPT_SECONDS = 90 * 24 * 3600
RESULTS_FILE = "results.json"
UVS_FILE = "uvs.npy"


def folder():
    try:
        return Path(bpy.utils.extension_path_user(__package__, path="bakes", create=True))
    except ValueError:
        # Not installed as an extension.
        return Path(bpy.utils.user_resource("DATAFILES", path="ousia/bakes", create=True))


def remove_old():
    """Removes bakes no export has used for a long time."""
    oldest = time.time() - KEPT_SECONDS
    for entry in folder().iterdir():
        if entry.is_dir() and entry.stat().st_mtime < oldest:
            shutil.rmtree(entry, ignore_errors=True)


class BakedImage:
    """A PNG of the cache, exported in place of a Blender image."""

    def __init__(self, path, name, is_srgb):
        self.path = path
        self.name = name
        self.is_srgb = is_srgb


class BakedInput:
    """What an input was baked to: the same value everywhere, or an image times `scale`."""

    def __init__(self, constant=None, image=None, channel=0, scale=1):
        self.constant = constant
        self.image = image
        self.channel = channel
        self.scale = scale


class Bake:
    def __init__(self, inputs, uvs, seams):
        # `BakedInput`s by name.
        self.inputs = inputs
        # What they were baked on, of the material's corners, if not a tile.
        self.uvs = uvs
        self.seams = seams


class Entry:
    """The place of one bake, which `key` stands for."""

    def __init__(self, key):
        self.path = folder() / key
        self.results = {}
        self.images = {}
        # Inputs that do not repeat, of a tile.
        self.seams = []

    def load(self, material_name):
        """The `Bake` stored, or None if it is not baked yet."""
        try:
            stored = json.loads((self.path / RESULTS_FILE).read_text())
            uvs = numpy.load(self.path / UVS_FILE) if (self.path / UVS_FILE).exists() else None
        except (OSError, ValueError):
            return None
        os.utime(self.path)
        images = {}
        inputs = {}
        for name, result in stored["inputs"].items():
            if "constant" in result:
                inputs[name] = BakedInput(constant=result["constant"])
                continue
            file = result["file"]
            if file not in images:
                images[file] = BakedImage(self.path / file, f"{material_name}_{Path(file).stem}", result["is_srgb"])
            inputs[name] = BakedInput(image=images[file], channel=result["channel"], scale=result["scale"])
        return Bake(inputs, uvs, stored["seams"])

    def add_constant(self, name, values):
        self.results[name] = {"constant": [float(value) for value in values]}

    def add_image(self, name, file, channel=0, scale=1, is_srgb=False):
        self.results[name] = {"file": file, "channel": channel, "scale": float(scale), "is_srgb": is_srgb}

    def store(self, uvs):
        """Writes what was added. The results come last, so one left half written is baked again."""
        shutil.rmtree(self.path, ignore_errors=True)
        self.path.mkdir(parents=True)
        for file, pixels in self.images.items():
            (self.path / file).write_bytes(png(pixels))
        if uvs is not None:
            numpy.save(self.path / UVS_FILE, uvs)
        (self.path / RESULTS_FILE).write_text(json.dumps({"inputs": self.results, "seams": self.seams}))


def png(pixels):
    """8-bit RGB `pixels`, with Blender's bottom row first, as a PNG."""
    height, width, _ = pixels.shape
    rows = numpy.zeros((height, 1 + width * 3), dtype=numpy.uint8)
    rows[:, 1:] = pixels[::-1].reshape(height, -1)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows.tobytes(), 6)) + chunk(b"IEND", b"")


class Fingerprint:
    """A hash of everything a bake is made from."""

    def __init__(self):
        self.hash = hashlib.sha256()
        self.add(VERSION, bpy.app.version_string, bpy.app.build_hash)

    def key(self):
        return self.hash.hexdigest()[:40]

    def add(self, *values):
        for value in values:
            self.hash.update(repr(value).encode() + b"\0")

    def add_array(self, array):
        self.add(array.shape, array.dtype.str)
        if array.dtype == numpy.float32 and array.size > 0:
            array = steps(array)
        self.hash.update(array.tobytes())

    def add_matrix(self, matrix):
        self.add_array(numpy.array(matrix, dtype=numpy.float32))

    def add_nodes(self, nodes, sockets):
        """`nodes`, and what feeds `sockets`, with the nodes' names left out."""
        index = {node.name: i for i, node in enumerate(nodes)}
        for socket in sockets:
            self.add(socket.name, [source_of(link, index) for link in socket.links])
        for node in nodes:
            self.add(node.bl_idname)
            for prop in node.bl_rna.properties:
                if prop.identifier not in bpy.types.Node.bl_rna.properties:
                    self.add_property(node, prop)
            for socket in node.inputs:
                self.add(socket.identifier, [source_of(link, index) for link in socket.links])
                if hasattr(socket, "default_value"):
                    self.add_value(socket.default_value)
            # What Value and Color nodes hold.
            for socket in node.outputs:
                if hasattr(socket, "default_value"):
                    self.add_value(socket.default_value)

    def add_property(self, owner, prop):
        if prop.identifier == "rna_type":
            return
        self.add(prop.identifier)
        value = getattr(owner, prop.identifier)
        if prop.type == "COLLECTION":
            self.add(len(value))
            for item in value:
                self.add_struct(item)
        else:
            self.add_value(value)

    def add_value(self, value):
        if isinstance(value, bpy.types.Image):
            self.add_image(value)
        elif isinstance(value, bpy.types.Object):
            self.add(value.name)
            self.add_matrix(value.matrix_world)
        elif isinstance(value, bpy.types.ID):
            self.add(value.name_full)
        elif isinstance(value, bpy.types.bpy_struct):
            self.add_struct(value)
        elif hasattr(value, "__len__") and not isinstance(value, (str, set)):
            self.add([item if isinstance(item, (int, float, bool)) else tuple(item) for item in value])
        else:
            self.add(sorted(value) if isinstance(value, set) else value)

    def add_struct(self, value):
        for prop in value.bl_rna.properties:
            self.add_property(value, prop)

    def add_image(self, image):
        self.add(image.name, image.source, image.alpha_mode, image.colorspace_settings.name, tuple(image.size))
        path = Path(bpy.path.abspath(image.filepath_raw, library=image.library))
        if image.is_dirty or image.source != "FILE":
            pixels = numpy.empty(len(image.pixels), dtype=numpy.float32)
            image.pixels.foreach_get(pixels)
            self.add_array(pixels)
        elif image.packed_file is not None:
            self.hash.update(image.packed_file.data)
        elif path.is_file():
            self.hash.update(path.read_bytes())

    def add_mesh(self, mesh):
        """Everything of `mesh` a material can read."""
        slots = numpy.empty(len(mesh.polygons), dtype=numpy.int32)
        mesh.polygons.foreach_get("material_index", slots)
        self.add_array(slots)
        sizes = numpy.empty(len(mesh.polygons), dtype=numpy.int32)
        mesh.polygons.foreach_get("loop_total", sizes)
        self.add_array(sizes)
        normals = numpy.empty(len(mesh.loops) * 3, dtype=numpy.float32)
        mesh.corner_normals.foreach_get("vector", normals)
        self.add_array(normals)
        for attribute in sorted(mesh.attributes, key=lambda attribute: attribute.name):
            self.add(attribute.name, attribute.domain, attribute.data_type)
            if len(attribute.data) > 0:
                self.add_attribute(attribute)
        for layer in mesh.uv_layers:
            self.add(layer.name, layer.active_render)
        for place in (mesh.texspace_location, mesh.texspace_size):
            self.add_array(numpy.array(place, dtype=numpy.float32))

    def add_attribute(self, attribute):
        field = next(prop.identifier for prop in attribute.data[0].bl_rna.properties if prop.identifier in ("value", "vector", "color"))
        prop = attribute.data[0].bl_rna.properties[field]
        if prop.type == "STRING":
            self.add([item.value for item in attribute.data])
            return
        kind = {"FLOAT": numpy.float32, "INT": numpy.int32, "BOOLEAN": bool}[prop.type]
        values = numpy.empty(len(attribute.data) * max(prop.array_length, 1), dtype=kind)
        attribute.data.foreach_get(field, values)
        self.add_array(values)


def steps(array):
    """`array` in small steps, as modifiers do not give exactly the same numbers each time."""
    # Not a round number, so that the numbers people use are not between two steps.
    largest = max(float(numpy.abs(array).max()) * 0.7310585, 1)
    step = 0.7310585e-5 * 2.0 ** math.ceil(math.log2(largest))
    return numpy.rint(numpy.nan_to_num(array) / step).astype(numpy.int64)


def source_of(link, index):
    return index[link.from_node.name], link.from_socket.identifier
