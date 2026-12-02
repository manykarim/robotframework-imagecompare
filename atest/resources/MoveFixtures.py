"""Generates the moved and restyled UI fixtures for atest/Move.robot."""

from pathlib import Path

import cv2
import numpy as np


def _page(text_offset=(0, 0), button_fill=(239, 239, 239), border=(180, 180, 180), border_width=1):
    page = np.full((240, 480, 3), 255, np.uint8)
    dx, dy = text_offset
    for line, text in enumerate(("Order 4711", "Total 19.99 EUR", "Status: shipped")):
        cv2.putText(
            page, text, (30 + dx, 50 + 35 * line + dy), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (30, 30, 30), 2, cv2.LINE_AA
        )
    cv2.rectangle(page, (300, 170), (440, 215), button_fill, -1)
    cv2.rectangle(page, (300, 170), (440, 215), border, border_width)
    cv2.putText(page, "Pay", (345, 202), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
    return page


def create_move_fixtures(directory):
    """Write the reference and the variants; return a dict name -> path.

    ``moved``: text moved 2 px right. ``fill`` / ``border``: the button restyled in place.
    ``recolour``: button background 239 -> 238 gray (a subtle in-place change).
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    pages = {
        "reference": _page(),
        "moved": _page((2, 0)),
        "fill": _page(button_fill=(230, 150, 60)),
        "border": _page(border=(60, 60, 60), border_width=2),
        "recolour": _page(button_fill=(238, 238, 238)),
    }
    paths = {}
    for name, page in pages.items():
        path = directory / f"{name}.png"
        cv2.imencode(".png", page)[1].tofile(str(path))
        paths[name] = str(path)
    return paths
