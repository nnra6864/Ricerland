"""A material's nodes as MaterialX, of the kind tools/assetc/materialx.zig reads.

Nodes that cannot be written are problems, never left out: a material that
exports is the one seen in Cycles.
"""

import math
import xml.etree.ElementTree as ElementTree

import bpy

from . import images

VERSION = "1.39"

# Parts of OpenPBR whose other inputs say nothing when their weight is 0.
PART_WEIGHTS = {
    "transmission_": "transmission_weight",
    "subsurface_": "subsurface_weight",
    "fuzz_": "fuzz_weight",
    "coat_": "coat_weight",
    "geometry_coat_": "coat_weight",
    "thin_film_": "thin_film_weight",
    "emission_color": "emission_luminance",
}

# The anisotropy each tangent turns; a tangent says nothing without it.
TANGENT_ANISOTROPY = {
    "geometry_tangent": "specular_roughness_anisotropy",
    "geometry_coat_tangent": "coat_roughness_anisotropy",
}

WRAP_MODES = {"REPEAT": "periodic", "EXTEND": "clamp", "MIRROR": "mirror"}
CHANNELS = {"Red": 0, "Green": 1, "Blue": 2, "X": 0, "Y": 1, "Z": 2}
VECTOR_MATH = {"ADD": "add", "SUBTRACT": "subtract", "MULTIPLY": "multiply", "DIVIDE": "divide"}


class Problem(Exception):
    pass


class Document:
    """MaterialX of `material`, if it is made with an OpenPBR BSDF node.

    Inputs in `baked`, by name, are read from what was baked instead.
    """

    def __init__(self, material, baked=None):
        # Whether an OpenPBR BSDF node is the material's surface.
        self.found = False
        # That node, in `inline`.
        self.shader = None
        self.images = {}
        self.baked = baked or {}
        # Names of the UV maps read, with "" for the one set to render.
        self.uv_maps = set()
        self.problems = []
        # Those that go away when the input, whose name each is under, is baked.
        self.bakeable = {}
        self.warnings = []
        self.material = material
        self.root = ElementTree.Element("materialx", version=VERSION)
        self.written = {}
        # Groups, reroutes, muted nodes, and constant math are worked out in
        # it. Its nodes are gone once it is.
        self.inline = bpy.types.InlineShaderNodes.from_material(material)
        tree = self.inline.node_tree
        output = next((node for node in tree.nodes if node.bl_idname == "ShaderNodeOutputMaterial" and node.inputs["Surface"].is_linked), None)
        if output is None:
            return
        shader = output.inputs["Surface"].links[0].from_node
        if shader.bl_idname == "ShaderNodeBsdfOpenPBR":
            self.found = True
            self.shader = shader
            self.write_shader(shader)
            for name in ("Volume", "Displacement"):
                if output.inputs[name].is_linked:
                    self.warn(f"{name} is not exported")
        elif any(node.bl_idname == "ShaderNodeBsdfOpenPBR" for node in tree.nodes):
            self.problems.append(f"material '{material.name}': its OpenPBR BSDF goes through a {shader.bl_label} node; it must be the only shader")

    def text(self):
        return ElementTree.tostring(self.root, encoding="unicode")

    def warn(self, message):
        self.warnings.append(f"material '{self.material.name}': {message}")

    def write_shader(self, shader):
        if bpy.data.colorspace.working_space != "Linear Rec.709":
            self.problems.append("the file's working space must be Linear Rec.709")
        surface = ElementTree.Element("open_pbr_surface", name="surface", type="surfaceshader")
        for name, socket in used_inputs(shader):
            try:
                if name in self.baked:
                    self.write_baked(surface, name, socket)
                else:
                    self.write_input(surface, name, socket)
            except (Problem, images.Unreadable) as problem:
                message = f"material '{self.material.name}': {socket.name}: {problem}"
                if can_bake(socket):
                    self.bakeable[name] = message
                else:
                    self.problems.append(message)
        self.root.append(surface)
        material = ElementTree.SubElement(self.root, "surfacematerial", name="material", type="material")
        ElementTree.SubElement(material, "input", name="surfaceshader", type="surfaceshader", nodename="surface")

    def write_input(self, surface, name, socket):
        if socket.type == "VECTOR":
            if not socket.is_linked:
                # The game's tangent follows the UVs, as glTF's does.
                if is_tangent(name):
                    self.uv_maps.add("")
                return
            direction = self.tangent(socket) if is_tangent(name) else self.normal(socket)
            if direction is not None:
                add_input(surface, name, "vector3", node=direction)
        elif socket.type == "BOOLEAN":
            if socket.is_linked:
                raise bake(socket)
            add_input(surface, name, "boolean", value="true" if socket.default_value else "false")
        elif socket.type == "RGBA":
            self.write_color(surface, name, socket)
        elif name == "geometry_opacity" and is_cutoff(source_node(socket)):
            add_input(surface, name, "float", node=self.cutoff(source_node(socket)))
        else:
            self.write_value(surface, name, socket)

    def write_baked(self, surface, name, socket):
        baked = self.baked[name]
        if baked.constant is not None:
            if is_tangent(name):
                add_input(surface, name, "vector3", node=self.turned(self.uv_tangent(), baked.constant[0]))
            elif not is_direction(socket):
                add_input(surface, name, kind_of(socket), value=numbers(baked.constant))
            return
        kind = {"VECTOR": "vector3", "RGBA": "color3"}.get(socket.type, "color4")
        placement = self.uv("")
        file = self.file(baked.image)

        def build_image(element):
            file_input = add_input(element, "file", "filename", value=file)
            if baked.image.is_srgb:
                file_input.set("colorspace", "srgb_texture")
            add_input(element, "texcoord", "vector2", node=placement)

        node = self.element(("image", file, kind, "periodic", placement), "image", kind, build_image)
        if is_direction(socket):
            node = self.element(("normalmap", node, 1), "normalmap", "vector3", lambda element: add_input(element, "in", "vector3", node=node))
        elif socket.type != "RGBA":
            node = self.channel(node, baked.channel)
        if name == "geometry_opacity" and is_cutoff(source_node(socket)):
            node = self.greater(node, 0.5)
        if baked.scale != 1:
            node = self.multiply(node, kind_of(socket), baked.scale)
        add_input(surface, name, kind_of(socket), node=node)

    def multiply(self, node, kind, by):
        def build(element):
            add_input(element, "in1", kind, node=node)
            add_input(element, "in2", kind, value=numbers([by] * (3 if kind == "color3" else 1)))

        return self.element(("multiply", node, by), "multiply", kind, build)

    def write_color(self, surface, name, socket):
        constant = constant_color(socket)
        if constant is not None:
            add_input(surface, name, "color3", value=numbers(constant))
            return
        link = socket.links[0]
        if not is_image_color(link.from_socket):
            raise bake(socket)
        add_input(surface, name, "color3", node=self.image(link.from_node, "color3"))

    def write_value(self, surface, name, socket):
        constant = constant_value(socket)
        if constant is not None:
            add_input(surface, name, "float", value=numbers([constant]))
        else:
            add_input(surface, name, "float", node=self.image_channel(socket))

    def image_channel(self, socket):
        """The element of the image's channel `socket` is linked to."""
        link = socket.links[0]
        node = link.from_node
        if node.bl_idname == "ShaderNodeTexImage":
            if link.from_socket.name == "Alpha":
                if node.image is not None and node.image.alpha_mode == "NONE":
                    raise Problem(f"the image '{node.image.name}' has its Alpha set to None")
                return self.extract(node, 3)
            images.check(node.image)
            if not images.is_grey(node.image):
                raise Problem(f"the image '{node.image.name}' is coloured where a number belongs; pick a channel with a Separate Color node")
            return self.extract(node, 0)
        is_rgb = node.bl_idname == "ShaderNodeSeparateColor" and node.mode == "RGB"
        if is_rgb or node.bl_idname == "ShaderNodeSeparateXYZ":
            source = node.inputs[0]
            if source.is_linked and is_image_color(source.links[0].from_socket):
                return self.extract(source.links[0].from_node, CHANNELS[link.from_socket.name])
        raise bake(socket)

    def extract(self, node, channel):
        return self.channel(self.image(node, "color4"), channel)

    def channel(self, image, channel):
        def build(element):
            add_input(element, "in", "color4", node=image)
            add_input(element, "index", "integer", value=str(channel))

        return self.element(("extract", image, channel), "extract", "float", build)

    def image(self, node, kind):
        """The element of Image Texture `node` read as `kind`."""
        image = node.image
        images.check(image)
        space = images.color_space(image)
        if node.projection != "FLAT":
            raise Problem(f"the image '{image.name}' is projected ({node.projection.title()}); bake it")
        if node.extension not in WRAP_MODES:
            raise Problem(f"the image '{image.name}' ends at its edges (Clip); use Repeat, Extend, or Mirror")
        if node.interpolation == "Closest":
            self.warn(f"the image '{image.name}' is drawn smoothed, not with Closest interpolation")
        wrap = WRAP_MODES[node.extension]
        placement = self.placement(node.inputs["Vector"])
        file = self.file(image)

        def build(element):
            file_input = add_input(element, "file", "filename", value=file)
            if space is not None and kind != "vector3":
                file_input.set("colorspace", space)
            add_input(element, "texcoord", "vector2", node=placement)
            add_input(element, "uaddressmode", "string", value=wrap)
            add_input(element, "vaddressmode", "string", value=wrap)

        return self.element(("image", file, kind, wrap, placement), "image", kind, build)

    def file(self, image):
        for name, existing in self.images.items():
            if existing == image:
                return name
        name = f"image_{len(self.images)}"
        self.images[name] = image
        return name

    def placement(self, socket):
        """The element of the UVs that Vector input `socket` places an image by."""
        if not socket.is_linked:
            return self.uv("")
        link = socket.links[0]
        node = link.from_node
        if node.bl_idname == "ShaderNodeTexCoord" and link.from_socket.name == "UV" and not node.from_instancer:
            return self.uv("")
        if node.bl_idname == "ShaderNodeUVMap" and not node.from_instancer:
            return self.uv(node.uv_map)
        if node.bl_idname == "ShaderNodeMapping":
            return self.mapping(node)
        if node.bl_idname == "ShaderNodeVectorMath" and node.operation in VECTOR_MATH:
            return self.vector_math(node)
        raise Problem(f"a {node.bl_label} node places an image; use UVs, through Mapping nodes")

    def uv(self, name):
        self.uv_maps.add(name)
        return self.element(("texcoord",), "texcoord", "vector2", lambda element: None)

    def mapping(self, node):
        if node.vector_type not in ("POINT", "TEXTURE", "VECTOR"):
            raise Problem(f"a Mapping node is set to {node.vector_type.title()}; use Point or Texture")
        for socket in node.inputs:
            if socket.name != "Vector" and socket.is_linked:
                raise Problem(f"a Mapping node's {socket.name} is connected")
        if not node.inputs["Vector"].is_linked:
            raise Problem("a Mapping node has no Vector connected")
        at = self.placement(node.inputs["Vector"])
        rotation = node.inputs["Rotation"].default_value
        scale = node.inputs["Scale"].default_value[:2]
        if rotation[0] != 0 or rotation[1] != 0:
            raise Problem("a Mapping node turns UVs about X or Y; only Z is supported")
        location = node.inputs["Location"].default_value[:2] if node.vector_type != "VECTOR" else (0, 0)
        if node.vector_type == "TEXTURE":
            if 0 in scale:
                raise Problem("a Mapping node has a scale of 0")
            at = self.arithmetic("subtract", at, location)
            at = self.rotate(at, -rotation[2])
            return self.arithmetic("divide", at, scale)
        at = self.arithmetic("multiply", at, scale)
        at = self.rotate(at, rotation[2])
        return self.arithmetic("add", at, location)

    def vector_math(self, node):
        first, second = node.inputs[0], node.inputs[1]
        if first.is_linked and second.is_linked:
            raise Problem("a Vector Math node changes UVs by more than a constant")
        if second.is_linked:
            if node.operation not in ("ADD", "MULTIPLY"):
                raise Problem("a Vector Math node subtracts or divides by UVs")
            first, second = second, first
        if not first.is_linked:
            raise Problem("a Vector Math node has no UVs connected")
        by = second.default_value[:2]
        if node.operation == "DIVIDE" and 0 in by:
            raise Problem("a Vector Math node divides UVs by 0")
        return self.arithmetic(VECTOR_MATH[node.operation], self.placement(first), by)

    def arithmetic(self, operation, at, by):
        unchanged = 1 if operation in ("multiply", "divide") else 0
        if all(value == unchanged for value in by):
            return at

        def build(element):
            add_input(element, "in1", "vector2", node=at)
            add_input(element, "in2", "vector2", value=numbers(by))

        return self.element((operation, at, tuple(by)), operation, "vector2", build)

    def rotate(self, at, radians):
        """Turns counter-clockwise, as Blender does; MaterialX turns clockwise."""
        if radians == 0:
            return at

        def build(element):
            add_input(element, "in", "vector2", node=at)
            add_input(element, "amount", "float", value=numbers([-math.degrees(radians)]))

        return self.element(("rotate2d", at, radians), "rotate2d", "vector2", build)

    def normal(self, socket):
        """The element of the normal linked to `socket`, or None for the surface's own."""
        link = socket.links[0]
        node = link.from_node
        if is_surface_normal(link.from_socket):
            return None
        if node.bl_idname != "ShaderNodeNormalMap":
            raise bake(socket)
        if node.space != "TANGENT":
            raise Problem("a Normal Map node is not in tangent space")
        if node.convention != "OPENGL":
            raise Problem("a Normal Map node is set to DirectX; use an OpenGL normal map")
        strength, color = node.inputs["Strength"], node.inputs["Color"]
        if strength.is_linked:
            raise bake(strength)
        if not color.is_linked:
            raise Problem("a Normal Map node has no image")
        source = color.links[0]
        if not is_image_color(source.from_socket):
            raise bake(color)
        images.check(source.from_node.image)
        if images.color_space(source.from_node.image) is not None:
            raise Problem(f"the normal map '{source.from_node.image.name}' is read as sRGB; set it to Non-Color")
        self.uv_maps.add(node.uv_map)
        image = self.image(source.from_node, "vector3")
        scale = strength.default_value

        def build(element):
            add_input(element, "in", "vector3", node=image)
            add_input(element, "scale", "float", value=numbers([scale]))

        return self.element(("normalmap", image, scale), "normalmap", "vector3", build)

    def tangent(self, socket):
        """The element of the tangent linked to `socket`."""
        node = socket.links[0].from_node
        if node.bl_idname == "ShaderNodeTangent":
            if node.direction_type != "UV_MAP":
                raise not_from_uvs("Tangent node set to Radial")
            self.uv_maps.add(node.uv_map)
            return self.uv_tangent()
        if node.bl_idname == "ShaderNodeVectorRotate":
            return self.turned_tangent(node)
        raise not_from_uvs(f"{node.bl_label} node")

    def uv_tangent(self):
        return self.element(("tangent",), "tangent", "vector3", lambda element: add_input(element, "space", "string", value="world"))

    def turned_tangent(self, node):
        axis, angle, vector = node.inputs["Axis"], node.inputs["Angle"], node.inputs["Vector"]
        if node.rotation_type != "AXIS_ANGLE" or not axis.is_linked or not is_surface_normal(axis.links[0].from_socket):
            raise Problem("a tangent must be turned by Axis Angle, about a Geometry node's Normal")
        if angle.is_linked:
            raise Problem(f"a Vector Rotate node's Angle is connected; {BAKE_TANGENT}")
        if node.inputs["Center"].is_linked or any(node.inputs["Center"].default_value):
            raise Problem("a tangent must be turned about a Center of 0")
        if not vector.is_linked:
            raise Problem("a Vector Rotate node has no tangent connected")
        return self.turned(self.tangent(vector), -angle.default_value if node.invert else angle.default_value)

    def turned(self, at, radians):
        """The element of tangent `at` turned about the normal, counter-clockwise."""
        if radians == 0:
            return at
        normal = self.element(("normal",), "normal", "vector3", lambda element: add_input(element, "space", "string", value="world"))

        def build(element):
            add_input(element, "in", "vector3", node=at)
            # MaterialX turns clockwise.
            add_input(element, "amount", "float", value=numbers([-math.degrees(radians)]))
            add_input(element, "axis", "vector3", node=normal)

        return self.element(("rotate3d", at, radians), "rotate3d", "vector3", build)

    def cutoff(self, node):
        compared, limit = node.inputs[0], node.inputs[1]
        if limit.is_linked or not compared.is_linked:
            raise Problem("a Greater Than node must compare an image with a constant")
        return self.greater(self.image_channel(compared), limit.default_value)

    def greater(self, channel, limit):
        def build(element):
            add_input(element, "value1", "float", node=channel)
            add_input(element, "value2", "float", value=numbers([limit]))
            add_input(element, "in1", "float", value="1")
            add_input(element, "in2", "float", value="0")

        return self.element(("ifgreater", channel, limit), "ifgreater", "float", build)

    def element(self, key, name, kind, build):
        """The name of the element `key` stands for, made with `build` the first time."""
        if key not in self.written:
            self.written[key] = f"{name}_{len(self.written)}"
            build(ElementTree.SubElement(self.root, name, name=self.written[key], type=kind))
        return self.written[key]


def add_input(element, name, kind, value=None, node=None):
    attributes = {"nodename": node} if node is not None else {"value": value}
    return ElementTree.SubElement(element, "input", name=name, type=kind, **attributes)


def numbers(values):
    return ", ".join(f"{value:.9g}" for value in values)


def sockets_by_name(shader):
    return {socket.name.lower().replace(" ", "_"): socket for socket in shader.inputs}


def used_inputs(shader):
    """The names and sockets of the parts the material has."""
    by_name = sockets_by_name(shader)
    # Weight is what Blender's own shaders mix by, not a part of the material.
    return [(name, socket) for name, socket in by_name.items() if name != "weight" and is_used(name, by_name)]


def is_direction(socket):
    return socket.type == "VECTOR"


def kind_of(socket):
    """MaterialX's type of the shader's input `socket`."""
    return {"VECTOR": "vector3", "RGBA": "color3"}.get(socket.type, "float")


def can_bake(socket):
    return socket.is_linked and socket.type in ("VALUE", "RGBA", "VECTOR")


def is_tangent(name):
    return name in TANGENT_ANISOTROPY


def is_constant(socket):
    """Whether `socket` is the same everywhere, or the surface's own direction."""
    if is_direction(socket):
        return not socket.is_linked or is_surface_normal(socket.links[0].from_socket)
    if socket.type == "RGBA":
        return constant_color(socket) is not None
    return constant_value(socket) is not None


def bake(socket):
    return Problem(f"a {source_node(socket).bl_label} node cannot be exported; bake it to an image")


BAKE_TANGENT = "bake it with the material set to Auto or Unique"


def not_from_uvs(label):
    return Problem(f"a {label} cannot be exported, as the game takes tangents from the UVs; disconnect it to follow them, or {BAKE_TANGENT}")


def source_node(socket):
    return socket.links[0].from_node if socket.is_linked else None


def is_set(socket):
    """Whether `socket` is anything but a constant 0."""
    return constant_value(socket) != 0


def is_used(name, sockets):
    """Whether input `name` belongs to a part the material has."""
    if is_tangent(name):
        anisotropy = TANGENT_ANISOTROPY[name]
        return is_used(anisotropy, sockets) and is_set(sockets[anisotropy])
    for part, weight in PART_WEIGHTS.items():
        if name.startswith(part) and name != weight:
            return is_set(sockets[weight])
    return True


def constant_value(socket):
    if not socket.is_linked:
        return socket.default_value
    source = socket.links[0].from_socket
    if source.node.bl_idname == "ShaderNodeValue":
        return source.default_value
    return None


def constant_color(socket):
    if not socket.is_linked:
        return socket.default_value[:3]
    source = socket.links[0].from_socket
    if source.node.bl_idname == "ShaderNodeRGB":
        return source.default_value[:3]
    if source.node.bl_idname == "ShaderNodeValue":
        return (source.default_value,) * 3
    return None


def is_image_color(socket):
    return socket.node.bl_idname == "ShaderNodeTexImage" and socket.name == "Color"


def is_surface_normal(socket):
    return socket.node.bl_idname == "ShaderNodeNewGeometry" and socket.name == "Normal"


def is_cutoff(node):
    return node is not None and node.bl_idname == "ShaderNodeMath" and node.operation == "GREATER_THAN"
