"""Image Should Contain Template: matching, crop arguments, errors and logged evidence."""

from pathlib import Path

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare
from ImageCompare.io import load_image

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = str(TESTDATA / "Beach_left.jpg")


@pytest.fixture
def templates(write_image):
    """Template fixtures generated into tmp_path: name -> path."""
    beach = load_image(BEACH_LEFT)
    farm = load_image(TESTDATA / "Farm_left.jpg")
    exact = beach[120:170, 200:300]
    bordered = np.full((70, 120, 3), (0, 255, 255), np.uint8)
    bordered[10:60, 10:110] = exact
    jpeg = cv2.imdecode(cv2.imencode(".jpg", exact, [cv2.IMWRITE_JPEG_QUALITY, 90])[1], cv2.IMREAD_COLOR)
    black_image = np.zeros((100, 100, 3), np.uint8)
    return {
        "exact": write_image("exact.png", exact),
        "farm": write_image("farm.png", farm[100:150, 100:200]),
        "bordered": write_image("bordered.png", bordered),
        "jpeg": write_image("jpeg.png", jpeg),
        "black_image": write_image("black_image.png", black_image),
        "black_template": write_image("black_template.png", black_image[:20, :20]),
        "too_large": write_image("too_large.png", np.zeros((500, 500, 3), np.uint8)),
    }


@pytest.fixture
def log(monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append((m, html)))
    return messages


def test_fixtures_load(templates):
    assert all(load_image(path) is not None for path in templates.values())


def test_exact_crop_is_found(robot_variables, templates):
    match = ImageCompare().image_should_contain_template(BEACH_LEFT, templates["exact"])
    assert match["pt1"] == (200, 120)
    assert match["pt2"] == (300, 170)
    assert match["confidence"] >= 0.999999
    assert type(match["confidence"]) is float and type(match["pt1"][0]) is int


def test_template_not_present(robot_variables, templates):
    with pytest.raises(
        AssertionError, match=r"^The Template was not found in the Image\. Best match confidence: 0\.\d+"
    ):
        ImageCompare().image_should_contain_template(BEACH_LEFT, templates["farm"])


def test_jpeg_template_within_threshold(robot_variables, templates):
    with pytest.raises(AssertionError):
        ImageCompare().image_should_contain_template(BEACH_LEFT, templates["jpeg"])
    assert ImageCompare().image_should_contain_template(BEACH_LEFT, templates["jpeg"], threshold=0.01)["pt1"] == (
        200,
        120,
    )


def test_cropped_template(robot_variables, templates):
    match = ImageCompare().image_should_contain_template(
        BEACH_LEFT, templates["bordered"], tpl_crop_x1=10, tpl_crop_y1=10, tpl_crop_x2=110, tpl_crop_y2=60
    )
    assert (match["pt1"], match["pt2"]) == ((200, 120), (300, 170))


def test_crop_starting_at_zero(robot_variables, templates):
    match = ImageCompare().image_should_contain_template(
        BEACH_LEFT, templates["exact"], tpl_crop_x1=0, tpl_crop_y1=0, tpl_crop_x2=50, tpl_crop_y2=25
    )
    assert match["pt1"] == (200, 120)


def test_black_on_black(robot_variables, templates):
    match = ImageCompare().image_should_contain_template(templates["black_image"], templates["black_template"])
    assert match["confidence"] == 1.0


def test_black_template_found_only_in_a_black_area(robot_variables, write_image):
    image = np.full((100, 100, 3), 255, np.uint8)
    image[60:90, 30:60] = 0
    path = write_image("white_with_black.png", image)
    template = write_image("black_20.png", np.zeros((20, 20, 3), np.uint8))
    match = ImageCompare().image_should_contain_template(path, template)
    assert 30 <= match["pt1"][0] <= 40 and 60 <= match["pt1"][1] <= 70
    white = write_image("white.png", np.full((100, 100, 3), 255, np.uint8))
    with pytest.raises(AssertionError, match="not found"):
        ImageCompare().image_should_contain_template(white, template)


def test_opencv5_float_noise_is_tolerated(robot_variables, templates, monkeypatch):
    real = cv2.matchTemplate

    def noisy(image, template, method):
        return real(image, template, method) + np.float32(1.84e-7)

    monkeypatch.setattr(imagecompare.cv2, "matchTemplate", noisy)
    assert ImageCompare().image_should_contain_template(BEACH_LEFT, templates["exact"])["pt1"] == (200, 120)


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"template": "missing.png"}, AssertionError, "The template file does not exist: missing.png"),
        ({"tpl_crop_x1": 1, "tpl_crop_y1": 1}, ValueError, "tpl_crop_x1, tpl_crop_y1, tpl_crop_x2 and tpl_crop_y2"),
        ({"tpl_crop_x1": 0, "tpl_crop_y1": 0, "tpl_crop_x2": 101, "tpl_crop_y2": 10}, ValueError, "tpl_crop_x1"),
        ({"tpl_crop_x1": 5, "tpl_crop_y1": 0, "tpl_crop_x2": 5, "tpl_crop_y2": 10}, ValueError, "tpl_crop_x1"),
        ({"template": "too_large"}, ValueError, r"template \(500x500\) is larger than the image \(450x450\)"),
        ({"threshold": 2}, ValueError, "threshold"),
        ({"tpl_crop_x1": 0.5, "tpl_crop_y1": 0, "tpl_crop_x2": 10, "tpl_crop_y2": 10}, ValueError, "whole numbers"),
        ({"tpl_crop_x1": True, "tpl_crop_y1": 0, "tpl_crop_x2": 10, "tpl_crop_y2": 10}, ValueError, "whole numbers"),
        ({"tpl_crop_x1": "a", "tpl_crop_y1": 0, "tpl_crop_x2": 10, "tpl_crop_y2": 10}, ValueError, "tpl_crop_x1"),
    ],
)
def test_invalid_inputs(robot_variables, templates, kwargs, error, message):
    arguments = {"template": templates["exact"], **kwargs}
    if arguments["template"] in templates:
        arguments["template"] = templates[arguments["template"]]
    with pytest.raises(error, match=message):
        ImageCompare().image_should_contain_template(BEACH_LEFT, **arguments)


def _images(log):
    return [m for m, html in log if html and "<img" in m]


def _outline_colour(tmp_path, suffix):
    """Return the path of the single logged screenshot with ``suffix``."""
    (path,) = (tmp_path / "screenshots").glob(f"*{suffix}.png")
    return path


def test_failure_logs_red_outline(robot_variables, templates, log, tmp_path):
    with pytest.raises(AssertionError):
        ImageCompare(screenshot_format="png").image_should_contain_template(BEACH_LEFT, templates["farm"])
    assert len(_images(log)) == 1
    assert "_template_not_found" in _images(log)[0]
    assert any(m.startswith("Template not found") and "confidence" in m for m, _ in log)
    image = cv2.imread(str(_outline_colour(tmp_path, "_template_not_found")))
    red = (image[..., 2] == 255) & (image[..., 1] == 0) & (image[..., 0] == 0)
    assert red.sum() > 200


def test_pass_with_screenshots_logs_green_outline(robot_variables, templates, log, tmp_path):
    ImageCompare(screenshot_format="png").image_should_contain_template(
        BEACH_LEFT, templates["exact"], take_screenshots=True
    )
    assert len(_images(log)) == 1
    assert "_template_match" in _images(log)[0]
    image = cv2.imread(str(_outline_colour(tmp_path, "_template_match")))
    # The outline runs along the match rectangle (200, 120)-(300, 170).
    assert (image[120, 210:290] == (0, 255, 0)).all()


def test_pass_without_screenshots_logs_text_only(robot_variables, templates, log):
    ImageCompare().image_should_contain_template(BEACH_LEFT, templates["exact"])
    assert _images(log) == []
    assert any(m.startswith("Template found: best match at (200, 120)-(300, 170)") for m, _ in log)
