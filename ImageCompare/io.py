"""Reading image files into 8-bit BGR arrays.

Files are read as bytes and decoded with ``cv2.imdecode``, so every path Python can open
works, including non-ASCII paths on Windows where ``cv2.imread`` fails. Images without alpha
are decoded with ``IMREAD_COLOR``, which gives exactly the pixels ImageCompare 0.2.0 got from
``cv2.imread`` (gray to BGR, 16-bit scaled down, EXIF orientation applied). Images with alpha
are composited onto white.
"""

import os

import cv2
import numpy as np

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8"
BMP_SIGNATURE = b"BM"
# PNG colour types with an alpha channel: gray + alpha, RGB + alpha.
PNG_ALPHA_COLOR_TYPES = (4, 6)


def load_image(path, role="image"):
    """Return the image at ``path`` as an 8-bit BGR array.

    ``role`` ("reference", "candidate", ...) names the file in error messages.
    Raises ``AssertionError`` if the file does not exist or can't be decoded as an image.
    """
    path = str(path)
    if not os.path.isfile(path):
        raise AssertionError(f"The {role} file does not exist: {path}")
    try:
        data = np.fromfile(path, np.uint8)
    except OSError as error:
        raise AssertionError(f"The {role} file can't be read: {path}: {error}") from None
    if data.size == 0:
        _unreadable(path)
    header = data[:8].tobytes()
    if header.startswith(JPEG_SIGNATURE) or header.startswith(BMP_SIGNATURE):
        return _decode_color(data, path)
    if header == PNG_SIGNATURE:
        has_alpha = _png_has_alpha(data)
        if has_alpha is False:
            return _decode_color(data, path)
        if has_alpha:
            return _decode_with_alpha(data, path)
    # Other formats (WebP, TIFF, ...) or a PNG header that could not be parsed.
    return _decode_with_alpha(data, path)


def _unreadable(path):
    raise AssertionError(f"No image could be read from {path}. Is the file corrupt or not an image?")


def _decode(data, flags):
    try:
        return cv2.imdecode(data, flags)
    except cv2.error:
        return None


def _decode_color(data, path):
    image = _decode(data, cv2.IMREAD_COLOR)
    if image is None:
        _unreadable(path)
    return image


def _decode_with_alpha(data, path):
    image = _decode(data, cv2.IMREAD_UNCHANGED)
    if image is None:
        _unreadable(path)
    if image.ndim == 3 and image.shape[2] == 4:
        return _composite_on_white(image)
    # No alpha channel, e.g. a WebP without alpha or a gray PNG with a tRNS colour key (OpenCV doesn't expose
    # that alpha): decode as 0.2.0 did.
    return _decode_color(data, path)


def _png_has_alpha(data):
    """Return True/False from the PNG header, or None if the chunks can't be parsed."""
    # A memoryview reads the chunk headers without copying the file contents.
    raw = memoryview(data)
    try:
        if bytes(raw[12:16]) != b"IHDR":
            return None
        if raw[25] in PNG_ALPHA_COLOR_TYPES:
            return True
        position = 8
        while position + 8 <= len(raw):
            length = int.from_bytes(bytes(raw[position : position + 4]), "big")
            chunk_type = bytes(raw[position + 4 : position + 8])
            if chunk_type == b"tRNS":
                return True
            if chunk_type in (b"IDAT", b"IEND"):
                return False
            position += 12 + length
    except IndexError:
        return None
    return None


def _to_8bit(image):
    if image.dtype == np.uint8:
        return image
    if image.dtype == np.uint16:
        # The truncation IMREAD_COLOR applies, so opaque 16-bit images match 0.2.0.
        return (image >> 8).astype(np.uint8)
    return np.clip(image.astype(np.float32), 0, 1) * 255


def _composite_on_white(image):
    image = _to_8bit(image).astype(np.float32)
    alpha = image[..., 3:4] / 255.0
    composite = image[..., :3] * alpha + 255.0 * (1.0 - alpha)
    return np.floor(composite + 0.5).clip(0, 255).astype(np.uint8)
