"""SSIM scores must match ImageCompare 0.2.0 (scikit-image) so thresholds keep their meaning."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from ImageCompare.ssim import structural_similarity

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"


def _gray(name):
    return cv2.cvtColor(cv2.imread(str(TESTDATA / name)), cv2.COLOR_BGR2GRAY)


@pytest.mark.parametrize(
    ("reference", "candidate", "expected"),
    [
        ("Beach_left.jpg", "Beach_right.jpg", 0.0183035356),
        ("Farm_left.jpg", "Farm_right.jpg", 0.0140404655),
        ("Beach_left.png", "Beach_date.png", 0.0301775123),
    ],
)
def test_golden_scores(reference, candidate, expected):
    mean, ssim_map = structural_similarity(_gray(reference), _gray(candidate))
    assert 1 - mean == pytest.approx(expected, abs=1e-9)
    assert ssim_map.shape == _gray(reference).shape


def test_identical_images_score_one():
    gray = _gray("Beach_left.jpg")
    mean, _ = structural_similarity(gray, gray)
    assert mean == pytest.approx(1.0, abs=1e-12)


def test_shape_mismatch():
    with pytest.raises(ValueError, match="same shape"):
        structural_similarity(np.zeros((20, 20), np.uint8), np.zeros((20, 21), np.uint8))


@pytest.mark.parametrize("shape", [(20,), (20, 20, 3)])
def test_only_2d_images(shape):
    with pytest.raises(ValueError, match="2D grayscale"):
        structural_similarity(np.zeros(shape, np.uint8), np.zeros(shape, np.uint8))


def test_smallest_supported_size():
    a = np.random.default_rng(0).integers(0, 256, (11, 11), dtype=np.uint8)
    mean, _ = structural_similarity(a, a)
    assert mean == pytest.approx(1.0)


def test_too_small():
    with pytest.raises(ValueError, match="at least 11x11"):
        structural_similarity(np.zeros((10, 40), np.uint8), np.zeros((10, 40), np.uint8))
    with pytest.raises(ValueError, match="at least 11x11"):
        structural_similarity(np.zeros((40, 10), np.uint8), np.zeros((40, 10), np.uint8))


def _noise_pair(rng):
    a = rng.integers(0, 256, (120, 160), dtype=np.uint8)
    b = np.clip(a.astype(int) + rng.integers(-30, 31, a.shape), 0, 255).astype(np.uint8)
    return a, b


def _text_pair(_rng):
    a = np.full((200, 400), 255, np.uint8)
    cv2.putText(a, "Invoice 2026-12-02", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2, cv2.LINE_AA)
    b = np.roll(a, 3, axis=1)
    return a, b


def _page_pair(rng):
    a = np.full((2339, 1654), 255, np.uint8)
    for line in range(40):
        cv2.putText(a, f"Line {line} total 19.99 EUR", (100, 100 + 50 * line), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    b = a.copy()
    cv2.putText(b, "changed", (900, 600), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    return a, b


# Generated images are compared against scikit-image on the same pixels: cv2.putText
# renders differently between OpenCV majors, so they have no fixed golden score.
@pytest.mark.parametrize("make_pair", [_noise_pair, _text_pair, _page_pair], ids=["noise", "shifted-text", "a4-page"])
def test_equivalent_to_scikit_image(make_pair):
    metrics = pytest.importorskip("skimage.metrics")
    a, b = make_pair(np.random.default_rng(0))
    expected_mean, expected_map = metrics.structural_similarity(a, b, gaussian_weights=True, full=True, data_range=255)
    mean, ssim_map = structural_similarity(a, b)
    assert mean == pytest.approx(expected_mean, abs=1e-9)
    assert np.abs(ssim_map - expected_map).max() < 1e-9
