"""Bakes of the materials of one object, on UVs of their own."""

import bpy
import mathutils
import numpy

from . import cache, render

# Of the UVs to bake on, when the author lays them out.
AUTHORED_LAYER = "Bake"
# Pixels between islands.
ISLAND_MARGIN = 8
# Modifiers that move vertices, but leave their Generated coordinates where they were.
DEFORM_MODIFIERS = {
    "ARMATURE",
    "CAST",
    "CLOTH",
    "CORRECTIVE_SMOOTH",
    "CURVE",
    "DISPLACE",
    "HOOK",
    "LAPLACIANDEFORM",
    "LAPLACIANSMOOTH",
    "LATTICE",
    "MESH_CACHE",
    "MESH_DEFORM",
    "NODES",
    "SHRINKWRAP",
    "SIMPLE_DEFORM",
    "SMOOTH",
    "SOFT_BODY",
    "SURFACE_DEFORM",
    "VOLUME_DISPLACE",
    "WARP",
    "WAVE",
}


def applied_modifiers(obj, export_settings):
    """Those of `obj` that the exporter applies to its mesh."""
    if not export_settings["gltf_apply"]:
        return []
    return [modifier for modifier in obj.modifiers if modifier.show_viewport and not (modifier.type == "ARMATURE" and export_settings["gltf_skins"])]


def moves_generated(obj, export_settings):
    return any(modifier.type in DEFORM_MODIFIERS for modifier in applied_modifiers(obj, export_settings))


class Swap:
    """Objects that show a mesh of their own, until `undo`."""

    def __init__(self, export_settings):
        self.export_settings = export_settings
        self.undos = []

    def undo(self):
        while self.undos:
            self.undos.pop()()

    def set(self, owner, name, value):
        before = getattr(owner, name)
        self.undos.append(lambda: setattr(owner, name, before))
        setattr(owner, name, value)

    def mesh(self, obj):
        """A copy of what is exported of `obj`, with its materials."""
        modifiers = applied_modifiers(obj, self.export_settings)
        if not modifiers:
            mesh = obj.data.copy()
            materials = [slot.material for slot in obj.material_slots]
        else:
            kept = [modifier for modifier in obj.modifiers if modifier.show_viewport and modifier not in modifiers]
            for modifier in kept:
                modifier.show_viewport = False
            depsgraph = bpy.context.evaluated_depsgraph_get()
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), preserve_all_data_layers=True, depsgraph=depsgraph)
            for modifier in kept:
                modifier.show_viewport = True
            materials = [material and material.original or None for material in mesh.materials]
            mesh.use_auto_texspace = False
            mesh.texspace_location = obj.data.texspace_location
            mesh.texspace_size = obj.data.texspace_size
        self.undos.append(lambda: bpy.data.meshes.remove(mesh))
        if len(mesh.materials) == 0:
            for material in materials:
                mesh.materials.append(material)
        return mesh, materials

    def show(self, obj, mesh):
        """Makes `obj` show `mesh` as it is, with the mesh's materials."""
        for modifier in applied_modifiers(obj, self.export_settings):
            self.set(modifier, "show_viewport", False)
        before = obj.data
        slots = [(slot.link, slot.material) for slot in obj.material_slots]

        def undo():
            obj.data = before
            for slot, (link, material) in zip(obj.material_slots, slots):
                slot.link = link
                if link == "OBJECT":
                    slot.material = material

        self.undos.append(undo)
        obj.data = mesh
        for slot in obj.material_slots:
            slot.link = "DATA"


class Posed:
    """`obj` on `stage`, as its mesh is, until the end of a `with`."""

    def __init__(self, stage, obj):
        self.stage = stage
        self.obj = obj

    def __enter__(self):
        obj = self.obj
        self.hidden = obj.hide_render, obj.hide_viewport, obj.hide_select
        self.shape = obj.show_only_shape_key, obj.active_shape_key_index
        self.modifiers = [(modifier, modifier.show_render) for modifier in obj.modifiers]
        obj.hide_render = obj.hide_viewport = obj.hide_select = False
        obj.show_only_shape_key = True
        obj.active_shape_key_index = 0
        for modifier in obj.modifiers:
            modifier.show_render = False
        self.stage.scene.collection.objects.link(obj)

    def __exit__(self, *error):
        obj = self.obj
        self.stage.scene.collection.objects.unlink(obj)
        obj.hide_render, obj.hide_viewport, obj.hide_select = self.hidden
        obj.show_only_shape_key, obj.active_shape_key_index = self.shape
        for modifier, show_render in self.modifiers:
            modifier.show_render = show_render


def corners_of(mesh, materials, material):
    """Which corners are of faces with `material`, and which faces."""
    slots = numpy.empty(len(mesh.polygons), dtype=numpy.int32)
    mesh.polygons.foreach_get("material_index", slots)
    sizes = numpy.empty(len(mesh.polygons), dtype=numpy.int32)
    mesh.polygons.foreach_get("loop_total", sizes)
    wanted = numpy.array([other == material for other in materials])
    faces = wanted[numpy.minimum(slots, len(materials) - 1)]
    return numpy.repeat(faces, sizes), faces


def key(obj, mesh, material, dependencies, sockets, size, faces):
    fingerprint = cache.Fingerprint()
    fingerprint.add("unique", size, list(sockets), [socket.type for socket in sockets.values()])
    fingerprint.add_nodes(dependencies.nodes, sockets.values())
    fingerprint.add_mesh(mesh)
    fingerprint.add_array(faces)
    fingerprint.add_array(numpy.array(obj.matrix_world.to_scale(), dtype=numpy.float32))
    if dependencies.object_nodes:
        fingerprint.add(obj.name, obj.pass_index, tuple(obj.color))
        fingerprint.add_matrix(obj.matrix_world)
        fingerprint.add([(name, str(obj[name])) for name in sorted(obj.keys())])
    return fingerprint.key()


def bake(stage, entry, obj, mesh, materials, material, dependencies, sockets, size):
    """Bakes `material` of `obj`, which shows `mesh`."""
    corners, faces = corners_of(mesh, materials, material)
    uvs = authored_uvs(mesh, corners)
    if uvs is None:
        uvs = unwrapped(stage, obj, mesh, corners, faces, size)
    layer = mesh.uv_layers.new(name=render.BAKE_LAYER, do_init=False)
    if layer is None:
        raise render.CannotBake(f"mesh '{obj.name}' has no room for another UV map")
    active = mesh.uv_layers.active.name
    inputs = render.Inputs(sockets)
    bake_material = render.BakeMaterial(material)
    try:
        write_uvs(layer, corners, uvs)
        # Normal bakes take their tangent space from the active UV map, not the one baked to.
        mesh.uv_layers.active = layer
        for i, other in enumerate(materials):
            mesh.materials[i] = bake_material.material if other == material else None
        with Posed(stage, obj):
            for names, pixels in stage.bake(obj, bake_material, inputs, size, dependencies.is_sampled):
                render.store(entry, names, render.filled(pixels), inputs.kind(names[0]))
    finally:
        for i, other in enumerate(materials):
            mesh.materials[i] = other
        mesh.uv_layers.active = mesh.uv_layers[active]
        mesh.uv_layers.remove(mesh.uv_layers[render.BAKE_LAYER])
        bake_material.remove()
    entry.store(uvs)


def authored_uvs(mesh, corners):
    layer = mesh.uv_layers.get(AUTHORED_LAYER)
    if layer is None:
        return None
    uvs = read_uvs(layer)[corners]
    if uvs.min() < -1e-4 or uvs.max() > 1 + 1e-4:
        raise render.CannotBake(f"the UV map '{AUTHORED_LAYER}' goes past 0..1")
    return uvs


def unwrapped(stage, obj, mesh, corners, faces, size):
    """New UVs, with islands as large as they are in the scene."""
    copy = mesh.copy()
    work = bpy.data.objects.new("OusiaUnwrap", copy)
    stage.scene.collection.objects.link(work)
    try:
        work.shape_key_clear()
        copy.transform(mathutils.Matrix.LocRotScale(None, None, obj.matrix_world.to_scale()))
        copy.uv_layers.active = copy.uv_layers[0] if len(copy.uv_layers) else copy.uv_layers.new(name="UVMap")
        for elements in (copy.vertices, copy.edges, copy.polygons):
            elements.foreach_set("hide", numpy.zeros(len(elements), dtype=bool))
        stage.scene.tool_settings.mesh_select_mode = (False, False, True)
        copy.polygons.foreach_set("select", faces)
        stage.select(work)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.smart_project(island_margin=ISLAND_MARGIN / size)
        bpy.ops.object.mode_set(mode="OBJECT")
        return read_uvs(copy.uv_layers.active)[corners]
    finally:
        bpy.data.objects.remove(work)
        bpy.data.meshes.remove(copy)


def read_uvs(layer):
    uvs = numpy.empty(len(layer.uv) * 2, dtype=numpy.float32)
    layer.uv.foreach_get("vector", uvs)
    return uvs.reshape(-1, 2)


def write_uvs(layer, corners, uvs):
    changed = read_uvs(layer)
    changed[corners] = uvs
    layer.uv.foreach_set("vector", changed.ravel())
