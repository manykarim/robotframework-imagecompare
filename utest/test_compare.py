"""Compare Images outside Robot: threshold decision, identical-image fast path and error messages."""

from pathlib import Path

import cv2
import numpy as np
import pytest

from ImageCompare import ImageCompare
from ImageCompare.diff import grab_contours

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = str(TESTDATA / "Beach_left.jpg")
BEACH_RIGHT = str(TESTDATA / "Beach_right.jpg")


def test_smoke_same_file(robot_variables):
    ImageCompare().compare_images(BEACH_LEFT, BEACH_LEFT)


def test_fails_above_default_threshold(robot_variables, screenshots):
    with pytest.raises(AssertionError, match=r"^The compared images are different\.$"):
        ImageCompare().compare_images(BEACH_LEFT, BEACH_RIGHT)
    logged = screenshots()
    assert any("_rectangles_concat" in name for name in logged)
    assert any("_blended" in name for name in logged)


def test_passes_within_threshold(robot_variables, screenshots):
    ImageCompare(threshold=0.02).compare_images(BEACH_LEFT, BEACH_RIGHT)
    assert screenshots() == []


def test_score_is_one_minus_ssim(robot_variables):
    reference = cv2.imread(BEACH_LEFT)
    candidate = cv2.imread(BEACH_RIGHT)
    score = ImageCompare().check_for_differences(reference, candidate, threshold=1)["score"]
    assert score == pytest.approx(0.0183035356, abs=1e-9)


def test_identical_images_take_the_fast_path(robot_variables, screenshots, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("SSIM must not run for identical images")

    monkeypatch.setattr("ImageCompare.ssim.structural_similarity", fail)
    image = cv2.imread(BEACH_LEFT)
    assert ImageCompare().check_for_differences(image, image.copy(), threshold=0)["score"] == 0
    assert screenshots() == []


def test_score_equal_to_threshold_passes(robot_variables):
    score = ImageCompare().check_for_differences(cv2.imread(BEACH_LEFT), cv2.imread(BEACH_RIGHT), threshold=1)["score"]
    ImageCompare().compare_images(BEACH_LEFT, BEACH_RIGHT, threshold=score, check_color=False)


def test_identical_after_masking(robot_variables, monkeypatch, screenshots):
    # The date stamp differs, and the area mask covers it.
    def fail(*args, **kwargs):
        raise AssertionError("SSIM must not run for images that are identical after masking")

    monkeypatch.setattr("ImageCompare.ssim.structural_similarity", fail)
    ImageCompare().compare_images(
        str(TESTDATA / "Beach_left.png"),
        str(TESTDATA / "Beach_date.png"),
        placeholder_file=str(TESTDATA / "area_mask.json"),
    )
    assert screenshots() == []


def test_identical_images_still_logged_with_take_screenshots(robot_variables, screenshots):
    ImageCompare(take_screenshots=True).compare_images(BEACH_LEFT, BEACH_LEFT)
    logged = screenshots()
    assert len(logged) == 1
    assert "_compare_concat" in logged[0]


def test_dimension_mismatch(robot_variables, write_image):
    crop = write_image("crop.png", cv2.imread(BEACH_LEFT)[:200, :210])
    reference_shape = cv2.imread(BEACH_LEFT).shape
    with pytest.raises(AssertionError) as error:
        ImageCompare().compare_images(BEACH_LEFT, crop)
    message = str(error.value)
    assert message.startswith("The compared images have different dimensions:")
    assert f"reference:{reference_shape}" in message
    assert "candidate:(200, 210, 3)" in message


def test_tiny_identical_images_pass(robot_variables, write_image):
    image = np.random.default_rng(1).integers(0, 256, (8, 8, 3), dtype=np.uint8)
    ImageCompare().compare_images(write_image("a.png", image), write_image("b.png", image))


def test_tiny_different_images_fail_clearly(robot_variables, write_image):
    a = write_image("a.png", np.zeros((8, 8, 3), np.uint8))
    b = write_image("b.png", np.full((8, 8, 3), 255, np.uint8))
    with pytest.raises(AssertionError, match="at least 11x11 pixels"):
        ImageCompare().compare_images(a, b)


def test_grab_contours_handles_both_result_shapes():
    contours = [np.array([[[0, 0]], [[1, 1]]])]
    hierarchy = np.zeros((1, 1, 4), np.int32)
    assert grab_contours((contours, hierarchy)) is contours
    assert grab_contours((np.zeros((2, 2), np.uint8), contours, hierarchy)) is contours
    with pytest.raises(ValueError):
        grab_contours((contours,))
