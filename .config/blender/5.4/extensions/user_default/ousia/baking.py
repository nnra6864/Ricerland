"""Bakes what cannot be exported, before the exporter runs, and shows it the results."""

from pathlib import Path

import bpy
import numpy

from . import cache, nodes, render, tile, unique
from .dependencies import Dependencies, is_animated

# The folder maps are exported to, and the property an entity has.
MAPS_FOLDER = "maps"
ENTITY_PROPERTY = "class"


class Job:
    """One material's inputs to bake."""

    def __init__(self, sockets):
        self.sockets = sockets
        self.dependencies = Dependencies(sockets.values())


class Group:
    """Objects that can share one mesh, with the materials of it to bake."""

    def __init__(self):
        self.objects = []
        # `Job`s by material.
        self.jobs = {}
        # The mesh the objects show for the export, and its materials.
        self.mesh = None
        self.materials = []


class Session:
    """Everything baked for one export. Free with `close`, however the export ends."""

    def __init__(self, export_settings):
        self.export_settings = export_settings
        self.log = export_settings["log"]
        self.problems = []
        self.documents = {}
        # Materials, by full name, that cannot be baked, of which `problems` says why.
        self.refused = set()
        self.tiles = {}
        self.uniques = {}
        # Of the materials exported, by full name: what they were baked to.
        self.baked = {}
        # UV maps that a tile's bake reads, as `nodes.Document.uv_maps`.
        self.tile_uv_maps = {}
        # Of copies: the names of what they are copies of.
        self.names = {}
        # Names of meshes whose UV map the bake made.
        self.meshes_without_uvs = set()
        self.swap = unique.Swap(export_settings)
        self.stage = None
        self.count = 0

    def close(self):
        from io_scene_gltf2.blender.exp import cache as exporter_cache

        if self.close in exporter_cache._reset_functions:
            exporter_cache._reset_functions.remove(self.close)
        self.swap.undo()
        if self.stage is not None:
            self.stage.close()
            self.stage = None

    def run(self):
        from io_scene_gltf2.blender.exp import cache as exporter_cache

        # The exporter calls these once it is done, even when it fails.
        exporter_cache._reset_functions.append(self.close)
        try:
            self.plan()
            if not self.problems and (self.tiles or self.uniques):
                cache.remove_old()
                self.bake()
        except BaseException:
            self.close()
            raise

    def plan(self):
        exported = Exported(self.export_settings)
        is_map = exports_map(self.export_settings)
        for obj in exported.objects:
            for material, mesh in used_materials(obj, self.export_settings):
                self.plan_material(material, mesh, obj, obj in exported.instancers, is_map)
        for material in exported.instance_materials:
            self.plan_material(material, None, None, True, is_map)

    def waits(self, material):
        """Whether `material` was to be baked, but other problems came first."""
        planned = material in self.tiles or any(material in jobs for jobs in self.uniques.values())
        return planned and material.name_full not in self.baked and bool(self.problems)

    def document(self, material):
        if material.name_full not in self.documents:
            self.documents[material.name_full] = nodes.Document(material)
        return self.documents[material.name_full]

    def plan_material(self, material, mesh, obj, makes_instances, is_map):
        document = self.document(material)
        mode = material.ousia.bake_mode
        if not document.found or mode == "OFF" or material.name_full in self.refused:
            return
        if document.problems:
            self.refuse(material, document.problems)
        elif mode == "TILE":
            if document.bakeable and material not in self.tiles:
                self.plan_tile(material, document)
        elif document.bakeable or not reads_first_uvs(document, mesh):
            self.plan_unique(material, document, obj, makes_instances, is_map)

    def refuse(self, material, reasons):
        self.refused.add(material.name_full)
        for reason in reasons:
            prefix = f"material '{material.name}': "
            self.problems.append(reason if reason.startswith(prefix) else prefix + reason)

    def plan_tile(self, material, document):
        sockets = {}
        problems = []
        for name, socket in nodes.used_inputs(document.shader):
            if nodes.is_tangent(name) and name in document.bakeable:
                problems.append(f"{socket.name}: a Tile follows the UVs, and this tangent does not; disconnect it, connect a Tangent node set to UV Map, or set the material to Unique")
            elif name in document.bakeable or (is_image_input(socket) and is_placed(socket)):
                sockets[name] = socket
        problems += self.input_problems(material, sockets)
        for name, socket in sockets.items():
            found = Dependencies([socket])
            for label in dict.fromkeys(found.object_nodes + found.mesh_nodes):
                problems.append(f"{socket.name}: the {label} differs between objects, so it cannot be a Tile; use UVs, or set the material to Unique")
        if problems:
            self.refuse(material, problems)
        else:
            self.tiles[material] = Job(sockets)

    def plan_unique(self, material, document, obj, makes_instances, is_map):
        problems = []
        if is_map and material.ousia.bake_mode == "AUTO":
            names = ", ".join(socket.name for name, socket in nodes.used_inputs(document.shader) if name in document.bakeable)
            problems.append(f"{names or 'its UV map'} must be baked; on a map, pick Tile, Unique, or Off in the material's Ousia panel")
        elif obj is None:
            problems.append("it is on geometry node instances, which cannot be baked; realize them, or set the material to Tile")
        elif obj.type != "MESH":
            problems.append(f"'{obj.name}' is not a mesh, so it cannot be baked; convert it, or set the material to Tile")
        elif obj.library is not None:
            problems.append(f"'{obj.name}' is linked from another file, so it cannot be baked; make it local, or set the material to Tile")
        elif makes_instances:
            problems.append(f"'{obj.name}' makes instances, so it cannot be baked; realize them, or set the material to Tile")
        # Tangents too, as they would follow the new UVs.
        sockets = {name: socket for name, socket in nodes.used_inputs(document.shader) if is_image_input(socket) or nodes.is_tangent(name)}
        problems += self.input_problems(material, sockets)
        job = Job(sockets)
        if job.dependencies.reads_generated and obj is not None and unique.moves_generated(obj, self.export_settings):
            problems.append(f"'{obj.name}' is deformed by modifiers, which Generated coordinates do not follow; use others, or apply the modifiers")
        if job.dependencies.reads_colors and self.export_settings.get("gltf_vertex_color") == "ACTIVE":
            problems.append("its vertex colours would be exported as well as baked; set Use Vertex Color to Material in the export settings")
        if problems:
            self.refuse(material, problems)
        else:
            self.uniques.setdefault(obj, {})[material] = job

    def input_problems(self, material, sockets):
        if is_animated(material.node_tree):
            return ["its nodes are animated, so it cannot be baked"]
        try:
            render.find_shader(material.node_tree)
        except render.CannotBake as problem:
            return [str(problem)]
        return [f"{socket.name}: {reason}" for socket in sockets.values() for reason in dict.fromkeys(Dependencies([socket]).refused)]

    def groups(self):
        """The objects of `uniques`, with those alike together."""
        groups = {}
        for obj, jobs in self.uniques.items():
            key = obj
            if not unique.applied_modifiers(obj, self.export_settings) and not any(job.dependencies.object_nodes for job in jobs.values()):
                scale = tuple(round(value, 5) for value in obj.matrix_world.to_scale())
                key = (obj.data, scale, tuple(slot.material for slot in obj.material_slots))
            group = groups.setdefault(key, Group())
            group.objects.append(obj)
            group.jobs = jobs
        return list(groups.values())

    def bake(self):
        manager = bpy.context.window_manager
        groups = self.groups()
        # The meshes come first, as they need the scene the objects are in.
        for group in groups:
            self.copy_mesh(group)
        for group in groups:
            for obj in group.objects:
                self.swap.show(obj, group.mesh)
        manager.progress_begin(0, len(self.tiles) + sum(len(group.jobs) for group in groups))
        try:
            for material, job in self.tiles.items():
                self.attempt(material, self.bake_tile, material, job)
            for group in groups:
                self.bake_group(group)
        finally:
            manager.progress_end()
            if self.stage is not None:
                self.stage.close()
                self.stage = None

    def attempt(self, material, bake, *args):
        try:
            return bake(*args)
        except render.CannotBake as problem:
            self.refuse(material, [str(problem)])
            return None
        finally:
            self.count += 1
            bpy.context.window_manager.progress_update(self.count)

    def opened_stage(self):
        if self.stage is None:
            if not hasattr(bpy.types.Scene, "cycles"):
                raise render.CannotBake("baking needs the Cycles add-on; enable it in the preferences")
            self.stage = render.Stage()
        return self.stage

    def bake_tile(self, material, job):
        settings = material.ousia
        size = int(settings.bake_size)
        entry = cache.Entry(tile.key(material, job.dependencies, job.sockets, size, settings.blend_seams))
        baked = entry.load(material.name)
        if baked is None:
            tile.bake(self.opened_stage(), entry, material, job.dependencies, job.sockets, size, settings.blend_seams)
            baked = entry.load(material.name)
        if baked.seams:
            self.log.warning(f"material '{material.name}': its tile has visible seams; tick Blend Seams, or make what it is made from repeat every 1 in UV", popup=True)
        self.baked[material.name_full] = baked.inputs
        self.tile_uv_maps[material.name_full] = job.dependencies.uv_maps

    def copy_mesh(self, group):
        original = group.objects[0].data
        group.mesh, group.materials = self.swap.mesh(group.objects[0])
        self.names[group.mesh.name] = original.name
        if not group.mesh.uv_layers:
            self.meshes_without_uvs.add(group.mesh.name)
            group.mesh.uv_layers.new(name="UVMap")

    def bake_group(self, group):
        mesh = group.mesh
        shown = list(group.materials)
        # The bakes still read the old ones.
        uvs = unique.read_uvs(mesh.uv_layers[0])
        for material, job in group.jobs.items():
            baked = self.attempt(material, self.bake_unique, group, material, job)
            if baked is None:
                continue
            corners, _ = unique.corners_of(mesh, group.materials, material)
            uvs[corners] = baked.uvs
            copy = material.copy()
            self.swap.undos.append(lambda copy=copy: bpy.data.materials.remove(copy))
            self.names[copy.name] = material.name
            self.baked[copy.name_full] = baked.inputs
            shown = [copy if other == material else other for other in shown]
        mesh.uv_layers[0].uv.foreach_set("vector", uvs.ravel())
        for i, material in enumerate(shown):
            mesh.materials[i] = material

    def bake_unique(self, group, material, job):
        obj, mesh, materials = group.objects[0], group.mesh, group.materials
        size = int(material.ousia.bake_size)
        _, faces = unique.corners_of(mesh, materials, material)
        entry = cache.Entry(unique.key(obj, mesh, material, job.dependencies, job.sockets, size, faces))
        baked = entry.load(material.name)
        if baked is None:
            unique.bake(self.opened_stage(), entry, obj, mesh, materials, material, job.dependencies, job.sockets, size)
            baked = entry.load(material.name)
        return baked


def is_image_input(socket):
    """Whether `socket` is something a bake can make an image of."""
    return nodes.can_bake(socket) and not nodes.is_constant(socket)


def is_placed(socket):
    return any(node.bl_idname in ("ShaderNodeMapping", "ShaderNodeVectorMath") for node in Dependencies([socket]).nodes)


def reads_first_uvs(document, mesh):
    """Whether `document` reads only `mesh`'s first UV map, the only one supported. Having none is another problem."""
    if mesh is None or not mesh.uv_layers:
        return True
    first = mesh.uv_layers[0]
    return all(name == first.name or (name == "" and first.active_render) for name in document.uv_maps)


class Exported:
    """What the exporter will export."""

    def __init__(self, export_settings):
        from io_scene_gltf2.blender.exp.tree import VExportNode, VExportTree

        self.objects = []
        # Objects that make geometry node instances, and the instances' materials.
        self.instancers = set()
        self.instance_materials = {}
        shown = bpy.context.window.scene
        is_whole_file = export_settings["gltf_collection"] == "" and not export_settings["gltf_active_scene"]
        for scene in bpy.data.scenes if is_whole_file else [shown]:
            tree = VExportTree(dict(export_settings))
            tree.construct(scene)
            tree.filter()
            for node in tree.nodes.values():
                if node.blender_type != VExportNode.BONE:
                    self.add(node.blender_object, node)
        bpy.context.window.scene = shown

    def add(self, obj, node):
        if obj is None and isinstance(node.data, bpy.types.Mesh):
            self.instancers.add(node.original_object)
            self.instance_materials.update((material.original, None) for material in node.data.materials if material is not None)
        elif isinstance(obj, bpy.types.Object) and obj.type in ("MESH", "CURVE", "SURFACE", "FONT") and obj not in self.objects:
            self.objects.append(obj)


def exports_map(export_settings):
    if Path(export_settings["gltf_filepath"]).parent.name == MAPS_FOLDER:
        return True
    return any(ENTITY_PROPERTY in obj for obj in bpy.context.scene.objects)


def used_materials(obj, export_settings):
    """The materials with faces of `obj`, each with its mesh, if it is one."""
    if obj.type != "MESH":
        return [(slot.material, None) for slot in obj.material_slots if slot.material is not None]
    if unique.applied_modifiers(obj, export_settings):
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        materials = [material and material.original for material in mesh.materials]
    else:
        mesh = obj.data
        materials = [slot.material for slot in obj.material_slots]
    if not materials or not mesh.polygons:
        return []
    slots = numpy.empty(len(mesh.polygons), dtype=numpy.int32)
    mesh.polygons.foreach_get("material_index", slots)
    found = dict.fromkeys(materials[min(slot, len(materials) - 1)] for slot in numpy.unique(slots))
    return [(material, mesh) for material in found if material is not None]
