"""Generates the red/green fixture pair for atest/Color.robot."""

from pathlib import Path

import cv2
import numpy as np


def create_red_green_pair(directory):
    """Write a red and a green rectangle of the same brightness (gray 76); return both paths."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, colour in (("red.png", (0, 0, 255)), ("green.png", (0, 130, 0))):
        image = np.full((200, 300, 3), 255, np.uint8)
        cv2.rectangle(image, (50, 50), (250, 150), colour, -1)
        path = directory / name
        cv2.imencode(".png", image)[1].tofile(str(path))
        paths.append(str(path))
    return paths
