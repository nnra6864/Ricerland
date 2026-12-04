"""What a material's input is worked out from, which decides how it can be baked."""

# Nodes whose result comes only from their inputs and settings.
PLAIN = {
    "ShaderNodeBlackbody",
    "ShaderNodeBrightContrast",
    "ShaderNodeBump",
    "ShaderNodeClamp",
    "ShaderNodeCombineColor",
    "ShaderNodeCombineXYZ",
    "ShaderNodeFloatCurve",
    "ShaderNodeGamma",
    "ShaderNodeHueSaturation",
    "ShaderNodeInvert",
    "ShaderNodeMapRange",
    "ShaderNodeMapping",
    "ShaderNodeMath",
    "ShaderNodeMix",
    "ShaderNodeMixRGB",
    "ShaderNodeNormal",
    "ShaderNodeRGB",
    "ShaderNodeRGBCurve",
    "ShaderNodeRGBToBW",
    "ShaderNodeRadialTiling",
    "ShaderNodeSeparateColor",
    "ShaderNodeSeparateXYZ",
    "ShaderNodeSqueeze",
    "ShaderNodeTexSky",
    "ShaderNodeTexWhiteNoise",
    "ShaderNodeValToRGB",
    "ShaderNodeValue",
    "ShaderNodeVectorCurve",
    "ShaderNodeVectorMath",
    "ShaderNodeVectorRotate",
    "ShaderNodeWavelength",
}

# As `PLAIN`, but with nothing connected to Vector they read Generated coordinates.
TEXTURES = {
    "ShaderNodeTexBrick",
    "ShaderNodeTexChecker",
    "ShaderNodeTexEnvironment",
    "ShaderNodeTexGabor",
    "ShaderNodeTexGradient",
    "ShaderNodeTexMagic",
    "ShaderNodeTexNoise",
    "ShaderNodeTexVoronoi",
    "ShaderNodeTexWave",
}

VIEW_NODES = {"ShaderNodeCameraData", "ShaderNodeFresnel", "ShaderNodeLayerWeight", "ShaderNodeLightPath"}

# Of nodes with several outputs, what each reads.
VIEW, OBJECT, MESH, GENERATED = "the view", "the object", "the mesh", "Generated coordinates"
OUTPUTS = {
    "ShaderNodeTexCoord": {
        "Generated": GENERATED,
        "Normal": MESH,
        "Object": OBJECT,
        "Camera": VIEW,
        "Window": VIEW,
        "Reflection": VIEW,
    },
    "ShaderNodeNewGeometry": {
        "Position": OBJECT,
        "Normal": OBJECT,
        "True Normal": OBJECT,
        "Tangent": OBJECT,
        "Incoming": VIEW,
        "Backfacing": VIEW,
        "Parametric": MESH,
        "Pointiness": MESH,
        "Random Per Island": MESH,
    },
}

SAMPLED_NODES = {"ShaderNodeAmbientOcclusion", "ShaderNodeBevel"}


class Dependencies:
    """What the inputs `sockets` of a worked-out tree are made from."""

    def __init__(self, sockets):
        # Why they cannot be baked at all.
        self.refused = []
        # Labels of the nodes that need a certain object, or a certain mesh.
        self.object_nodes = []
        self.mesh_nodes = []
        # As `nodes.Document.uv_maps`.
        self.uv_maps = set()
        self.reads_colors = False
        self.reads_generated = False
        # Whether a node traces rays, which needs more samples.
        self.is_sampled = False
        self.nodes = []
        self.seen = set()
        for socket in sockets:
            self.follow(socket)

    def follow(self, socket):
        for link in socket.links:
            node, output = link.from_node, link.from_socket
            if is_base_normal(socket, output):
                continue
            key = (node.name, output.identifier)
            if key in self.seen:
                continue
            self.seen.add(key)
            self.read(node, output)
            if node not in self.nodes:
                self.nodes.append(node)
                for source in node.inputs:
                    self.follow(source)

    def read(self, node, output):
        kind = node.bl_idname
        label = f"{node.bl_label} node"
        if kind in PLAIN:
            return
        if kind in VIEW_NODES:
            self.depend(VIEW, label)
        elif kind in TEXTURES:
            vector = node.inputs["Vector"]
            if not vector.is_linked and not vector.is_unavailable:
                self.depend(GENERATED, f"{label} with no Vector")
        elif kind == "ShaderNodeTexCoord" and node.from_instancer:
            self.refused.append("a Texture Coordinate node set to From Instancer cannot be baked")
        elif kind in OUTPUTS:
            if output.name in OUTPUTS[kind]:
                self.depend(OUTPUTS[kind][output.name], f"{label}'s {output.name}")
            else:
                self.uv_maps.add("")
        elif kind == "ShaderNodeTexImage":
            self.read_image(node)
        elif kind == "ShaderNodeUVMap":
            if node.from_instancer:
                self.refused.append("a UV Map node set to From Instancer cannot be baked")
            self.uv_maps.add(node.uv_map)
        elif kind == "ShaderNodeNormalMap":
            if node.space == "TANGENT":
                self.uv_maps.add(node.uv_map)
            else:
                self.depend(OBJECT, label)
        elif kind == "ShaderNodeTangent":
            if node.direction_type == "UV_MAP":
                self.uv_maps.add(node.uv_map)
            self.depend(OBJECT, label)
        elif kind == "ShaderNodeVectorTransform":
            self.depend(VIEW if "CAMERA" in (node.convert_from, node.convert_to) else OBJECT, label)
        elif kind == "ShaderNodeObjectInfo":
            self.depend(OBJECT, label)
        elif kind == "ShaderNodeVertexColor":
            self.reads_colors = True
            self.depend(MESH, label)
        elif kind == "ShaderNodeAttribute":
            self.read_attribute(node)
        elif kind == "ShaderNodeWireframe":
            self.depend(VIEW if node.use_pixel_size else MESH, label)
        elif kind in SAMPLED_NODES:
            self.is_sampled = True
            if kind == "ShaderNodeAmbientOcclusion" and not node.only_local:
                self.refused.append("an Ambient Occlusion node depends on other objects; tick its Only Local")
            self.depend(MESH, label)
        else:
            self.refused.append(f"the {label} cannot be baked")

    def read_image(self, node):
        if node.image is None:
            self.refused.append("an Image Texture node has no image")
        elif node.image.source in ("SEQUENCE", "MOVIE"):
            self.refused.append(f"the image '{node.image.name}' depends on time")
        elif 0 in node.image.size:
            self.refused.append(f"the image '{node.image.name}' cannot be loaded")
        elif not node.inputs["Vector"].is_linked:
            self.uv_maps.add("")
        if node.projection == "BOX":
            self.depend(MESH, f"{node.bl_label} node projected as a Box")

    def read_attribute(self, node):
        if node.attribute_type == "VIEW_LAYER":
            self.refused.append("an Attribute node set to View Layer depends on time")
        elif node.attribute_type == "INSTANCER":
            self.refused.append("an Attribute node set to Instancer cannot be baked")
        elif node.attribute_type == "OBJECT":
            self.depend(OBJECT, f"{node.bl_label} node")
        else:
            self.reads_colors = True
            self.depend(MESH, f"{node.bl_label} node")

    def depend(self, on, label):
        if on == VIEW:
            self.refused.append(f"the {label} depends on the view")
        elif on == OBJECT:
            self.object_nodes.append(label)
        else:
            self.mesh_nodes.append(label)
            self.reads_generated |= on == GENERATED


def is_base_normal(socket, output):
    """Whether `output` gives `socket` the surface's normal, as it has with nothing connected."""
    return socket.name == "Normal" and output.node.bl_idname == "ShaderNodeNewGeometry" and output.name == "Normal"


def is_animated(tree):
    """Whether `tree` or a group in it changes over time."""
    animation = tree.animation_data
    if animation is not None:
        if animation.action is not None or any(not track.mute for track in animation.nla_tracks):
            return True
        if any("frame" in driver.driver.expression for driver in animation.drivers):
            return True
    return any(node.bl_idname == "ShaderNodeGroup" and node.node_tree is not None and is_animated(node.node_tree) for node in tree.nodes)
