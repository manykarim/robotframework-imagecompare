"""Colour-only change detection: colour swaps of equal brightness fail, compression noise doesn't."""

from pathlib import Path

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare
from ImageCompare.diff import color_only_pixels

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
RED = (0, 0, 255)  # BGR, gray 76
GREEN = (0, 130, 0)  # BGR, gray 76


def _rectangles():
    reference = np.full((200, 300, 3), 255, np.uint8)
    candidate = reference.copy()
    cv2.rectangle(reference, (50, 50), (250, 150), RED, -1)
    cv2.rectangle(candidate, (50, 50), (250, 150), GREEN, -1)
    return reference, candidate


def _ok_text():
    reference = np.full((120, 220, 3), 255, np.uint8)
    candidate = reference.copy()
    for image, colour in ((reference, RED), (candidate, GREEN)):
        cv2.putText(image, "OK", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 3, colour, 8, cv2.LINE_AA)
    return reference, candidate


def test_same_brightness():
    gray = cv2.cvtColor(np.array([[RED, GREEN]], np.uint8), cv2.COLOR_BGR2GRAY)
    assert abs(int(gray[0, 0]) - int(gray[0, 1])) <= 1


def test_red_green_rectangle():
    assert color_only_pixels(*_rectangles()) > 20_000


def test_red_green_text():
    assert color_only_pixels(*_ok_text()) > 0


def test_identical_images():
    reference, _ = _rectangles()
    assert color_only_pixels(reference, reference.copy()) == 0


@pytest.mark.parametrize("name", ["Beach_left.jpg", "Farm_left.jpg", "Beach_left.png"])
@pytest.mark.parametrize("quality", [95, 85, 70])
def test_jpeg_reencode_is_not_a_colour_change(name, quality):
    image = cv2.imread(str(TESTDATA / name))
    reencoded = cv2.imdecode(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])[1], cv2.IMREAD_COLOR)
    assert color_only_pixels(image, reencoded) == 0


@pytest.fixture
def pair(write_image):
    def make(images, prefix="pair"):
        reference, candidate = images
        return write_image(f"{prefix}_reference.png", reference), write_image(f"{prefix}_candidate.png", candidate)

    return make


def test_colour_swap_fails_by_default(robot_variables, pair, monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))
    with pytest.raises(AssertionError, match=r"^The compared images are different\.$"):
        ImageCompare().compare_images(*pair(_rectangles()))
    assert any("pixels changed colour without changing brightness" in m for m in messages)


def test_text_colour_change_fails(robot_variables, pair):
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*pair(_ok_text()))


def test_check_can_be_disabled(robot_variables, pair):
    ImageCompare().compare_images(*pair(_rectangles()), check_color=False)


def test_jpeg_reencode_passes_with_small_threshold(robot_variables, pair):
    image = cv2.imread(str(TESTDATA / "Beach_left.png"))
    reencoded = cv2.imdecode(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 70])[1], cv2.IMREAD_COLOR)
    ImageCompare().compare_images(*pair((image, reencoded)), threshold=0.05)


def test_masked_colour_change_passes(robot_variables, pair):
    mask = {"type": "coordinates", "x": 50, "y": 50, "width": 200, "height": 100}
    ImageCompare().compare_images(*pair(_rectangles()), mask=mask)


def test_identical_images_skip_the_check(robot_variables, pair, monkeypatch):
    monkeypatch.setattr(imagecompare.diff, "color_only_pixels", lambda *a, **k: pytest.fail("colour check ran"))
    reference, _ = _rectangles()
    ImageCompare().compare_images(*pair((reference, reference.copy())))
