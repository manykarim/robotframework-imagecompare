"""Generates image fixtures for atest/Logging.robot."""

from pathlib import Path

import cv2
import numpy as np


def create_cropped_copy(source, target, width, height):
    """Write the top-left ``width`` x ``height`` pixels of ``source`` to ``target`` and return its path."""
    image = cv2.imdecode(np.fromfile(str(source), np.uint8), cv2.IMREAD_COLOR)
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(Path(target).suffix, image[: int(height), : int(width)])[1].tofile(str(target))
    return str(target)
