"""Pixel budgets and anti-aliasing tolerance (DocTest-compatible arguments)."""

import cv2
import numpy as np
import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare
from ImageCompare.diff import count_difference_pixels

RED = (0, 0, 255)
GREEN = (0, 130, 0)


def _text(text, offset=0, colour=(0, 0, 0), scale=1.0, thickness=2, size=(120, 400)):
    image = np.full((*size, 3), 255, np.uint8)
    cv2.putText(image, text, (20 + offset, 70), cv2.FONT_HERSHEY_SIMPLEX, scale, colour, thickness, cv2.LINE_AA)
    return image


def _textured(seed=0, size=(200, 300)):
    """A smooth texture, so that SSIM sees structure everywhere."""
    noise = np.random.default_rng(seed).integers(0, 256, (size[0] // 10, size[1] // 10, 3), dtype=np.uint8)
    return cv2.resize(noise, (size[1], size[0]), interpolation=cv2.INTER_LINEAR)


# --- counting ------------------------------------------------------------------------------


def test_counts_are_ints():
    image = _text("A")
    assert all(type(value) is int for value in count_difference_pixels(image, image, 20, True))


def test_uniform_small_change_is_not_counted():
    reference = _textured()
    candidate = cv2.add(reference, np.full_like(reference, 10))
    assert count_difference_pixels(reference, candidate, 20)[0] == 0


def test_shifted_text_is_mostly_antialiasing():
    differing, antialiased, _ = count_difference_pixels(_text("Total 19.99"), _text("Total 19.99", 1), 20, True)
    assert differing > 0 and antialiased / differing > 0.5


def test_filled_area_change_is_not_antialiasing():
    reference = np.full((100, 100, 3), 200, np.uint8)
    candidate = reference.copy()
    candidate[30:70, 30:70] = 100
    differing, antialiased, real = count_difference_pixels(reference, candidate, 20, True)
    assert real > 1000 and antialiased == 0


def test_colour_only_change_counts_only_in_plain_mode():
    reference = np.full((50, 50, 3), RED, np.uint8)
    candidate = np.full((50, 50, 3), GREEN, np.uint8)
    assert count_difference_pixels(reference, candidate, 20, True)[0] == 0
    assert count_difference_pixels(reference, candidate, 20, False)[0] == 2500


# --- validation ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kwargs", "name"),
    [
        ({"max_diff_pixels": -1}, "max_diff_pixels"),
        ({"max_diff_pixels": 2.5}, "max_diff_pixels"),
        ({"max_diff_pixels": True}, "max_diff_pixels"),
        ({"max_diff_pixels": "x"}, "max_diff_pixels"),
        ({"max_diff_ratio": 1.5}, "max_diff_ratio"),
        ({"max_diff_ratio": -0.1}, "max_diff_ratio"),
        ({"max_diff_ratio": "x"}, "max_diff_ratio"),
        ({"pixel_intensity_threshold": 300}, "pixel_intensity_threshold"),
        ({"pixel_intensity_threshold": -1}, "pixel_intensity_threshold"),
    ],
)
def test_invalid_budgets(robot_variables, write_image, kwargs, name):
    image = write_image("a.png", _text("A"))
    with pytest.raises(ValueError, match=name):
        ImageCompare().compare_images(image, image, **kwargs)


# --- decision ------------------------------------------------------------------------------


@pytest.fixture
def digit_pair(write_image):
    """A one-digit text change; returns (reference, candidate, changed pixel count at intensity 20)."""
    reference, candidate = _text("Total 19.99 EUR"), _text("Total 18.99 EUR")
    count = count_difference_pixels(reference, candidate, 20)[0]
    return write_image("digit_ref.png", reference), write_image("digit_cand.png", candidate), count


def test_default_fails_on_one_digit(robot_variables, digit_pair):
    reference, candidate, _ = digit_pair
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(reference, candidate)


def test_within_and_above_budget(robot_variables, digit_pair):
    reference, candidate, count = digit_pair
    ImageCompare().compare_images(reference, candidate, max_diff_pixels=count)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(reference, candidate, max_diff_pixels=count - 1)


def test_ratio_budget_and_both_must_hold(robot_variables, digit_pair):
    reference, candidate, count = digit_pair
    total = 120 * 400
    ImageCompare().compare_images(reference, candidate, max_diff_ratio=count / total)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(reference, candidate, max_diff_ratio=count / total, max_diff_pixels=count - 1)


def test_ignore_antialiasing_alone_means_budget_zero(robot_variables, write_image):
    reference = np.full((100, 100, 3), 200, np.uint8)
    candidate = reference.copy()
    candidate[30:70, 30:70] = 100
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(
            write_image("r.png", reference), write_image("c.png", candidate), ignore_antialiasing=True
        )


def test_change_below_intensity_threshold_passes_with_zero_budget(robot_variables, write_image):
    reference = _textured()
    candidate = cv2.add(reference, np.full_like(reference, 10))
    ImageCompare().compare_images(
        write_image("r.png", reference),
        write_image("c.png", candidate),
        max_diff_pixels=0,
        pixel_intensity_threshold=20,
    )


def test_edge_only_differences_pass_with_ignore_antialiasing(robot_variables, write_image):
    """A 1 px text shift: most differing pixels are on edges; a budget between real and all differing pixels decides."""
    reference, candidate = _text("Total 19.99 EUR"), _text("Total 19.99 EUR", 1)
    differing, antialiased, real = count_difference_pixels(reference, candidate, 20, True)
    budget = (real + differing) // 2
    assert real <= budget < differing
    paths = write_image("r.png", reference), write_image("c.png", candidate)
    ImageCompare().compare_images(*paths, ignore_antialiasing=True, max_diff_pixels=budget)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*paths, max_diff_pixels=budget)


def test_budget_never_fails_a_passing_comparison(robot_variables, digit_pair):
    reference, candidate, _ = digit_pair
    ImageCompare().compare_images(reference, candidate, threshold=0.5, max_diff_pixels=0)


def test_budget_is_logged(robot_variables, digit_pair, monkeypatch):
    messages = []
    monkeypatch.setattr(imagecompare.logger, "info", lambda m, html=False, **kw: messages.append(m))
    reference, candidate, count = digit_pair
    ImageCompare().compare_images(reference, candidate, max_diff_pixels=count, ignore_antialiasing=True)
    assert any(f"of {120 * 400} pixels differ by more than 20 (+" in m and "anti-aliasing" in m for m in messages)
    messages.clear()
    ImageCompare().compare_images(reference, candidate, max_diff_pixels=count)
    assert any(f"{count} of {120 * 400} pixels differ by more than 20 (+0 anti-aliasing)" in m for m in messages)


@pytest.mark.parametrize(
    "pair",
    [
        "rectangle",
        "ok",
        "thin",
    ],
)
def test_budgets_never_excuse_colour_changes(robot_variables, write_image, pair):
    if pair == "rectangle":
        reference, candidate = (np.full((200, 300, 3), 255, np.uint8) for _ in range(2))
        cv2.rectangle(reference, (50, 50), (250, 150), RED, -1)
        cv2.rectangle(candidate, (50, 50), (250, 150), GREEN, -1)
    elif pair == "ok":
        reference = _text("OK", colour=RED, scale=3, thickness=8, size=(150, 260))
        candidate = _text("OK", colour=GREEN, scale=3, thickness=8, size=(150, 260))
    else:
        reference = _text("Status: online", colour=RED, scale=0.6, thickness=1)
        candidate = _text("Status: online", colour=GREEN, scale=0.6, thickness=1)
    paths = write_image(f"{pair}_r.png", reference), write_image(f"{pair}_c.png", candidate)
    with pytest.raises(AssertionError, match="different"):
        ImageCompare().compare_images(*paths, ignore_antialiasing=True, max_diff_pixels=100)
    ImageCompare().compare_images(*paths, ignore_antialiasing=True, max_diff_pixels=100, check_color=False)


def test_rectangles_fall_back_below_intensity_threshold(robot_variables, monkeypatch):
    # A change below the intensity threshold passes any budget; if a comparison fails for another reason, the
    # highlight must still outline it instead of showing nothing.
    reference = _textured()
    candidate = reference.copy()
    candidate[50:90, 50:90] = cv2.add(candidate[50:90, 50:90], np.full((40, 40, 3), 10, np.uint8))
    outlined = []
    monkeypatch.setattr(imagecompare.diff, "highlight", lambda image, rects, **kw: outlined.append(rects) or image)
    library = ImageCompare()
    library._log_differences(reference, candidate, imagecompare.diff.color_difference(reference, candidate), 20)
    assert outlined[0]
