"""Generates image fixtures for atest/Masks.robot."""

from pathlib import Path

import cv2
import numpy as np


def create_margin_fixtures(directory):
    """Write a reference and two candidates that differ inside ``${MARGIN MASK}`` and 6 px outside its margin.

    Returns the paths of the reference, the candidate with the difference inside the mask, and the
    candidate with the difference outside it.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    reference = np.random.default_rng(0).integers(0, 256, (200, 200, 3), dtype=np.uint8)
    inside = reference.copy()
    inside[60:70, 60:70] = 0
    outside = reference.copy()
    outside[60:63, 96:99] = 0  # mask + margin ends at x = 95
    paths = []
    for name, image in (
        ("margin_reference.png", reference),
        ("margin_inside.png", inside),
        ("margin_outside.png", outside),
    ):
        path = directory / name
        cv2.imencode(".png", image)[1].tofile(str(path))
        paths.append(str(path))
    return paths
