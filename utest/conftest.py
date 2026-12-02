"""Shared pytest fixtures.

Images are drawn with NumPy/OpenCV into ``tmp_path`` so that no binary test
data needs to be committed. Each fixture returns the path of a written PNG.
"""

import cv2
import numpy as np
import pytest

WIDTH, HEIGHT = 320, 200


def _write(path, image):
    ok, data = cv2.imencode(path.suffix, image)
    assert ok, f"could not encode {path}"
    data.tofile(str(path))
    return path


@pytest.fixture
def solid_image(tmp_path):
    """A uniform mid-gray image."""
    return _write(tmp_path / "solid.png", np.full((HEIGHT, WIDTH, 3), 128, np.uint8))


@pytest.fixture
def gradient_image(tmp_path):
    """A horizontal gray gradient, useful for SSIM tests with structure."""
    row = np.linspace(0, 255, WIDTH, dtype=np.uint8)
    image = np.repeat(np.tile(row, (HEIGHT, 1))[:, :, None], 3, axis=2)
    return _write(tmp_path / "gradient.png", image)


@pytest.fixture
def text_image_factory(tmp_path):
    """Return a function that writes black text on white and returns the path."""

    def make(text="Total 19.99 EUR", name="text.png"):
        image = np.full((HEIGHT, WIDTH, 3), 255, np.uint8)
        cv2.putText(image, text, (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
        return _write(tmp_path / name, image)

    return make
