"""resize_candidate, blur and block_based_ssim."""

from pathlib import Path

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare
from ImageCompare.diff import worst_block_score

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = str(TESTDATA / "Beach_left.jpg")


# --- resize_candidate ----------------------------------------------------------------------


def test_downscaled_copy_is_resized(robot_variables, write_image, monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))
    beach = cv2.imread(BEACH_LEFT)
    small = write_image("small.png", cv2.resize(beach, (225, 225), interpolation=cv2.INTER_AREA))
    ImageCompare().compare_images(BEACH_LEFT, small, resize_candidate=True, threshold=0.2)
    assert any("Resized the candidate from 225x225 to the reference size 450x450" in m for m in messages)


def test_equal_sizes_are_not_resized(robot_variables, monkeypatch):
    monkeypatch.setattr(imagecompare.cv2, "resize", lambda *a, **k: pytest.fail("resized equal sizes"))
    ImageCompare().compare_images(BEACH_LEFT, BEACH_LEFT, resize_candidate=True)


def test_without_flag_dimension_message_is_unchanged(robot_variables, write_image):
    small = write_image("small.png", cv2.resize(cv2.imread(BEACH_LEFT), (225, 225)))
    with pytest.raises(AssertionError, match="^The compared images have different dimensions:"):
        ImageCompare().compare_images(BEACH_LEFT, small)


def test_non_square_candidate_is_resized_to_reference_width_and_height(robot_variables, write_image, monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))
    wide = cv2.imread(BEACH_LEFT)[:300, :450]
    reference = write_image("wide.png", wide)
    small = write_image("wide_small.png", cv2.resize(wide, (225, 150), interpolation=cv2.INTER_AREA))
    ImageCompare().compare_images(reference, small, resize_candidate=True, threshold=0.2)
    assert any("from 225x150 to the reference size 450x300" in m for m in messages)


def test_masks_are_applied_after_the_resize(robot_variables, write_image, monkeypatch):
    shapes = []
    real = ImageCompare._apply_masks
    monkeypatch.setattr(
        ImageCompare, "_apply_masks", lambda self, image, rects: shapes.append(image.shape) or real(self, image, rects)
    )
    small = write_image("small.png", cv2.resize(cv2.imread(BEACH_LEFT), (225, 225)))
    ImageCompare().compare_images(BEACH_LEFT, small, resize_candidate=True, threshold=0.5, mask="top:10")
    assert shapes == [(450, 450, 3), (450, 450, 3)]


def test_masks_resolve_against_reference_size_after_resize(robot_variables, write_image, monkeypatch):
    resolved = []
    real = imagecompare.masks.resolve
    monkeypatch.setattr(
        imagecompare.masks, "resolve", lambda m, w, h, dpi: resolved.append((w, h)) or real(m, w, h, dpi)
    )
    small = write_image("small.png", cv2.resize(cv2.imread(BEACH_LEFT), (225, 225)))
    ImageCompare().compare_images(BEACH_LEFT, small, resize_candidate=True, threshold=0.5, mask="top:10")
    assert resolved == [(450, 450)]


# --- blur ----------------------------------------------------------------------------------


def _noisy(name):
    image = cv2.imread(str(TESTDATA / name)).astype(np.int16)
    noise = np.random.default_rng(3).integers(-3, 4, image.shape)
    return np.clip(image + noise, 0, 255).astype(np.uint8)


def test_blur_lowers_the_score_of_noise(robot_variables, write_image):
    noisy = write_image("noisy.png", _noisy("Beach_left.jpg"))
    library = ImageCompare()
    with pytest.raises(AssertionError, match="different"):
        library.compare_images(BEACH_LEFT, noisy, threshold=0.005)
    library.compare_images(BEACH_LEFT, noisy, threshold=0.005, blur=True)


@pytest.mark.parametrize("pair", [("Beach_left.jpg", "Beach_right.jpg"), ("Farm_left.jpg", "Farm_right.jpg")])
def test_blur_keeps_real_changes(robot_variables, pair):
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*(str(TESTDATA / name) for name in pair), threshold=0.005, blur=True)


def test_blur_does_not_weaken_the_colour_check(robot_variables, write_image):
    reference, candidate = (np.full((200, 300, 3), 255, np.uint8) for _ in range(2))
    cv2.rectangle(reference, (50, 50), (250, 150), (0, 0, 255), -1)
    cv2.rectangle(candidate, (50, 50), (250, 150), (0, 130, 0), -1)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(
            write_image("r.png", reference), write_image("c.png", candidate), blur=True, threshold=0.05
        )


# --- block scores --------------------------------------------------------------------------


def test_worst_block_score_on_built_maps():
    assert worst_block_score(np.ones((64, 64)), 32) == 0.0
    ssim_map = np.ones((64, 64))
    ssim_map[32:, 32:] = -0.5
    assert worst_block_score(ssim_map, 32) == pytest.approx(1.5)
    ragged = np.ones((70, 70))
    ragged[64:, 64:] = 0.0
    assert worst_block_score(ragged, 32) == pytest.approx(1.0)


def _a4_pair():
    page = np.full((2339, 1654, 3), 255, np.uint8)
    for line in range(40):
        cv2.putText(page, f"Line {line} total 19.99 EUR", (100, 100 + 50 * line), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    changed = page.copy()
    cv2.putText(changed, "CHANGED", (1100, 600), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    return page, changed


def test_block_check_catches_a_local_change(robot_variables, write_image):
    page, changed = _a4_pair()
    paths = write_image("page.png", page), write_image("changed.png", changed)
    library = ImageCompare()
    library.compare_images(*paths, threshold=0.002)
    with pytest.raises(AssertionError, match="different"):
        library.compare_images(*paths, threshold=0.002, block_based_ssim=True)


def test_inverted_block_fails(robot_variables, write_image):
    """A 32x32 grid-aligned inverted block of noise: measured block score 1.824 (mean SSIM -0.824), global 0.033."""
    noise = np.random.default_rng(5).integers(0, 256, (256, 256, 3), dtype=np.uint8)
    inverted = noise.copy()
    inverted[64:96, 96:128] = 255 - inverted[64:96, 96:128]
    paths = write_image("noise.png", noise), write_image("inverted.png", inverted)
    ImageCompare().compare_images(*paths, threshold=0.5, check_color=False)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*paths, threshold=0.5, block_based_ssim=True, check_color=False)


@pytest.mark.parametrize("block_size", [0, -1, 32.5, True, "x"])
def test_block_size_must_be_a_positive_whole_number(robot_variables, block_size):
    with pytest.raises(ValueError, match="block_size"):
        ImageCompare().compare_images(BEACH_LEFT, BEACH_LEFT, block_based_ssim=True, block_size=block_size)


def test_block_size_is_configurable_and_logged(robot_variables, write_image, monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))
    page, changed = _a4_pair()
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(
            write_image("page.png", page),
            write_image("changed.png", changed),
            threshold=0.002,
            block_based_ssim=True,
            block_size=64,
        )
    assert any("worst 64 px block score" in m for m in messages)


def test_blur_does_not_change_pixel_budgets(robot_variables, write_image):
    reference = np.full((120, 400, 3), 255, np.uint8)
    candidate = reference.copy()
    cv2.putText(reference, "Total 19.99 EUR", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(candidate, "Total 18.99 EUR", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
    count = int(np.count_nonzero(cv2.absdiff(reference, candidate).max(axis=2) > 20))
    paths = write_image("r.png", reference), write_image("c.png", candidate)
    ImageCompare().compare_images(*paths, blur=True, max_diff_pixels=count)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*paths, blur=True, max_diff_pixels=count - 1)
