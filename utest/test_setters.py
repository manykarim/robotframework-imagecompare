"""Setter keywords, embedded screenshots and the screenshot directory."""

import base64
import re
from pathlib import Path

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = str(TESTDATA / "Beach_left.jpg")
BEACH_RIGHT = str(TESTDATA / "Beach_right.jpg")


@pytest.fixture
def html_messages(monkeypatch):
    messages = []
    monkeypatch.setattr(
        imagecompare.logger, "info", lambda message, html=False, **kw: html and messages.append(message)
    )
    return messages


def test_defaults():
    library = ImageCompare()
    assert library.embed_screenshots is False
    assert library.screenshot_dir == Path("screenshots")


@pytest.mark.parametrize(("screenshot_format", "mime"), [("jpg", "jpeg"), ("png", "png")])
def test_embedded_screenshots(robot_variables, tmp_path, html_messages, screenshot_format, mime):
    library = ImageCompare(embed_screenshots=True, screenshot_format=screenshot_format)
    with pytest.raises(AssertionError):
        library.compare_images(BEACH_LEFT, BEACH_RIGHT)
    assert len(html_messages) == 2
    assert all(f'src="data:image/{mime};base64,' in message for message in html_messages)
    assert not any("<a " in message for message in html_messages)
    encoded = re.search(r"base64,([^\"]+)", html_messages[0]).group(1)
    decoded = cv2.imdecode(np.frombuffer(base64.b64decode(encoded), np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None and decoded.shape[0] == 450
    assert not (tmp_path / "screenshots").exists()


def test_set_embed_screenshots_end_to_end(robot_variables, tmp_path, html_messages):
    library = ImageCompare(take_screenshots=True)
    library.set_embed_screenshots(True)
    library.compare_images(BEACH_LEFT, BEACH_LEFT)
    assert 'src="data:image/jpeg;base64,' in html_messages[0]
    assert not (tmp_path / "screenshots").exists()


def test_embedding_encode_error_warns(robot_variables, monkeypatch):
    warnings = []
    monkeypatch.setattr(imagecompare.logger, "warn", lambda m, *a, **k: warnings.append(m))

    def broken(*args, **kwargs):
        raise cv2.error("broken encoder")

    monkeypatch.setattr(imagecompare.cv2, "imencode", broken)
    ImageCompare(embed_screenshots=True)._log_image(np.zeros((10, 10, 3), np.uint8), "_x")
    assert warnings and "Could not encode screenshot" in warnings[0]


def _link(message):
    return re.search(r'src="([^"]+)"', message).group(1)


def test_relative_screenshot_dir(robot_variables, tmp_path, html_messages):
    robot_variables["${PABOTQUEUEINDEX}"] = "2"
    ImageCompare(screenshot_dir="img/compare", take_screenshots=True).compare_images(BEACH_LEFT, BEACH_LEFT)
    (link,) = map(_link, html_messages)
    assert link.startswith("img/compare/2-")
    assert (tmp_path / link).is_file()


def test_absolute_screenshot_dir(robot_variables, tmp_path, html_messages):
    folder = tmp_path / "abs" / "shots"
    library = ImageCompare(take_screenshots=True)
    library.set_screenshot_dir(str(folder))
    library.compare_images(BEACH_LEFT, BEACH_LEFT)
    (written,) = folder.iterdir()
    assert _link(html_messages[0]) == written.as_uri()


def test_setters_change_settings():
    library = ImageCompare()
    library.set_threshold("0.05")
    library.set_take_screenshots(True)
    library.set_show_diff(True)
    library.set_screenshot_format("JPEG")
    library.set_embed_screenshots(True)
    library.set_screenshot_dir("shots")
    assert library.threshold == 0.05
    assert library.take_screenshots is True
    assert library.show_diff is True
    assert library.screenshot_format == "jpg"
    assert library.embed_screenshots is True
    assert library.screenshot_dir == Path("shots")


def test_invalid_setter_values_keep_previous_value():
    library = ImageCompare(threshold=0.02, screenshot_format="png")
    with pytest.raises(ValueError, match="threshold"):
        library.set_threshold(1.5)
    with pytest.raises(ValueError, match="screenshot_format"):
        library.set_screenshot_format("gif")
    assert library.threshold == 0.02
    assert library.screenshot_format == "png"


def test_set_threshold_applies_and_per_call_wins(robot_variables):
    library = ImageCompare()
    library.set_threshold(0.05)
    library.compare_images(BEACH_LEFT, BEACH_RIGHT)
    with pytest.raises(AssertionError, match="different"):
        library.compare_images(BEACH_LEFT, BEACH_RIGHT, threshold=0.0)
