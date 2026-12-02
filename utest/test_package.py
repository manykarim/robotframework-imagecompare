import importlib.metadata
from pathlib import Path

import ImageCompare


def test_version_is_single_sourced():
    assert ImageCompare.__version__ == ImageCompare.ImageCompare.ROBOT_LIBRARY_VERSION


def test_installed_distribution_matches_source_version():
    assert importlib.metadata.version("robotframework-imagecompare") == ImageCompare.__version__


def test_fixtures_write_readable_images(solid_image, gradient_image, text_image_factory):
    for path in (solid_image, gradient_image, text_image_factory()):
        assert Path(path).stat().st_size > 0
