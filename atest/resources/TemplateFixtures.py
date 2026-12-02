"""Generates template fixtures for atest/Template.robot."""

from pathlib import Path

import cv2
import numpy as np


def create_template_fixtures(image, directory):
    """Write templates cut from ``image`` and from elsewhere; return a dict name -> path.

    ``exact`` is the 100x50 region at (200, 120), ``bordered`` the same region with a 10 px
    yellow border, and ``foreign`` a region of another picture.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    source = cv2.imdecode(np.fromfile(str(image), np.uint8), cv2.IMREAD_COLOR)
    exact = source[120:170, 200:300]
    bordered = np.full((70, 120, 3), (0, 255, 255), np.uint8)
    bordered[10:60, 10:110] = exact
    foreign = np.random.default_rng(0).integers(0, 256, (50, 100, 3), dtype=np.uint8)
    paths = {}
    for name, picture in (("exact", exact), ("bordered", bordered), ("foreign", foreign)):
        path = directory / f"{name}.png"
        cv2.imencode(".png", picture)[1].tofile(str(path))
        paths[name] = str(path)
    return paths
