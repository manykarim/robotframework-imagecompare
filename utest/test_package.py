import importlib.metadata

import cv2
import numpy as np
from robot.libdocpkg import LibraryDocumentation

import ImageCompare


def test_version_is_single_sourced():
    assert ImageCompare.__version__ == ImageCompare.ImageCompare.ROBOT_LIBRARY_VERSION


def test_libdoc_reports_the_library_version():
    assert LibraryDocumentation("ImageCompare").version == ImageCompare.__version__


def test_installed_distribution_matches_source_version():
    assert importlib.metadata.version("robotframework-imagecompare") == ImageCompare.__version__


def test_fixtures_write_readable_images(solid_image, gradient_image, text_image_factory):
    for path in (solid_image, gradient_image, text_image_factory()):
        image = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)
        assert image is not None and image.shape == (200, 320, 3)
