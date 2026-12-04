"""Exports OpenPBR materials, as MaterialX in the glTF, baking what that cannot say.

Blender's glTF exporter finds `glTF2ExportUserExtension` here by its name and
calls its hooks, whose names are the exporter's too.
"""

import bpy
import numpy

from . import baking, images, nodes, settings

# As tools/assetc/material_source.zig reads it.
EXTENSION_NAME = "OUSIA_materials_materialx"
EXTENSION_VERSION = 1


class ExportProblems(Exception):
    pass


class glTF2ExportUserExtension:
    # The exporter stops when a hook of a critical extension fails.
    is_critical = True

    def __init__(self):
        self.images = images.Images()
        # What each material, by its full name, reads UVs from: a UV map's
        # name, or "" for the one set to render.
        self.uv_maps = {}
        self.problems = []
        self.frame = None
        self.session = None

    def pre_export_hook(self, export_settings):
        self.frame = bpy.context.scene.frame_current
        if export_settings["gltf_materials"] != "EXPORT":
            return
        if bpy.context.active_object is not None and bpy.context.active_object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        self.session = baking.Session(export_settings)
        self.session.run()
        self.problems += self.session.problems

    def gather_material_hook(self, gltf_material, material, export_settings):
        from io_scene_gltf2.io.com.gltf2_io_extensions import Extension

        name = original(material).name_full
        if self.session is None or name in self.session.refused or self.session.waits(original(material)):
            return
        gltf_material.name = self.session.names.get(material.name, gltf_material.name)
        document = nodes.Document(material, self.session.baked.get(name))
        problems = document.problems + list(document.bakeable.values())
        self.problems += problems
        for warning in document.warnings:
            export_settings["log"].warning(warning, popup=True)
        if not document.found or problems:
            return
        if material.name not in self.session.names:
            self.uv_maps[name] = document.uv_maps | self.session.tile_uv_maps.get(name, set())
        carried = []
        for name, image in document.images.items():
            try:
                carried.append({"file": name, "source": self.images.gather(image, export_settings)})
            except images.Unreadable as problem:
                self.problems.append(f"material '{material.name}': {problem}")
        gltf_material.extensions[EXTENSION_NAME] = Extension(
            name=EXTENSION_NAME,
            extension={"version": EXTENSION_VERSION, "document": document.text(), "images": carried},
            required=False,
        )

    def gather_mesh_hook(self, gltf_mesh, mesh, blender_object, vertex_groups, modifiers, materials, export_settings):
        if self.session is not None:
            gltf_mesh.name = self.session.names.get(mesh.name, gltf_mesh.name)
        slots = numpy.empty(len(mesh.polygons), dtype=numpy.int32)
        mesh.polygons.foreach_get("material_index", slots)
        for slot in numpy.unique(slots):
            material = materials[min(slot, len(materials) - 1)] if materials else None
            if material is not None:
                self.check_uv_maps(mesh, material)

    def check_uv_maps(self, mesh, material):
        for name in sorted(self.uv_maps.get(original(material).name_full, ())):
            layers = mesh.uv_layers
            if not layers or mesh.name in self.session.meshes_without_uvs:
                self.problems.append(f"mesh '{mesh.name}' has no UV map, which material '{material.name}' needs")
            elif name == "" and not layers[0].active_render:
                self.problems.append(f"mesh '{mesh.name}': set its first UV map, '{layers[0].name}', to be the one that renders (the camera icon)")
            elif name not in ("", layers[0].name):
                self.problems.append(f"mesh '{mesh.name}': material '{material.name}' uses the UV map '{name}'; only the first, '{layers[0].name}', is supported")

    def gather_gltf_hook(self, active_scene, scenes, animations, export_settings):
        if not self.problems:
            return
        problems = list(dict.fromkeys(self.problems))
        # The exporter leaves these as they are when a hook fails.
        bpy.context.scene.frame_set(self.frame)
        show(problems)
        raise ExportProblems("; ".join(problems))


def original(material):
    """`material` as the file has it, for one with modifiers applied."""
    return material.original or material


def show(problems):
    """Lists `problems` in a popup once the exporter has returned."""
    if bpy.app.background:
        return

    def draw(menu, context):
        for problem in problems:
            menu.layout.label(text=problem)

    def popup():
        bpy.context.window_manager.popup_menu(draw, title="Nothing was exported", icon="ERROR")

    bpy.app.timers.register(popup, first_interval=0.1)


def register():
    settings.register()


def unregister():
    settings.unregister()
