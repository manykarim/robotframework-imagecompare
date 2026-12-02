"""ImageCompare.io.load_image: 0.2.0 pixel parity, transparency, unicode paths and errors."""

import struct
import zlib
from pathlib import Path

import cv2
import numpy as np
import pytest

from ImageCompare import ImageCompare
from ImageCompare.io import load_image

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
RNG = np.random.default_rng(7)


def _imread(path):
    """What cv2.imread returns, but read through Python's file API (works with non-ASCII paths on Windows)."""
    return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)


def _encode(path, image, ext=None, params=()):
    ok, data = cv2.imencode(ext or path.suffix, image, list(params))
    assert ok
    data.tofile(str(path))
    return path


def _png_chunk(chunk_type, payload):
    return (
        struct.pack(">I", len(payload))
        + chunk_type
        + payload
        + struct.pack(">I", zlib.crc32(chunk_type + payload) & 0xFFFFFFFF)
    )


def _png(path, rows, color_type, extra_chunks=()):
    """Write an 8-bit PNG by hand (OpenCV can't write palette or tRNS PNGs)."""
    height, width = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    ihdr = struct.pack(">IIBBBBB", width // _channels(color_type), height, 8, color_type, 0, 0, 0)
    chunks = [_png_chunk(b"IHDR", ihdr), *extra_chunks, _png_chunk(b"IDAT", zlib.compress(raw))]
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"".join(chunks) + _png_chunk(b"IEND", b""))
    return path


def _channels(color_type):
    return {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]


def _exif_orientation_jpeg(path, image, orientation):
    """Write a JPEG with a minimal EXIF APP1 segment that holds only the orientation tag."""
    tiff = b"II*\x00" + struct.pack("<I", 8) + struct.pack("<H", 1)
    tiff += struct.pack("<HHIHH", 0x0112, 3, 1, orientation, 0) + struct.pack("<I", 0)
    payload = b"Exif\x00\x00" + tiff
    app1 = b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload
    jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()
    path.write_bytes(jpeg[:2] + app1 + jpeg[2:])
    return path


def _opaque_cases(tmp_path):
    beach = _imread(TESTDATA / "Beach_left.jpg")
    rgb16 = RNG.integers(0, 65536, (64, 64, 3), dtype=np.uint16)
    rgb16[0, :6, 0] = [127, 128, 255, 256, 32767, 32896]  # rounding edge cases
    rgba16 = np.dstack([rgb16, np.full((64, 64), 65535, np.uint16)])
    rgba8 = np.dstack([beach[:64, :64], np.full((64, 64), 255, np.uint8)])
    palette = bytes([0, 0, 0, 255, 0, 0, 0, 255, 0])
    return {
        "rgb8": _encode(tmp_path / "rgb8.png", beach),
        "gray8": _encode(tmp_path / "gray8.png", cv2.cvtColor(beach, cv2.COLOR_BGR2GRAY)),
        "rgb16": _encode(tmp_path / "rgb16.png", rgb16),
        "gray16": _encode(tmp_path / "gray16.png", RNG.integers(0, 65536, (64, 64), dtype=np.uint16)),
        "rgba8-opaque": _encode(tmp_path / "rgba8.png", rgba8),
        "rgba16-opaque": _encode(tmp_path / "rgba16.png", rgba16),
        "jpeg-exif6": _exif_orientation_jpeg(tmp_path / "exif6.jpg", beach[:300, :450], 6),
        "palette": _png(tmp_path / "palette.png", [[0, 1, 2] * 4] * 12, 3, [_png_chunk(b"PLTE", palette)]),
        "bmp": _encode(tmp_path / "image.bmp", beach[:64, :64]),
    }


@pytest.mark.parametrize(
    "case",
    ["rgb8", "gray8", "rgb16", "gray16", "rgba8-opaque", "rgba16-opaque", "jpeg-exif6", "palette", "bmp"],
)
def test_load_matches_imread_for_opaque_images(tmp_path, case):
    path = _opaque_cases(tmp_path)[case]
    # imdecode(IMREAD_COLOR) of the bytes is what cv2.imread returns, also for non-ASCII temp paths.
    expected = _imread(path)
    loaded = load_image(path)
    assert loaded.dtype == np.uint8
    assert loaded.shape == expected.shape
    assert np.array_equal(loaded, expected)


def test_load_applies_exif_orientation(tmp_path):
    beach = _imread(TESTDATA / "Beach_left.jpg")[:300, :450]
    assert load_image(_exif_orientation_jpeg(tmp_path / "exif6.jpg", beach, 6)).shape[:2] == (450, 300)


def test_load_golden_score_unchanged():
    from ImageCompare.ssim import structural_similarity

    gray = [
        cv2.cvtColor(load_image(TESTDATA / name), cv2.COLOR_BGR2GRAY) for name in ("Beach_left.jpg", "Beach_right.jpg")
    ]
    assert 1 - structural_similarity(*gray)[0] == pytest.approx(0.0183035356, abs=1e-9)


def test_load_hidden_colour_under_full_transparency(tmp_path):
    visible = RNG.integers(0, 256, (32, 32, 3), dtype=np.uint8)
    alpha = np.full((32, 32), 255, np.uint8)
    alpha[:, 16:] = 0
    black = np.dstack([visible, alpha])
    red = black.copy()
    red[:, 16:, :3] = (0, 0, 255)
    a = load_image(_encode(tmp_path / "black.png", black))
    b = load_image(_encode(tmp_path / "red.png", red))
    assert np.array_equal(a, b)
    assert (a[:, 16:] == 255).all()


@pytest.mark.parametrize(
    ("colour", "alpha", "expected"), [((200, 100, 50), 128, (227, 177, 152)), ((0, 0, 255), 64, (191, 191, 255))]
)
def test_load_partial_alpha_blends_the_colour(tmp_path, colour, alpha, expected):
    image = np.zeros((8, 8, 4), np.uint8)
    image[..., :3] = colour
    image[..., 3] = alpha
    loaded = load_image(_encode(tmp_path / "partial.png", image))
    assert np.abs(loaded.astype(int) - expected).max() <= 1


def test_load_gray_alpha_png(tmp_path):
    # Colour type 4 (gray + alpha), written by hand: gray 0 at alpha 0 and at alpha 255.
    path = _png(tmp_path / "gray_alpha.png", [[0, 0, 0, 255] * 4] * 4, 4)
    loaded = load_image(path)
    assert (loaded[:, 0::2] == 255).all() and (loaded[:, 1::2] == 0).all()


def test_load_rgb_with_trns_colour_key(tmp_path):
    # RGB PNG whose pure red is declared transparent by a tRNS colour key.
    path = _png(
        tmp_path / "rgb_trns.png",
        [[255, 0, 0, 0, 0, 255] * 4] * 4,
        2,
        [_png_chunk(b"tRNS", struct.pack(">HHH", 255, 0, 0))],
    )
    loaded = load_image(path)
    assert (loaded[:, 0::2] == 255).all()  # transparent red -> white
    assert (loaded[:, 1::2] == (255, 0, 0)).all()  # opaque blue (BGR)


def test_load_webp_with_alpha(tmp_path):
    image = np.zeros((16, 16, 4), np.uint8)
    image[..., :3] = (0, 0, 255)
    image[:, 8:, 3] = 255
    path = _encode(tmp_path / "alpha.webp", image, params=[cv2.IMWRITE_WEBP_QUALITY, 101])
    loaded = load_image(path)
    assert (loaded[:, :8] == 255).all()
    assert (loaded[:, 8:] == (0, 0, 255)).all()


def test_load_unreadable_file_is_an_assertion(tmp_path, monkeypatch):
    path = tmp_path / "locked.png"
    path.write_bytes(b"\x89PNG")

    def denied(*args, **kwargs):
        raise PermissionError("access denied")

    monkeypatch.setattr("ImageCompare.io.np.fromfile", denied)
    with pytest.raises(AssertionError, match="The candidate file can't be read: .*access denied"):
        load_image(path, "candidate")


@pytest.mark.parametrize("alpha", [127, 128])
def test_load_semi_transparent_black_is_mid_gray(tmp_path, alpha):
    image = np.zeros((16, 16, 4), np.uint8)
    image[..., 3] = alpha
    loaded = load_image(_encode(tmp_path / "half.png", image))
    assert set(np.unique(loaded)) <= {127, 128}


def test_load_palette_with_trns_is_composited(tmp_path):
    palette = bytes([0, 0, 0, 255, 0, 0])  # RGB: black, red
    path = _png(
        tmp_path / "palette_trns.png",
        [[0, 1] * 8] * 16,
        3,
        [_png_chunk(b"PLTE", palette), _png_chunk(b"tRNS", bytes([0]))],  # index 0 fully transparent
    )
    loaded = load_image(path)
    assert (loaded[:, 0::2] == 255).all()  # transparent black -> white
    assert (loaded[:, 1::2] == (0, 0, 255)).all()  # opaque red stays red


def test_load_gray_with_trns_falls_back_to_imread_color(tmp_path):
    path = _png(tmp_path / "gray_trns.png", [[0, 200] * 8] * 16, 0, [_png_chunk(b"tRNS", struct.pack(">H", 0))])
    assert np.array_equal(load_image(path), _imread(path))


def test_load_float_tiff_with_alpha(tmp_path):
    image = np.zeros((16, 16, 4), np.float32)
    image[..., 3] = 1.0
    image[:, 8:, 3] = 0.0
    path = _encode(tmp_path / "float.tiff", image)
    loaded = load_image(path)
    assert (loaded[:, :8] == 0).all()
    assert (loaded[:, 8:] == 255).all()


def test_load_webp_without_alpha_matches_imread(tmp_path):
    beach = _imread(TESTDATA / "Beach_left.jpg")[:64, :64]
    path = _encode(tmp_path / "image.webp", beach, params=[cv2.IMWRITE_WEBP_QUALITY, 101])
    assert np.array_equal(load_image(path), _imread(path))


@pytest.mark.parametrize("role", ["reference", "candidate"])
def test_load_missing_file(tmp_path, role):
    path = tmp_path / "missing.png"
    with pytest.raises(AssertionError, match=f"^The {role} file does not exist: "):
        load_image(path, role)


def test_load_directory_is_not_a_file(tmp_path):
    with pytest.raises(AssertionError, match="does not exist"):
        load_image(tmp_path, "candidate")


@pytest.mark.parametrize(
    ("name", "content"),
    [("empty.png", b""), ("text.jpg", b"this is not an image\n"), ("truncated.png", b"\x89PNG\r\n\x1a\n\x00\x00")],
)
def test_load_unreadable_file(tmp_path, name, content):
    path = tmp_path / name
    path.write_bytes(content)
    with pytest.raises(AssertionError) as error:
        load_image(path, "candidate")
    assert str(path) in str(error.value)
    assert "No image could be read from" in str(error.value)


def test_compare_images_under_unicode_directory(tmp_path, robot_variables):
    directory = tmp_path / "Bestätigung ✓"
    directory.mkdir()
    beach = _imread(TESTDATA / "Beach_left.jpg")
    reference = _encode(directory / "reference.png", beach)
    candidate = _encode(directory / "candidate.png", beach)
    assert np.array_equal(load_image(reference), beach)
    ImageCompare().compare_images(str(reference), str(candidate))
