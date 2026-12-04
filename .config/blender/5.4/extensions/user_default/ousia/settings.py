"""What each material says about its bakes, and the panel to set it in."""

import bpy

BAKE_MODES = (
    ("AUTO", "Auto", "Unique on models. A map stops and asks for one of the others"),
    ("TILE", "Tile", "One square that repeats, shared by every object"),
    ("UNIQUE", "Unique", "Images of their own for each object, on new UVs"),
    ("OFF", "Off", "Never; what cannot be exported stops the export"),
)
BAKE_SIZES = tuple((str(size), str(size), f"{size} * {size} pixels") for size in (128, 256, 512, 1024, 2048, 4096))


class OusiaMaterialSettings(bpy.types.PropertyGroup):
    bake_mode: bpy.props.EnumProperty(name="Bake", description="How inputs that cannot be exported as they are get baked", items=BAKE_MODES, default="AUTO")
    bake_size: bpy.props.EnumProperty(name="Resolution", description="Size of the baked images", items=BAKE_SIZES, default="1024")
    blend_seams: bpy.props.BoolProperty(name="Blend Seams", description="Cross-fades a tile's edges, so one that does not repeat by itself does", default=False)


class MATERIAL_PT_ousia(bpy.types.Panel):
    bl_label = "Ousia"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "material"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return context.material is not None and has_shader(context.material.node_tree)

    def draw(self, context):
        settings = context.material.ousia
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(settings, "bake_mode")
        column = layout.column()
        column.active = settings.bake_mode != "OFF"
        column.prop(settings, "bake_size")
        if settings.bake_mode == "TILE":
            column.prop(settings, "blend_seams")


def has_shader(tree):
    if tree is None:
        return False
    return any(node.bl_idname == "ShaderNodeBsdfOpenPBR" or (node.bl_idname == "ShaderNodeGroup" and has_shader(node.node_tree)) for node in tree.nodes)


def register():
    bpy.utils.register_class(OusiaMaterialSettings)
    bpy.utils.register_class(MATERIAL_PT_ousia)
    bpy.types.Material.ousia = bpy.props.PointerProperty(type=OusiaMaterialSettings)


def unregister():
    del bpy.types.Material.ousia
    bpy.utils.unregister_class(MATERIAL_PT_ousia)
    bpy.utils.unregister_class(OusiaMaterialSettings)
