"""Generates image fixtures for atest/Loading.robot."""

from pathlib import Path

import cv2
import numpy as np


def create_transparent_pair(directory):
    """Write two PNGs with the same visible pixels and different colours under full transparency.

    Returns the two paths. The hidden colour is black in the first file and red in the second.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    visible = np.random.default_rng(0).integers(0, 256, (64, 64, 3), dtype=np.uint8)
    alpha = np.full((64, 64), 255, np.uint8)
    alpha[:, 32:] = 0
    black = np.dstack([visible, alpha])
    black[:, 32:, :3] = 0
    red = black.copy()
    red[:, 32:, :3] = (0, 0, 255)
    paths = []
    for name, image in (("hidden_black.png", black), ("hidden_red.png", red)):
        path = directory / name
        cv2.imencode(".png", image)[1].tofile(str(path))
        paths.append(str(path))
    return paths
