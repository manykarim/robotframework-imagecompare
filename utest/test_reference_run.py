"""Reference runs: the on/off switch and the promotion of missing or differing references."""

import os
import shutil
from pathlib import Path

import pytest

import ImageCompare.imagecompare as imagecompare
from ImageCompare import ImageCompare

TESTDATA = Path(__file__).resolve().parent.parent / "atest" / "testdata"
BEACH_LEFT = TESTDATA / "Beach_left.jpg"
BEACH_RIGHT = TESTDATA / "Beach_right.jpg"


@pytest.fixture
def warnings(monkeypatch):
    calls = []
    monkeypatch.setattr(imagecompare.logger, "warn", lambda message, *args, **kwargs: calls.append(message))
    return calls


@pytest.mark.parametrize(
    ("setting", "variable", "expected"),
    [
        (None, "False", False),
        (None, "no", False),
        (None, "", False),
        (None, "True", True),
        (None, None, False),
        (False, "True", False),
        (True, None, True),
        ("off", "True", False),
    ],
)
def test_switch(robot_variables, setting, variable, expected):
    if variable is not None:
        robot_variables["${REFERENCE_RUN}"] = variable
    assert ImageCompare(reference_run=setting)._is_reference_run() is expected


def test_switch_off_outside_robot():
    assert ImageCompare()._is_reference_run() is False


def test_set_reference_run_overrides_variable(robot_variables):
    robot_variables["${REFERENCE_RUN}"] = "True"
    library = ImageCompare()
    library.set_reference_run(False)
    assert library._is_reference_run() is False


def test_promote_creates_directories_and_warns(tmp_path, warnings):
    reference = tmp_path / "new" / "nested" / "reference.jpg"
    ImageCompare()._promote(str(BEACH_LEFT), str(reference), "did not exist")
    assert reference.read_bytes() == BEACH_LEFT.read_bytes()
    assert len(warnings) == 1
    assert str(reference) in warnings[0]
    assert "did not exist" in warnings[0]


def test_promote_same_file_is_not_copied(tmp_path, warnings):
    reference = tmp_path / "reference.jpg"
    shutil.copyfile(BEACH_LEFT, reference)
    ImageCompare()._promote(str(reference), str(reference), "differed")
    assert reference.read_bytes() == BEACH_LEFT.read_bytes()


def test_missing_reference_without_reference_run(robot_variables, tmp_path):
    reference = tmp_path / "missing.jpg"
    with pytest.raises(AssertionError, match="The reference file does not exist") as error:
        ImageCompare().compare_images(str(reference), str(BEACH_LEFT))
    assert str(reference) in str(error.value)
    assert "REFERENCE_RUN" in str(error.value)
    assert not reference.exists()


def test_missing_reference_is_created_in_reference_run(robot_variables, tmp_path, warnings):
    robot_variables["${REFERENCE_RUN}"] = "True"
    reference = tmp_path / "new_dir_x" / "ref_missing.jpg"
    ImageCompare().compare_images(str(reference), str(BEACH_LEFT))
    assert reference.read_bytes() == BEACH_LEFT.read_bytes()
    assert "did not exist" in warnings[0]


@pytest.fixture
def reference_copy(tmp_path):
    reference = tmp_path / "reference.jpg"
    shutil.copyfile(BEACH_LEFT, reference)
    return reference


def test_string_false_does_not_overwrite(robot_variables, reference_copy):
    robot_variables["${REFERENCE_RUN}"] = "False"
    with pytest.raises(AssertionError, match=r"^The compared images are different\.$"):
        ImageCompare().compare_images(str(reference_copy), str(BEACH_RIGHT))
    assert reference_copy.read_bytes() == BEACH_LEFT.read_bytes()


def test_differing_candidate_replaces_reference(robot_variables, reference_copy, warnings):
    robot_variables["${REFERENCE_RUN}"] = "True"
    ImageCompare().compare_images(str(reference_copy), str(BEACH_RIGHT))
    assert reference_copy.read_bytes() == BEACH_RIGHT.read_bytes()
    assert "differed" in warnings[0]


def test_identical_candidate_leaves_reference_untouched(robot_variables, reference_copy, warnings):
    robot_variables["${REFERENCE_RUN}"] = "True"
    os.utime(reference_copy, (1_000_000_000, 1_000_000_000))
    ImageCompare().compare_images(str(reference_copy), str(BEACH_LEFT))
    assert reference_copy.stat().st_mtime == 1_000_000_000
    assert warnings == []


def test_difference_within_threshold_does_not_promote(robot_variables, reference_copy, warnings):
    robot_variables["${REFERENCE_RUN}"] = "True"
    os.utime(reference_copy, (1_000_000_000, 1_000_000_000))
    ImageCompare().compare_images(str(reference_copy), str(BEACH_RIGHT), threshold=0.05)
    assert reference_copy.stat().st_mtime == 1_000_000_000
    assert warnings == []


def test_different_dimensions_are_promoted(robot_variables, reference_copy, write_image, warnings):
    import cv2

    robot_variables["${REFERENCE_RUN}"] = "True"
    crop = write_image("crop.png", cv2.imread(str(BEACH_LEFT))[:200, :210])
    ImageCompare().compare_images(str(reference_copy), crop)
    assert reference_copy.read_bytes() == Path(crop).read_bytes()
    assert "differed" in warnings[0]


def test_unreadable_candidate_never_becomes_a_reference(robot_variables, tmp_path):
    robot_variables["${REFERENCE_RUN}"] = "True"
    candidate = tmp_path / "empty.png"
    candidate.write_bytes(b"")
    reference = tmp_path / "new" / "reference.png"
    with pytest.raises(AssertionError, match="No image could be read from"):
        ImageCompare().compare_images(str(reference), str(candidate))
    assert not reference.exists()


def test_masked_difference_leaves_reference_untouched(robot_variables, tmp_path, warnings):
    robot_variables["${REFERENCE_RUN}"] = "True"
    reference = tmp_path / "reference.png"
    shutil.copyfile(TESTDATA / "Beach_left.png", reference)
    os.utime(reference, (1_000_000_000, 1_000_000_000))
    ImageCompare().compare_images(str(reference), str(TESTDATA / "Beach_date.png"), mask="top:10;bottom:10")
    assert reference.stat().st_mtime == 1_000_000_000
    assert warnings == []


def test_tiny_differing_images(robot_variables, tmp_path, write_image, warnings):
    import numpy as np

    reference = tmp_path / "tiny.png"
    shutil.copyfile(write_image("a.png", np.zeros((8, 8, 3), np.uint8)), reference)
    candidate = write_image("b.png", np.full((8, 8, 3), 255, np.uint8))
    with pytest.raises(AssertionError, match="^Images must be at least 11x11 pixels"):
        ImageCompare().compare_images(str(reference), candidate)
    robot_variables["${REFERENCE_RUN}"] = "True"
    ImageCompare().compare_images(str(reference), candidate)
    assert reference.read_bytes() == Path(candidate).read_bytes()
    assert "differed" in warnings[0]


def test_missing_candidate_never_promotes(robot_variables, reference_copy):
    robot_variables["${REFERENCE_RUN}"] = "True"
    with pytest.raises(AssertionError, match="The candidate file does not exist"):
        ImageCompare().compare_images(str(reference_copy), str(reference_copy.parent / "missing.png"))
    assert reference_copy.read_bytes() == BEACH_LEFT.read_bytes()


def test_invalid_mask_never_promotes(robot_variables, reference_copy):
    robot_variables["${REFERENCE_RUN}"] = "True"
    with pytest.raises(ValueError, match="Unsupported mask type"):
        ImageCompare().compare_images(str(reference_copy), str(BEACH_RIGHT), mask={"type": "areaa"})
    assert reference_copy.read_bytes() == BEACH_LEFT.read_bytes()
