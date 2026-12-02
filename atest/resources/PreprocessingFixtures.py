"""Generates fixtures for atest/Preprocessing.robot."""

from pathlib import Path

import cv2
import numpy as np


def _write(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(".png", image)[1].tofile(str(path))
    return str(path)


def create_downscaled_copy(source, directory):
    """Write ``source`` scaled to half its size and return the path."""
    image = cv2.imdecode(np.fromfile(str(source), np.uint8), cv2.IMREAD_COLOR)
    half = cv2.resize(image, (image.shape[1] // 2, image.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return _write(Path(directory) / "half.png", half)


def create_page_with_local_change(directory):
    """Write an A4 text page and a copy with one added word; return both paths."""
    page = np.full((2339, 1654, 3), 255, np.uint8)
    for line in range(40):
        cv2.putText(page, f"Line {line} total 19.99 EUR", (100, 100 + 50 * line), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    changed = page.copy()
    cv2.putText(changed, "CHANGED", (1100, 600), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
    return _write(Path(directory) / "page.png", page), _write(Path(directory) / "page_changed.png", changed)
