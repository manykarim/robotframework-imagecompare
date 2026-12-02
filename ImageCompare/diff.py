"""Difference analysis helpers for the log: changed regions, highlighting and side-by-side images."""

import cv2
import numpy as np

# Regions smaller than this (in pixels) are left out when larger ones exist.
MIN_REGION_AREA = 100
# Dilate/erode iterations that merge nearby fragments (e.g. glyphs of one word) into one region.
MERGE_ITERATIONS = 5
PAD_COLOR = (240, 240, 240)


def grab_contours(contours):
    """Return the contour list of a ``cv2.findContours`` result (2 values on OpenCV 4/5, 3 on OpenCV 3)."""
    if len(contours) == 2:
        return contours[0]
    if len(contours) == 3:
        return contours[1]
    raise ValueError(f"Unexpected cv2.findContours result with {len(contours)} values")


def color_difference(reference, candidate):
    """Return the per-pixel maximum absolute difference over the colour channels (uint8)."""
    difference = cv2.absdiff(reference, candidate)
    return difference if difference.ndim == 2 else difference.max(axis=2)


def diff_rectangles(difference, intensity_threshold=0, min_area=MIN_REGION_AREA):
    """Return rectangles (``x``, ``y``, ``width``, ``height``) around the connected regions of changed pixels.

    Regions smaller than ``min_area`` are left out, unless every region is that small: then all are kept,
    so a tiny change is still highlighted.
    """
    binary = (difference > intensity_threshold).astype(np.uint8) * 255
    binary = cv2.dilate(binary, None, iterations=MERGE_ITERATIONS)
    binary = cv2.erode(binary, None, iterations=MERGE_ITERATIONS)
    contours = grab_contours(cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE))
    rects = [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) >= min_area]
    if not rects:
        rects = [cv2.boundingRect(c) for c in contours]
    return [{"x": x, "y": y, "width": w, "height": h} for x, y, w, h in rects]


def highlight(image, rects, color=(0, 0, 255), thickness=4):
    """Return a copy of ``image`` with each rectangle outlined."""
    out = image.copy()
    for rect in rects:
        start = (rect["x"], rect["y"])
        end = (rect["x"] + rect["width"], rect["y"] + rect["height"])
        cv2.rectangle(out, start, end, color, thickness)
    return out


def blend(image, overlay, ignore_color=(255, 255, 255)):
    """Return ``image`` with ``overlay`` mixed in at 50%, except where ``overlay`` is ``ignore_color``."""
    mask = ~(overlay == np.asarray(ignore_color)).all(-1)
    out = image.copy()
    out[mask] = image[mask] * 0.5 + overlay[mask] * 0.5
    return out


def concatenate_safely(left, right, fill=PAD_COLOR):
    """Return ``left`` and ``right`` side by side; the shorter one is padded at the bottom with ``fill``."""
    left, right = _to_bgr(left), _to_bgr(right)
    height = max(left.shape[0], right.shape[0])
    return np.hstack([_pad(left, height, fill), _pad(right, height, fill)])


def _to_bgr(image):
    return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image


def _pad(image, height, fill):
    if image.shape[0] == height:
        return image
    filler = np.full((height - image.shape[0], image.shape[1], 3), fill, dtype=image.dtype)
    return np.vstack([image, filler])
