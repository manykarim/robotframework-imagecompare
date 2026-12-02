"""move_tolerance: shifted content passes, changed content (style, colour, new) never counts as moved."""

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare
from ImageCompare.diff import color_difference, find_moved_distance, find_moved_offset

BUTTON_GRAY = (239, 239, 239)


def _page(text_offset=(0, 0), button_fill=BUTTON_GRAY, border=(180, 180, 180), border_width=1, extra=None):
    """A small UI: a text block and a button, both drawable with changes."""
    page = np.full((240, 480, 3), 255, np.uint8)
    dx, dy = text_offset
    for line, text in enumerate(("Order 4711", "Total 19.99 EUR", "Status: shipped")):
        cv2.putText(
            page, text, (30 + dx, 50 + 35 * line + dy), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (30, 30, 30), 2, cv2.LINE_AA
        )
    cv2.rectangle(page, (300, 170), (440, 215), button_fill, -1)
    cv2.rectangle(page, (300, 170), (440, 215), border, border_width)
    cv2.putText(page, "Pay", (345, 202), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
    if extra:
        cv2.putText(page, extra, (300, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
    return page


def _area(image, y0=10, y1=150, x0=0, x1=330):
    return image[y0:y1, x0:x1]


# --- helper ----------------------------------------------------------------------------------


def test_shift_is_found():
    assert find_moved_offset(_area(_page()), _area(_page((2, 0))), 3) == (2, 0)
    assert find_moved_distance(_area(_page()), _area(_page((2, 0))), 3) == 2.0


def test_no_shift_gives_zero():
    assert find_moved_distance(_area(_page()), _area(_page()), 3) == 0.0


def test_flat_area_is_not_searched():
    flat = np.full((40, 40, 3), 200, np.uint8)
    assert find_moved_distance(flat, flat, 3) is None


def _residual_share(reference, candidate):
    return np.count_nonzero(color_difference(reference, candidate) > 20) / reference[..., 0].size


def test_residual_of_style_changes_and_shift():
    """Residual share of the button at offset 0 and of the text at the found offset.

    Measured on these fixtures (OpenCV 5.1 and 4.14): fill 64.59%, border 12.17%, 2 px shift 0.00%
    (E19 browser renders: 87.65%, 16.61%, 0.20%). The bound is 1%.
    """
    button = (slice(160, 225), slice(290, 450))
    reference = _page()[button]
    fill = _page(button_fill=(230, 150, 60))[button]
    border = _page(border=(60, 60, 60), border_width=2)[button]
    assert _residual_share(reference[3:-3, 3:-3], fill[3:-3, 3:-3]) > 0.5
    assert _residual_share(reference[3:-3, 3:-3], border[3:-3, 3:-3]) > 0.05
    assert find_moved_offset(reference, fill, 3) is None
    assert find_moved_offset(reference, border, 3) is None
    shifted = _area(_page((2, 0)))
    template = _area(_page())[3:-3, 3:-3]
    assert _residual_share(template, shifted[3:-3, 5 : 5 + template.shape[1]]) <= 0.01


# --- decision --------------------------------------------------------------------------------


@pytest.fixture
def compare(robot_variables, write_image, monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))

    def run(candidate, **kwargs):
        reference = write_image("reference.png", _page())
        candidate = write_image("candidate.png", candidate)
        ImageCompare().compare_images(reference, candidate, **kwargs)

    run.messages = messages
    return run


def test_shift_within_tolerance_passes(compare):
    compare(_page((2, 0)), move_tolerance=3)
    regions = [m for m in compare.messages if m.startswith("Movement: area at (")]
    assert regions and all("moved 2.00 px, within the 3 px tolerance" in m for m in regions)
    assert any("changed areas moved within the 3 px tolerance" in m for m in compare.messages)


def test_rejected_fill_is_logged(compare):
    with pytest.raises(AssertionError):
        compare(_page(button_fill=(230, 150, 60)), move_tolerance=5)
    assert any(
        m.startswith("Movement: area at (") and "could not be matched as moved content within 5 px" in m
        for m in compare.messages
    )


@pytest.mark.parametrize("tolerance", [None, 0])
def test_disabled_by_default_and_zero(compare, tolerance):
    with pytest.raises(AssertionError, match="different"):
        compare(_page((2, 0)), move_tolerance=tolerance)
    assert not any(m.startswith("Movement:") for m in compare.messages)


def test_no_changed_areas_fails():
    image = _page()
    difference = color_difference(image, image)
    assert ImageCompare()._only_moved(image, image, difference, 3) == (False, "no changed areas to search for movement")


def test_tiny_template_is_rejected():
    area = _page()[60:66, 30:36]
    assert find_moved_offset(area, area, 3) is None


def test_recoloured_full_width_band_is_not_movement(compare, write_image):
    # The band is uniform horizontally, so every horizontal offset matches equally well.
    def band(gray):
        image = np.full((120, 300, 3), 255, np.uint8)
        image[40:80] = gray
        return image

    reference, candidate = band(200), band(199)
    assert find_moved_offset(reference[20:100], candidate[20:100], 3) == (0, 0)
    paths = write_image("band_r.png", reference), write_image("band_c.png", candidate)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*paths, move_tolerance=3, check_color=False)


def test_shift_beyond_tolerance_fails(compare):
    with pytest.raises(AssertionError, match="different"):
        compare(_page((2, 0)), move_tolerance=1)


def test_diagonal_shift_needs_its_distance(compare):
    with pytest.raises(AssertionError, match="different"):
        compare(_page((3, 2)), move_tolerance=3)
    compare(_page((3, 2)), move_tolerance=4)


@pytest.mark.parametrize(
    "changed",
    [
        {"button_fill": (230, 150, 60)},
        {"border": (60, 60, 60), "border_width": 2},
        {"button_fill": (238, 238, 238)},
        {"extra": "NEW"},
    ],
    ids=["fill", "border", "subtle-recolour", "new-content"],
)
def test_changed_content_is_not_movement(compare, changed):
    with pytest.raises(AssertionError, match="different"):
        compare(_page(**changed), move_tolerance=5)


def test_subtle_recolour_is_reported_as_changed_in_place(compare):
    with pytest.raises(AssertionError):
        compare(_page(button_fill=(238, 238, 238)), move_tolerance=5)
    assert any("changed in place, it did not move" in m for m in compare.messages)


@pytest.mark.parametrize("tolerance", [-2, 1.5, True, "x"])
def test_invalid_tolerance_is_rejected(robot_variables, tolerance):
    with pytest.raises(ValueError, match="move_tolerance"):
        ImageCompare().compare_images("a.png", "b.png", move_tolerance=tolerance)


def test_string_tolerance_from_robot(compare):
    compare(_page((2, 0)), move_tolerance="3")
