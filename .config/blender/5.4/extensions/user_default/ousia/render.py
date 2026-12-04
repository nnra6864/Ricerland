"""Bakes of one surface's inputs, as arrays of numbers, with Cycles."""

import math

import bpy
import numpy

from . import nodes

SAMPLES = 16
# Where nodes trace rays of their own.
SAMPLES_TRACED = 256
# Numbers are baked three to an image.
NUMBERS_PER_IMAGE = 3
BAKE_LAYER = "OusiaBake"

# Inputs that are more than fractions, so they are not clamped to 0..1.
UNBOUNDED = {
    "specular_ior",
    "transmission_depth",
    "transmission_dispersion_abbe_number",
    "subsurface_radius",
    "subsurface_radius_scale",
    "coat_ior",
    "emission_luminance",
    "emission_color",
    "thin_film_thickness",
    "thin_film_ior",
}
# Those that run from -1 to 1.
SIGNED = {"transmission_scatter_anisotropy", "subsurface_scatter_anisotropy"}


class CannotBake(Exception):
    pass


class BakeMaterial:
    """A copy of a material that gives off its inputs as light; free with `remove`."""

    def __init__(self, material):
        self.material = material.copy()
        self.groups = []
        path, shader = find_shader(self.material.node_tree)
        tree = self.material.node_tree
        for name in path:
            group = tree.nodes[name]
            group.node_tree = group.node_tree.copy()
            tree = group.node_tree
            self.groups.append(tree)
        self.tree = tree
        self.shader = tree.nodes[shader.name]
        self.outs = [link.to_socket for link in self.shader.outputs[0].links]
        output = self.material.node_tree.get_output_node("CYCLES")
        for name in ("Volume", "Displacement"):
            for link in list(output.inputs[name].links):
                self.material.node_tree.links.remove(link)
        self.emission = tree.nodes.new("ShaderNodeEmission")
        self.numbers = tree.nodes.new("ShaderNodeCombineColor")
        self.diffuse = tree.nodes.new("ShaderNodeBsdfDiffuse")
        self.target = self.material.node_tree.nodes.new("ShaderNodeTexImage")
        self.material.node_tree.nodes.active = self.target

    def remove(self):
        bpy.data.materials.remove(self.material)
        for group in self.groups:
            bpy.data.node_groups.remove(group)

    def source(self, name):
        socket = next(socket for socket in self.shader.inputs if input_name(socket) == name)
        if socket.is_linked:
            return socket.links[0].from_socket
        # Only a tangent is baked unconnected: the game's, along the UVs that render.
        tangent = self.tree.nodes.new("ShaderNodeTangent")
        tangent.direction_type = "UV_MAP"
        return tangent.outputs[0]

    def show_numbers(self, names):
        for i, socket in enumerate(self.numbers.inputs):
            for link in list(socket.links):
                self.tree.links.remove(link)
            if i < len(names):
                self.tree.links.new(self.source(names[i]), socket)
        self.tree.links.new(self.numbers.outputs[0], self.emission.inputs["Color"])
        self.show(self.emission)

    def show_color(self, name):
        self.tree.links.new(self.source(name), self.emission.inputs["Color"])
        self.show(self.emission)

    def show_normal(self, name):
        self.tree.links.new(self.source(name), self.diffuse.inputs["Normal"])
        self.show(self.diffuse)

    def show(self, shader):
        for socket in self.outs:
            self.tree.links.new(shader.outputs[0], socket)


def input_name(socket):
    return socket.name.lower().replace(" ", "_")


def find_shader(tree):
    """The OpenPBR BSDF node of `tree`'s surface, and the names of the group nodes it is in."""
    output = tree.get_output_node("CYCLES")
    if output is None:
        raise CannotBake("no Material Output node is used by Cycles")
    path = []
    socket = output.inputs["Surface"]
    while socket.is_linked:
        source = socket.links[0].from_socket
        node = source.node
        if node.mute:
            socket = next(link.from_socket for link in node.internal_links if link.to_socket == source)
        elif node.bl_idname == "ShaderNodeBsdfOpenPBR":
            return [group.name for group in path], node
        elif node.bl_idname == "NodeReroute":
            socket = node.inputs[0]
        elif node.bl_idname == "ShaderNodeGroup" and node.node_tree is not None:
            path.append(node)
            inner = next(inside for inside in node.node_tree.nodes if inside.bl_idname == "NodeGroupOutput" and inside.is_active_output)
            socket = next(inside for inside in inner.inputs if inside.identifier == source.identifier)
        elif node.bl_idname == "NodeGroupInput":
            group = path.pop()
            socket = next(outside for outside in group.inputs if outside.identifier == source.identifier)
        else:
            raise CannotBake(f"its OpenPBR BSDF goes through a {node.bl_label} node, so it cannot be baked")
    raise CannotBake("its OpenPBR BSDF cannot be found to bake it")


class Stage:
    """A scene of its own to bake in, which the window shows; free with `close`."""

    def __init__(self):
        self.window = bpy.context.window
        self.shown = self.window.scene
        self.scene = bpy.data.scenes.new("Ousia Bake")
        self.scene.frame_set(self.shown.frame_current)
        self.scene.render.engine = "CYCLES"
        # Falls back to the CPU when no GPU is set up.
        self.scene.cycles.device = "GPU"
        self.scene.cycles.use_denoising = False
        self.scene.cycles.use_adaptive_sampling = False
        self.window.scene = self.scene

    def close(self):
        self.window.scene = self.shown
        bpy.data.scenes.remove(self.scene)

    def select(self, obj):
        layer = self.scene.view_layers[0]
        layer.update()
        for other in layer.objects:
            other.select_set(other == obj, view_layer=layer)
        layer.objects.active = obj

    def bake(self, obj, bake_material, inputs, size, is_sampled):
        """Each of `inputs` as a `size` pixels square array of three channels, by name with the channel."""
        self.select(obj)
        self.scene.cycles.samples = SAMPLES_TRACED if is_sampled else SAMPLES
        image = bpy.data.images.new("OusiaBake", size, size, alpha=True, float_buffer=True, is_data=True)
        bake_material.target.image = image
        try:
            for start in range(0, len(inputs.numbers), NUMBERS_PER_IMAGE):
                names = inputs.numbers[start : start + NUMBERS_PER_IMAGE]
                bake_material.show_numbers(names)
                yield names, self.run(image, "EMIT")
            for name in inputs.colors:
                bake_material.show_color(name)
                yield [name], self.run(image, "EMIT")
            # A tangent bakes as a normal would, in the tangent space of the new UVs.
            for name in inputs.normals + inputs.tangents:
                bake_material.show_normal(name)
                yield [name], self.run(image, "NORMAL")
        finally:
            bpy.data.images.remove(image)

    def run(self, image, kind):
        bpy.ops.object.bake(type=kind, normal_space="TANGENT", target="IMAGE_TEXTURES", margin=0, use_clear=True, uv_layer=BAKE_LAYER)
        width, height = image.size
        pixels = numpy.empty(width * height * 4, dtype=numpy.float32)
        image.pixels.foreach_get(pixels)
        return pixels.reshape(height, width, 4)


class Inputs:
    """The names of a shader's inputs to bake."""

    def __init__(self, sockets):
        self.numbers = [name for name, socket in sockets.items() if socket.type == "VALUE"]
        self.colors = [name for name, socket in sockets.items() if socket.type == "RGBA"]
        self.normals = [name for name, socket in sockets.items() if socket.type == "VECTOR" and not nodes.is_tangent(name)]
        self.tangents = [name for name in sockets if nodes.is_tangent(name)]

    def kind(self, name):
        """What `store` makes of input `name`."""
        for kind in ("numbers", "colors", "normals", "tangents"):
            if name in getattr(self, kind):
                return kind
        raise KeyError(name)


def filled(pixels):
    """The colours of `pixels`, spread out over where nothing was baked."""
    weight = pixels[:, :, 3:]
    if not numpy.any(weight):
        raise CannotBake("nothing of it was baked; its faces have no area")
    levels = [(pixels[:, :, :3], weight)]
    # Halves until one pixel is left, which covers everything, so sizes are powers of two.
    while levels[-1][1].shape[0] > 1:
        levels.append(tuple(halved(level) for level in levels[-1]))
    color = levels[-1][0] / levels[-1][1]
    for total, weight in reversed(levels[:-1]):
        color = numpy.repeat(numpy.repeat(color, 2, axis=0), 2, axis=1)
        numpy.divide(total, weight, out=color, where=weight > 0)
    return color


def halved(level):
    return level[0::2, 0::2] + level[1::2, 0::2] + level[0::2, 1::2] + level[1::2, 1::2]


def store(entry, names, colors, kind):
    """Adds the arrays of `colors` that `names`, of `Inputs.kind`, were baked to."""
    if kind == "normals":
        store_normal(entry, names[0], colors)
    elif kind == "tangents":
        store_tangent(entry, names[0], colors)
    elif kind == "colors":
        values, scale = in_range(names[0], colors)
        encoded = to_bytes(to_srgb(values))
        if is_flat(encoded):
            entry.add_constant(names[0], [flat_value(values[:, :, i], encoded[:, :, i]) * scale for i in range(3)])
        else:
            file = f"{names[0]}.png"
            entry.images[file] = encoded
            entry.add_image(names[0], file, scale=scale, is_srgb=True)
    else:
        store_numbers(entry, names, colors)


def store_numbers(entry, names, colors):
    file = f"{'_'.join(names)}.png"
    encoded = numpy.zeros(colors.shape, dtype=numpy.uint8)
    for i, name in enumerate(names):
        values, scale = in_range(name, colors[:, :, i])
        encoded[:, :, i] = to_bytes(values)
        if is_flat(encoded[:, :, i : i + 1]):
            entry.add_constant(name, [flat_value(values, encoded[:, :, i]) * scale])
            encoded[:, :, i] = 0
        else:
            entry.add_image(name, file, channel=i, scale=scale)
            entry.images[file] = encoded


def store_normal(entry, name, colors):
    vectors = colors * 2 - 1
    vectors /= numpy.maximum(numpy.linalg.norm(vectors, axis=2, keepdims=True), 1e-6)
    encoded = to_bytes(vectors * 0.5 + 0.5)
    if is_flat(encoded):
        entry.add_constant(name, [0, 0, 1])
        return
    file = f"{name}.png"
    entry.images[file] = encoded
    entry.add_image(name, file)


def store_tangent(entry, name, colors):
    """As a direction in the image's red and green, or the angle all of it has from +U."""
    directions = colors[:, :, :2] * 2 - 1
    lengths = numpy.linalg.norm(directions, axis=2, keepdims=True)
    # A normal bake clears what no face covers to (0, 0, 1), which has no direction; the faces' fill it in.
    known = (lengths > 0.5).astype(numpy.float32)
    weighted = numpy.dstack([directions / numpy.maximum(lengths, 1e-6) * known, numpy.zeros_like(known), known])
    directions = filled(weighted)[:, :, :2]
    directions /= numpy.maximum(numpy.linalg.norm(directions, axis=2, keepdims=True), 1e-6)
    encoded = to_bytes(directions * 0.5 + 0.5)
    if is_flat(encoded):
        mean = directions.mean(axis=(0, 1))
        entry.add_constant(name, [math.atan2(mean[1], mean[0])])
        return
    file = f"{name}.png"
    entry.images[file] = numpy.dstack([encoded, numpy.full(encoded.shape[:2], 128, dtype=numpy.uint8)])
    entry.add_image(name, file)


def in_range(name, values):
    """`values` as fractions, and what to multiply them by."""
    low, high = float(values.min()), float(values.max())
    if name in SIGNED and low < 0:
        if high > 0.01:
            raise CannotBake(f"{name} is both above and below 0, which an image cannot hold")
        return numpy.clip(-values, 0, 1), -1
    scale = max(high, 1) if name in UNBOUNDED else 1
    return numpy.clip(values / scale, 0, 1), scale


def is_flat(encoded):
    return bool(numpy.all(numpy.ptp(encoded, axis=(0, 1)) <= 1))


def flat_value(values, encoded):
    """The value they all have; exactly 0 or 1 where it rounds to that, as both mean more."""
    low = int(encoded.min())
    return low // 255 if low == encoded.max() and low in (0, 255) else float(values.mean())


def to_bytes(values):
    return numpy.rint(numpy.clip(values, 0, 1) * 255).astype(numpy.uint8)


def to_srgb(values):
    return numpy.where(values <= 0.0031308, values * 12.92, 1.055 * numpy.maximum(values, 0.0031308) ** (1 / 2.4) - 0.055)
