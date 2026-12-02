"""Typed import and keyword arguments: validators, unknown-argument warnings and DPI scoping."""

import json
from pathlib import Path

import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare
from ImageCompare.CompareImage import CompareImage
from ImageCompare.imagecompare import _dpi, _threshold

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = str(TESTDATA / "Beach_left.jpg")
MASK_25_4_MM = json.dumps({"type": "coordinates", "x": 0, "y": 0, "width": 25.4, "height": 25.4, "unit": "mm"})


@pytest.mark.parametrize(("value", "expected"), [("0.1", 0.1), (0, 0.0), (1, 1.0), ("0", 0.0)])
def test_threshold_valid(value, expected):
    assert _threshold(value) == expected


@pytest.mark.parametrize("value", [-0.1, 1.5, "abc", None])
def test_threshold_invalid(value):
    with pytest.raises(ValueError, match="threshold"):
        _threshold(value)


@pytest.mark.parametrize(("value", "expected"), [("200", 200), (72, 72)])
def test_dpi_valid(value, expected):
    assert _dpi(value) == expected


@pytest.mark.parametrize("value", [None, 0, -1, "x", True, 72.5, "72.5"])
def test_dpi_invalid(value):
    with pytest.raises(ValueError, match="DPI"):
        _dpi(value)


def test_import_defaults():
    library = ImageCompare()
    assert library.threshold == 0.0
    assert library.dpi == 72
    assert library.show_diff is False
    assert library.take_screenshots is False


def test_import_rejects_out_of_range_threshold():
    with pytest.raises(ValueError, match="threshold"):
        ImageCompare(threshold=1.5)


@pytest.fixture
def warnings(monkeypatch):
    calls = []
    monkeypatch.setattr(imagecompare.logger, "warn", lambda message, *args, **kwargs: calls.append(message))
    return calls


def test_unknown_import_argument_warns(warnings):
    ImageCompare(pdf_rendering_engine="ghostscript")
    assert len(warnings) == 1
    assert "pdf_rendering_engine" in warnings[0]


def test_unknown_keyword_argument_warns_and_compares(warnings, robot_variables):
    ImageCompare().compare_images(BEACH_LEFT, BEACH_LEFT, placeholderfile="masks.json")
    assert len(warnings) == 1
    assert "placeholderfile" in warnings[0]


def test_per_call_threshold_does_not_persist(robot_variables, screenshots):
    library = ImageCompare()
    beach_right = str(TESTDATA / "Beach_right.jpg")
    library.compare_images(BEACH_LEFT, beach_right, threshold=0.05)
    assert library.threshold == 0.0
    # The per-call threshold also decides about the difference screenshots: none for a pass.
    assert screenshots() == []
    with pytest.raises(AssertionError, match="different"):
        library.compare_images(BEACH_LEFT, beach_right)


@pytest.mark.parametrize(("dpi", "expected_width"), [(None, 72), (200, 200)])
def test_mm_mask_uses_dpi(dpi, expected_width):
    kwargs = {} if dpi is None else {"DPI": dpi}
    image = CompareImage(BEACH_LEFT, mask=MASK_25_4_MM, **kwargs)
    assert image.placeholders[0]["width"] == expected_width


@pytest.mark.parametrize(("unit", "value", "expected"), [("in", 1, 72), ("pt", 72, 72), ("cm", 2.54, 72)])
def test_physical_units_at_default_dpi(unit, value, expected):
    mask = json.dumps({"type": "coordinates", "x": 0, "y": 0, "width": value, "height": value, "unit": unit})
    assert CompareImage(BEACH_LEFT, mask=mask).placeholders[0]["width"] == expected


@pytest.mark.parametrize(("unit", "value", "expected"), [("in", 1, 200), ("pt", 36, 100), ("cm", 2.54, 200)])
def test_physical_units_at_200_dpi(unit, value, expected):
    mask = json.dumps({"type": "coordinates", "x": 0, "y": 0, "width": value, "height": value, "unit": unit})
    assert CompareImage(BEACH_LEFT, mask=mask, DPI=200).placeholders[0]["width"] == expected


def test_explicit_none_dpi_means_72():
    mask = json.dumps({"type": "coordinates", "x": 0, "y": 0, "width": 1, "height": 1, "unit": "in"})
    assert CompareImage(BEACH_LEFT, mask=mask, DPI=None).placeholders[0]["width"] == 72


def test_invalid_dpi_on_import_and_call(robot_variables):
    with pytest.raises(ValueError, match="DPI"):
        ImageCompare(DPI=0)
    with pytest.raises(ValueError, match="DPI"):
        ImageCompare().compare_images("missing.png", "missing.png", DPI=-1)


@pytest.mark.parametrize(("take_screenshots", "expected"), [(False, 0), (True, 1)])
def test_take_screenshots_on_passing_comparison(robot_variables, screenshots, take_screenshots, expected):
    ImageCompare(take_screenshots=take_screenshots).compare_images(BEACH_LEFT, BEACH_LEFT)
    assert len(screenshots()) == expected


def test_per_call_dpi_does_not_persist(robot_variables, monkeypatch):
    used = []

    def recording_compare_image(*args, **kwargs):
        used.append(kwargs["DPI"])
        return CompareImage(*args, **kwargs)

    monkeypatch.setattr(imagecompare, "CompareImage", recording_compare_image)
    library = ImageCompare(DPI=150)
    library.compare_images(BEACH_LEFT, BEACH_LEFT, mask=MASK_25_4_MM, DPI=300)
    library.compare_images(BEACH_LEFT, BEACH_LEFT, mask=MASK_25_4_MM)
    assert used == [300, 300, 150, 150]
    assert library.dpi == 150
