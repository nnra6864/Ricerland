"""Blender images as glTF images."""

import numpy

from .cache import BakedImage

# How far apart an 8-bit image's channels may be for it to be grey; JPEG's
# compression moves them a little.
GREY_TOLERANCE = 4 / 255


class Unreadable(Exception):
    pass


class Images:
    """The images exported so far, each once."""

    def __init__(self):
        self.gathered = {}

    def gather(self, image, export_settings):
        """The glTF image of `image`: its PNG or JPEG file as it is, or a PNG made of it."""
        if image not in self.gathered:
            self.gathered[image] = encode(image, export_settings)
        return self.gathered[image]


def encode(image, export_settings):
    if isinstance(image, BakedImage):
        return gltf_image(image.path.read_bytes(), "image/png", image.name)
    from io_scene_gltf2.blender.exp.material.encode_image import ExportImage

    mime_type = "image/jpeg" if image.file_format == "JPEG" else "image/png"
    data, _ = ExportImage.from_blender_image(image).encode(mime_type, export_settings)
    return gltf_image(data, mime_type, image.name)


def gltf_image(data, mime_type, name):
    from io_scene_gltf2.io.com import gltf2_io
    from io_scene_gltf2.io.exp.binary_data import BinaryData

    return gltf2_io.Image(
        buffer_view=BinaryData(data=data),
        extensions=None,
        extras=None,
        mime_type=mime_type,
        name=name,
        uri=None,
    )


def check(image):
    """Raises `Unreadable`, saying why, for an image that cannot be exported."""
    if image is None:
        raise Unreadable("an Image Texture node has no image")
    if image.source not in ("FILE", "GENERATED"):
        raise Unreadable(f"the image '{image.name}' is a sequence, movie, or tiled; only single images are supported")
    if 0 in image.size:
        raise Unreadable(f"the image '{image.name}' cannot be loaded")
    # 16-bit PNGs are float images too, but exported as they are.
    if image.is_float and (image.file_format != "PNG" or image.is_dirty or image.source == "GENERATED"):
        raise Unreadable(f"the image '{image.name}' holds floating-point colours; convert it to a PNG")
    if image.alpha_mode == "PREMUL":
        raise Unreadable(f"the image '{image.name}' has premultiplied alpha; set its Alpha to Straight or Channel Packed")


def color_space(image):
    """MaterialX's name of what `image` encodes colours as, or None for linear."""
    space = image.colorspace_settings.name
    if space == "sRGB":
        return "srgb_texture"
    if space in ("Non-Color", "Linear Rec.709"):
        return None
    raise Unreadable(f"the image '{image.name}' has the colour space '{space}'; use sRGB, Non-Color, or Linear Rec.709")


def is_grey(image):
    if image.channels < 3:
        return True
    pixels = numpy.empty(len(image.pixels), dtype=numpy.float32)
    image.pixels.foreach_get(pixels)
    colors = pixels.reshape(-1, image.channels)[:, :3]
    return bool(numpy.all(numpy.ptp(colors, axis=1) <= GREY_TOLERANCE))
