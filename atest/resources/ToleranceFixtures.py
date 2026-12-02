"""Generates the one-digit text change for atest/Tolerance.robot."""

from pathlib import Path

import cv2
import numpy as np


def create_digit_change(directory):
    """Write 'Total 19.99 EUR' and 'Total 18.99 EUR'; return both paths and the number of changed pixels."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    images = []
    for text in ("Total 19.99 EUR", "Total 18.99 EUR"):
        image = np.full((120, 400, 3), 255, np.uint8)
        cv2.putText(image, text, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
        images.append(image)
    paths = []
    for name, image in zip(("digit_reference.png", "digit_candidate.png"), images, strict=True):
        path = directory / name
        cv2.imencode(".png", image)[1].tofile(str(path))
        paths.append(str(path))
    changed = int(np.count_nonzero(cv2.absdiff(*images).max(axis=2) > 20))
    return paths[0], paths[1], changed
