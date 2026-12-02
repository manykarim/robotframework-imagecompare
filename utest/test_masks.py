"""Mask parsing (load_masks), validation and resolution to pixel rectangles (resolve)."""

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from ImageCompare import ImageCompare
from ImageCompare.masks import load_masks, resolve

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
TOP = {"type": "area", "location": "top", "percent": 10}
BOTTOM = {"type": "area", "location": "bottom", "percent": 10}


# --- load_masks: input forms ---------------------------------------------------------


@pytest.mark.parametrize("empty", [None, "", [], {}])
def test_no_masks(empty):
    assert load_masks(None, empty) == []
    assert load_masks(empty, None) == []


def test_json_object_string():
    assert load_masks(mask=json.dumps(TOP)) == [TOP]


def test_json_list_string():
    assert load_masks(mask=json.dumps([TOP, BOTTOM])) == [TOP, BOTTOM]


def test_dict_and_list():
    assert load_masks(mask=TOP) == [TOP]
    assert load_masks(mask=[TOP, BOTTOM]) == [TOP, BOTTOM]


def test_shorthand():
    masks = load_masks(mask="top:10; Bottom:5;")
    assert [(m["location"], float(m["percent"])) for m in masks] == [("top", 10.0), ("bottom", 5.0)]
    assert all(m["type"] == "area" and m["page"] == "all" for m in masks)


def test_placeholder_file_path():
    masks = load_masks(placeholder_file=str(TESTDATA / "area_mask.json"))
    assert [m["location"] for m in masks] == ["top", "bottom"]


def test_placeholder_file_as_data():
    assert load_masks(placeholder_file=[TOP]) == [TOP]
    assert load_masks(placeholder_file=TOP) == [TOP]


def test_file_and_mask_combined(tmp_path):
    path = tmp_path / "top.json"
    path.write_text(json.dumps(TOP), encoding="utf-8")
    masks = load_masks(placeholder_file=str(path), mask="bottom:10")
    assert [m["location"] for m in masks] == ["top", "bottom"]


# --- load_masks: errors ----------------------------------------------------------------


def test_missing_placeholder_file(tmp_path):
    path = tmp_path / "nonexistent.json"
    with pytest.raises(ValueError, match="Placeholder file does not exist") as error:
        load_masks(placeholder_file=str(path))
    assert str(path) in str(error.value)


def test_placeholder_file_with_invalid_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text('[{"type": "area",', encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON") as error:
        load_masks(placeholder_file=str(path))
    assert str(path) in str(error.value)


def test_non_object_entry():
    with pytest.raises(ValueError, match="must be a JSON object"):
        load_masks(mask="[1, 2]")


@pytest.mark.parametrize("text", ["middle:10", "top", "not a mask"])
def test_neither_json_nor_shorthand(text):
    with pytest.raises(ValueError, match="neither JSON nor the 'location:percent' shorthand") as error:
        load_masks(mask=text)
    assert text in str(error.value)


@pytest.mark.parametrize(
    ("mask", "message"),
    [
        ({"type": "areaa", "location": "top", "percent": 10}, "Unsupported mask type 'areaa'"),
        ({"type": "area", "location": "middle"}, "needs a 'location' out of top, bottom, left, right"),
        ({"type": "area", "location": "top", "percent": 150}, "percent must be between 0 and 100"),
        ({"type": "area", "location": "top", "percent": "ten"}, "non-numeric 'percent'"),
        ({"type": "coordinates", "x": 0, "y": 0, "width": 1, "height": 1, "unit": "yd"}, "Unsupported unit 'yd'"),
        ({"type": "coordinates", "x": 0, "y": 0, "width": 1}, "missing height"),
        ({"type": "area", "location": "top", "page": "first"}, "Invalid page 'first'"),
        ("top:abc", "non-numeric 'percent'"),
        (";;", "neither JSON nor"),
        ({"type": "coordinate", "x": 0, "y": 0, "width": 1, "height": 1}, "Unsupported mask type 'coordinate'"),
        ({"type": "area", "location": "top", "page": True}, "Invalid page True"),
        ({"type": "area", "location": "top", "page": 1.5}, "Invalid page 1.5"),
        ({"type": "area", "location": "top", "percent": True}, "non-numeric 'percent'"),
        ({"type": "coordinates", "x": float("nan"), "y": 0, "width": 1, "height": 1}, "non-finite 'x'"),
        ({"type": "coordinates", "x": 0, "y": 0, "width": -5, "height": 1}, "negative width or height"),
        # Masks for other pages are validated too, even though they are not applied.
        ({"type": "areaa", "page": 2}, "Unsupported mask type 'areaa'"),
    ],
)
def test_invalid_masks_name_the_problem(mask, message):
    with pytest.raises(ValueError, match=message) as error:
        load_masks(mask=mask)
    if isinstance(mask, dict):
        assert str(mask) in str(error.value)


def test_placeholder_file_not_utf8(tmp_path):
    path = tmp_path / "latin1.json"
    path.write_bytes('{"type": "area", "location": "top", "name": "Kopfzeile ä"}'.encode("latin-1"))
    with pytest.raises(ValueError, match="not UTF-8 text") as error:
        load_masks(placeholder_file=str(path))
    assert str(path) in str(error.value)


@pytest.mark.parametrize(("unit", "value"), [("cm", 2.54), ("in", 1)])
def test_cm_and_in_at_default_dpi(unit, value):
    mask = {"type": "coordinates", "x": 0, "y": 0, "width": value, "height": value, "unit": unit}
    assert resolve([mask], 100, 100, 72)[0]["width"] == 72


# --- resolve ---------------------------------------------------------------------------


def test_area_top_of_450px_image():
    assert resolve([TOP], 300, 450, 72) == [{"x": 0, "y": 0, "width": 300, "height": 45}]


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("bottom", {"x": 0, "y": 405, "width": 300, "height": 45}),
        ("left", {"x": 0, "y": 0, "width": 30, "height": 450}),
        ("right", {"x": 270, "y": 0, "width": 30, "height": 450}),
    ],
)
def test_area_locations(location, expected):
    assert resolve([{"type": "area", "location": location}], 300, 450, 72) == [expected]


def test_millimetres_at_200_dpi():
    mask = {"type": "coordinates", "x": 25.4, "y": 0, "width": 25.4, "height": 10, "unit": "mm"}
    rect = resolve([mask], 1000, 1000, 200)[0]
    assert (rect["x"], rect["width"]) == (200, 200)


def test_points_at_default_dpi():
    mask = {"type": "coordinates", "x": 1, "y": 1, "width": 1, "height": 1, "unit": "pt"}
    assert resolve([mask], 100, 100, 72) == [{"x": 1, "y": 1, "width": 1, "height": 1}]


@pytest.mark.parametrize("page", [None, "all", "ALL", 1, "1"])
def test_pages_applied(page):
    assert len(resolve([{**TOP, "page": page}], 100, 100, 72)) == 1


@pytest.mark.parametrize("page", [2, "3"])
def test_other_pages_skipped(page):
    assert resolve([{**TOP, "page": page}], 100, 100, 72) == []


def test_readme_example_with_string_page():
    masks = [
        {"page": "1", "type": "area", "location": "top", "percent": 10},
        {"page": "all", "type": "area", "location": "bottom", "percent": 10},
    ]
    assert len(resolve(load_masks(mask=masks), 100, 100, 72)) == 2


def test_empty_rectangles_dropped():
    assert resolve([{"type": "area", "location": "top", "percent": 0}], 100, 100, 72) == []


# --- applying masks --------------------------------------------------------------------


def test_masks_are_drawn_on_copies(robot_variables, monkeypatch):
    loaded = []
    original = cv2.imread(str(TESTDATA / "Beach_left.png"))
    from ImageCompare import imagecompare

    real_compare_image = imagecompare.CompareImage

    def recording_compare_image(*args, **kwargs):
        image = real_compare_image(*args, **kwargs)
        loaded.append(image.opencv_images[0])
        return image

    monkeypatch.setattr(imagecompare, "CompareImage", recording_compare_image)
    ImageCompare().compare_images(
        str(TESTDATA / "Beach_left.png"), str(TESTDATA / "Beach_date.png"), mask="top:10;bottom:10"
    )
    assert np.array_equal(loaded[0], original)
    assert np.array_equal(loaded[1], cv2.imread(str(TESTDATA / "Beach_date.png")))


def test_masked_areas_are_logged(robot_variables, monkeypatch):
    from ImageCompare import imagecompare

    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))
    ImageCompare().compare_images(
        str(TESTDATA / "Beach_left.png"), str(TESTDATA / "Beach_date.png"), mask="top:10;bottom:10"
    )
    assert (
        "Masked areas (px): [{'x': 0, 'y': 0, 'width': 450, 'height': 45}, "
        "{'x': 0, 'y': 405, 'width': 450, 'height': 45}]"
    ) in messages


def test_margin_extends_mask_by_5px():
    image = np.zeros((40, 40, 3), np.uint8)
    masked = ImageCompare()._apply_masks(image, [{"x": 10, "y": 10, "width": 10, "height": 10}])
    filled = np.argwhere(masked[..., 0] == 255)
    assert filled.min(axis=0).tolist() == [5, 5]
    assert filled.max(axis=0).tolist() == [25, 25]
    assert not image.any()
