"""Bakes of a material as one square that repeats."""

import bpy
import numpy

from . import cache, render

# How far past its edge the square is baked, as a part of its size, to see
# whether it repeats, and to cross-fade it.
BORDER = 4
# How far what is past the edge may be from the other side.
SEAM_TOLERANCE = 0.02


def key(material, dependencies, sockets, size, blend_seams):
    fingerprint = cache.Fingerprint()
    fingerprint.add("tile", size, blend_seams, list(sockets), [socket.type for socket in sockets.values()])
    fingerprint.add_nodes(dependencies.nodes, sockets.values())
    return fingerprint.key()


def bake(stage, entry, material, dependencies, sockets, size, blend_seams):
    inputs = render.Inputs(sockets)
    full = size + size // BORDER
    bake_material = render.BakeMaterial(material)
    obj = square(stage, full / size, dependencies.uv_maps, bake_material.material)
    try:
        for names, pixels in stage.bake(obj, bake_material, inputs, full, dependencies.is_sampled):
            colors = pixels[:, :, :3] / numpy.maximum(pixels[:, :, 3:], 1e-6)
            if not blend_seams and not repeats(colors[:, :, : len(names) if names[0] in inputs.numbers else 3], size):
                entry.seams += names
            colors = blended(colors, size) if blend_seams else colors[:size, :size]
            render.store(entry, names, colors, inputs.kind(names[0]))
    finally:
        mesh = obj.data
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
        bake_material.remove()
    entry.store(None)


def square(stage, extent, uv_maps, material):
    """A square whose UVs are its metres, so bumps are as on a surface of one tile a metre."""
    corners = [(0, 0), (extent, 0), (extent, extent), (0, extent)]
    mesh = bpy.data.meshes.new("OusiaTile")
    mesh.from_pydata([(x, y, 0) for x, y in corners], [], [(0, 1, 2, 3)])
    names = sorted(name for name in uv_maps if name)
    for name in names or ["UVMap"]:
        mesh.uv_layers.new(name=name, do_init=False).uv.foreach_set("vector", numpy.ravel(corners))
    baked = mesh.uv_layers.new(name=render.BAKE_LAYER, do_init=False)
    baked.uv.foreach_set("vector", numpy.ravel(corners) / extent)
    mesh.uv_layers[0].active_render = True
    mesh.uv_layers.active = baked
    mesh.materials.append(material)
    obj = bpy.data.objects.new("OusiaTile", mesh)
    stage.scene.collection.objects.link(obj)
    return obj


def repeats(colors, size):
    past = colors.shape[0] - size
    scale = max(float(numpy.abs(colors).max()), 1)
    differences = (colors[size:, :] - colors[:past, :], colors[:, size:] - colors[:, :past])
    return all(float(numpy.abs(difference).mean()) <= SEAM_TOLERANCE * scale for difference in differences)


def blended(colors, size):
    """The square, with what is past each edge faded into the other side."""
    past = colors.shape[0] - size
    at = (numpy.arange(past, dtype=numpy.float32) + 0.5) / past
    weight = (at * at * (3 - 2 * at))[:, None, None]
    rows = colors[:size].copy()
    rows[:past] = colors[size:] * (1 - weight) + rows[:past] * weight
    weight = weight.transpose(1, 0, 2)
    columns = rows[:, :size].copy()
    columns[:, :past] = rows[:, size:] * (1 - weight) + columns[:, :past] * weight
    return columns
