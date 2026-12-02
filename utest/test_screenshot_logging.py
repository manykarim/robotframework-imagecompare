"""What Compare Images writes to the log: screenshot files and links, highlighted regions and the summary."""

import re
from pathlib import Path

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare, diff
from ImageCompare.imagecompare import _format

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = str(TESTDATA / "Beach_left.jpg")
BEACH_RIGHT = str(TESTDATA / "Beach_right.jpg")


@pytest.fixture
def log(monkeypatch):
    """Capture logger.info and logger.warn calls as (level, message, html) tuples."""
    messages = []
    monkeypatch.setattr(
        imagecompare.logger, "info", lambda message, html=False, **kw: messages.append(("INFO", message, html))
    )
    monkeypatch.setattr(
        imagecompare.logger, "warn", lambda message, html=False, **kw: messages.append(("WARN", message, html))
    )
    return messages


def _links(messages):
    """Return the src of every logged image; the href must point at the same file."""
    links = []
    for _, message, html in messages:
        if html:
            src = re.search(r'src="([^"]+)"', message).group(1)
            assert re.search(r'href="([^"]+)"', message).group(1) == src
            links.append(src)
    return links


# --- screenshot_format -------------------------------------------------------------------


@pytest.mark.parametrize(("value", "expected"), [("jpg", "jpg"), ("JPEG", "jpg"), (".png", "png"), ("PNG", "png")])
def test_format_accepted(value, expected):
    assert _format(value) == expected


@pytest.mark.parametrize("value", ["gif", "..jpg"])
def test_format_rejected(value):
    with pytest.raises(ValueError, match="screenshot_format"):
        ImageCompare(screenshot_format=value)


def test_log_file_none_falls_back_to_output_dir(robot_variables, tmp_path):
    robot_variables["${LOG FILE}"] = "NONE"
    robot_variables["${OUTPUTDIR}"] = str(tmp_path / "out")
    ImageCompare(take_screenshots=True).compare_images(BEACH_LEFT, BEACH_LEFT)
    assert len(list((tmp_path / "out" / "screenshots").iterdir())) == 1


def test_log_image_outside_robot(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ImageCompare(take_screenshots=True)._log_image(np.zeros((20, 20, 3), np.uint8), "_outside")
    assert len(list((tmp_path / "screenshots").iterdir())) == 1


@pytest.mark.parametrize(("value", "extension", "magic"), [("JPEG", ".jpg", b"\xff\xd8"), ("png", ".png", b"\x89PNG")])
def test_format_written(robot_variables, screenshots, tmp_path, value, extension, magic):
    ImageCompare(take_screenshots=True, screenshot_format=value).compare_images(BEACH_LEFT, BEACH_LEFT)
    (name,) = screenshots()
    assert name.endswith(extension)
    assert (tmp_path / "screenshots" / name).read_bytes().startswith(magic)


# --- file name and link ------------------------------------------------------------------


@pytest.mark.parametrize("pabot_index", [None, "3"])
def test_link_matches_file(robot_variables, tmp_path, log, pabot_index):
    if pabot_index is not None:
        robot_variables["${PABOTQUEUEINDEX}"] = pabot_index
    ImageCompare(take_screenshots=True).compare_images(BEACH_LEFT, BEACH_LEFT)
    (link,) = _links(log)
    assert (tmp_path / link).is_file()
    if pabot_index is not None:
        assert Path(link).name.startswith("3-")


def test_link_uses_max_width(robot_variables, log):
    ImageCompare(take_screenshots=True).compare_images(BEACH_LEFT, BEACH_LEFT)
    (html,) = [message for _, message, is_html in log if is_html]
    assert "max-width:50%" in html
    assert not re.search(r"(?<!max-)width:\s*50%", html)


def test_unicode_output_directory(robot_variables, tmp_path):
    output = tmp_path / "Ergebnisse_äöü_日本"
    robot_variables["${LOG FILE}"] = str(output / "log.html")
    ImageCompare(take_screenshots=True).compare_images(BEACH_LEFT, BEACH_LEFT)
    (written,) = (output / "screenshots").iterdir()
    image = cv2.imdecode(np.fromfile(str(written), np.uint8), cv2.IMREAD_COLOR)
    assert image is not None and image.shape[0] == cv2.imread(BEACH_LEFT).shape[0]


def test_failed_write_warns_without_link(robot_variables, tmp_path, log):
    (tmp_path / "screenshots").write_text("a file where the screenshot folder should be")
    with pytest.raises(AssertionError, match=r"^The compared images are different\.$"):
        ImageCompare().compare_images(BEACH_LEFT, BEACH_RIGHT)
    warnings = [message for level, message, _ in log if level == "WARN"]
    assert warnings and all("Could not write screenshot" in w and "screenshots" in w for w in warnings)
    assert _links(log) == []


# --- what is logged ------------------------------------------------------------------------


def test_passing_comparison_logs_nothing_by_default(robot_variables, screenshots):
    ImageCompare(threshold=0.05).compare_images(BEACH_LEFT, BEACH_RIGHT)
    assert screenshots() == []


def test_passing_comparison_with_take_screenshots(robot_variables, screenshots):
    ImageCompare(threshold=0.05, take_screenshots=True).compare_images(BEACH_LEFT, BEACH_RIGHT)
    assert [name.split("_", 1)[1] for name in screenshots()] == ["compare_concat.jpg"]


@pytest.mark.parametrize(("show_diff", "expected"), [(False, 2), (True, 3)])
def test_failing_comparison_logs(robot_variables, screenshots, show_diff, expected):
    with pytest.raises(AssertionError):
        ImageCompare(show_diff=show_diff).compare_images(BEACH_LEFT, BEACH_RIGHT)
    kinds = sorted(name.split("_", 1)[1] for name in screenshots())
    assert len(kinds) == expected
    assert "rectangles_concat.jpg" in kinds and "blended.jpg" in kinds
    assert ("diff.jpg" in kinds) is show_diff


def test_failure_outlines_both_halves(robot_variables, write_image, tmp_path):
    reference = np.full((100, 100, 3), 255, np.uint8)
    candidate = reference.copy()
    candidate[40:60, 40:60] = 0
    with pytest.raises(AssertionError):
        ImageCompare(screenshot_format="png").compare_images(
            write_image("r.png", reference), write_image("c.png", candidate)
        )
    (side_by_side,) = (tmp_path / "screenshots").glob("*_rectangles_concat.png")
    image = cv2.imread(str(side_by_side))
    red = (image[..., 2] > 200) & (image[..., 1] < 50) & (image[..., 0] < 50)
    assert red[:, :100].any() and red[:, 100:].any()


def test_dimension_mismatch_logs_one_side_by_side(robot_variables, screenshots, write_image, tmp_path):
    crop = write_image("crop.png", cv2.imread(BEACH_LEFT)[:200, :300])
    with pytest.raises(AssertionError, match="^The compared images have different dimensions:"):
        ImageCompare().compare_images(BEACH_LEFT, crop)
    (name,) = screenshots()
    side_by_side = cv2.imread(str(tmp_path / "screenshots" / name))
    reference = cv2.imread(BEACH_LEFT)
    assert side_by_side.shape[:2] == (reference.shape[0], reference.shape[1] + 300)


def test_summary_for_failing_comparison(robot_variables, log):
    with pytest.raises(AssertionError):
        ImageCompare().compare_images(BEACH_LEFT, BEACH_RIGHT)
    (summary,) = [message for _, message, _ in log if message.startswith("Compare Images failed")]
    assert "difference score 0.0183035356" in summary
    assert "threshold 0.0" in summary
    assert re.search(r"\d+ changed pixels", summary)
    assert re.search(r"\(\d+\.\d{3} s\)$", summary)


def test_summary_for_identical_images(robot_variables, log, capsys):
    ImageCompare().compare_images(BEACH_LEFT, BEACH_LEFT)
    assert any(message.startswith("Compare Images passed: the images are pixel-identical") for _, message, _ in log)
    assert capsys.readouterr().out == ""


def test_summary_for_dimension_mismatch(robot_variables, log, write_image):
    crop = write_image("crop.png", cv2.imread(BEACH_LEFT)[:200, :300])
    with pytest.raises(AssertionError):
        ImageCompare().compare_images(BEACH_LEFT, crop)
    assert any("Compare Images failed: The compared images have different dimensions" in m for _, m, _ in log)


# --- diff helpers --------------------------------------------------------------------------


def _pair():
    reference = np.full((200, 200, 3), 255, np.uint8)
    return reference, reference.copy()


def test_rectangle_around_large_change():
    reference, candidate = _pair()
    candidate[50:90, 60:100] = 0
    (rect,) = diff.diff_rectangles(diff.color_difference(reference, candidate))
    assert rect["x"] <= 60 and rect["y"] <= 50
    assert rect["x"] + rect["width"] >= 100 and rect["y"] + rect["height"] >= 90


def test_tiny_change_still_highlighted():
    reference, candidate = _pair()
    candidate[100:103, 100:103] = 0
    (rect,) = diff.diff_rectangles(diff.color_difference(reference, candidate))
    assert rect["x"] <= 100 <= rect["x"] + rect["width"]
    assert rect["y"] <= 100 <= rect["y"] + rect["height"]


def test_small_regions_dropped_next_to_large_ones():
    reference, candidate = _pair()
    candidate[10:50, 10:50] = 0
    candidate[150:152, 150:152] = 0
    (rect,) = diff.diff_rectangles(diff.color_difference(reference, candidate))
    assert rect["x"] <= 10 and rect["x"] + rect["width"] >= 50


def test_identical_images_have_no_rectangles():
    reference, candidate = _pair()
    assert diff.diff_rectangles(diff.color_difference(reference, candidate)) == []


def test_hue_only_change_is_a_difference():
    reference = np.full((20, 20, 3), (0, 0, 200), np.uint8)
    candidate = np.full((20, 20, 3), (0, 100, 0), np.uint8)
    assert diff.color_difference(reference, candidate).min() > 0


def test_concatenate_pads_shorter_image():
    tall = np.zeros((450, 450, 3), np.uint8)
    short = np.zeros((200, 300, 3), np.uint8)
    combined = diff.concatenate_safely(tall, short)
    assert combined.shape == (450, 750, 3)
    assert (combined[200:, 450:] == diff.PAD_COLOR).all()


def test_concatenate_grayscale_and_colour():
    gray = np.zeros((10, 10), np.uint8)
    colour = np.zeros((10, 10, 3), np.uint8)
    assert diff.concatenate_safely(gray, colour).shape == (10, 20, 3)
