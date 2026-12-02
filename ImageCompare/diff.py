"""Difference analysis helpers for the log: changed regions, highlighting and side-by-side images."""

import cv2
import numpy as np

# Regions smaller than this (in pixels) are left out when larger ones exist.
MIN_REGION_AREA = 100
# Dilate/erode iterations that merge nearby fragments (e.g. glyphs of one word) into one region.
MERGE_ITERATIONS = 5
PAD_COLOR = (240, 240, 240)
# Colour-only change detection: chroma difference above COLOR_DELTA_C while the brightness difference stays at
# or below COLOR_GRAY_TOLERANCE, both averaged over COLOR_KERNEL x COLOR_KERNEL pixels.
COLOR_DELTA_C = 20.0
COLOR_GRAY_TOLERANCE = 20.0
COLOR_KERNEL = 7
# A differing pixel counts as anti-aliasing when the 3x3 local brightness range exceeds this in both images.
EDGE_RANGE = 60
# Movement: a template match counts when its normalised squared difference is at most MOVE_MATCH_LIMIT, and at
# the found offset at most MOVE_RESIDUAL_SHARE of the pixels may differ by more than MOVE_RESIDUAL_INTENSITY.
MOVE_MATCH_LIMIT = 0.05
MOVE_RESIDUAL_INTENSITY = 20
MOVE_RESIDUAL_SHARE = 0.01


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


def color_only_pixels(
    reference, candidate, delta_c=COLOR_DELTA_C, gray_tolerance=COLOR_GRAY_TOLERANCE, kernel=COLOR_KERNEL
):
    """Return the number of pixels whose colour changed while their brightness did not.

    The signed Lab a*/b* difference is box-blurred before its norm is taken, so the alternating chroma errors of
    JPEG chroma subsampling and anti-aliasing fringes cancel out while a solid colour change stays.
    """
    lab_reference = cv2.cvtColor(reference, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab_candidate = cv2.cvtColor(candidate, cv2.COLOR_BGR2LAB).astype(np.float32)
    chroma = cv2.blur(lab_reference[..., 1:] - lab_candidate[..., 1:], (kernel, kernel))
    delta = np.sqrt((chroma**2).sum(axis=-1))
    gray = cv2.absdiff(cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY), cv2.cvtColor(candidate, cv2.COLOR_BGR2GRAY))
    gray = cv2.blur(gray.astype(np.float32), (kernel, kernel))
    return int(np.count_nonzero((delta > delta_c) & (gray <= gray_tolerance)))


def count_difference_pixels(reference, candidate, intensity_threshold, ignore_antialiasing=False):
    """Return ``(differing, antialiased, real)`` pixel counts for the pixel budgets.

    Without ``ignore_antialiasing`` a pixel differs when any colour channel changes by more than
    ``intensity_threshold``, and nothing counts as anti-aliasing. With it, brightness is compared, and a differing
    pixel on a high-contrast edge in both images counts as anti-aliasing (DocTest's heuristic).
    """
    if not ignore_antialiasing:
        differing = int(np.count_nonzero(color_difference(reference, candidate) > intensity_threshold))
        return differing, 0, differing
    gray_reference = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
    gray_candidate = cv2.cvtColor(candidate, cv2.COLOR_BGR2GRAY)
    differing = cv2.absdiff(gray_reference, gray_candidate) > intensity_threshold
    kernel = np.ones((3, 3), np.uint8)

    def local_range(gray):
        return cv2.subtract(cv2.dilate(gray, kernel), cv2.erode(gray, kernel))

    on_edge = (local_range(gray_reference) > EDGE_RANGE) & (local_range(gray_candidate) > EDGE_RANGE)
    antialiased = int(np.count_nonzero(differing & on_edge))
    total = int(np.count_nonzero(differing))
    return total, antialiased, total - antialiased


def worst_block_score(ssim_map, block_size):
    """Return the largest ``1 - mean`` over ``block_size`` blocks of an SSIM map (edge blocks may be smaller).

    The sign is kept: a block with inverted structure has a negative mean and scores above 1.
    """
    height, width = ssim_map.shape[:2]
    worst = 0.0
    for y in range(0, height, block_size):
        for x in range(0, width, block_size):
            worst = max(worst, 1.0 - float(ssim_map[y : y + block_size, x : x + block_size].mean()))
    return worst


def find_moved_offset(reference_area, candidate_area, max_shift):
    """Return the ``(dx, dy)`` by which the content of ``reference_area`` moved inside ``candidate_area``, or None.

    The template is ``reference_area`` without ``max_shift`` pixels on each side, so every offset is limited to
    ``max_shift`` per axis. Flat or tiny templates, poor matches, and matches whose content differs at the found
    offset (more than MOVE_RESIDUAL_SHARE of the pixels by more than MOVE_RESIDUAL_INTENSITY in a colour channel)
    give None: changed content is never reported as moved.
    """
    m = max_shift
    template = reference_area[m : reference_area.shape[0] - m, m : reference_area.shape[1] - m]
    if template.shape[0] < 3 or template.shape[1] < 3:
        return None
    gray_template = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    if np.ptp(gray_template) == 0:
        return None
    gray_candidate = cv2.cvtColor(candidate_area, cv2.COLOR_BGR2GRAY)
    result = cv2.matchTemplate(gray_candidate, gray_template, cv2.TM_SQDIFF_NORMED)
    min_val, _, (x, y), _ = cv2.minMaxLoc(result)
    # minMaxLoc breaks ties toward the top-left. Content that matches as well at its original position (e.g. a
    # full-width band recoloured by a few levels) has not moved, so the original position wins a tie.
    if result[m, m] <= min_val + 1e-6:
        x, y = m, m
        min_val = float(result[m, m])
    if min_val > MOVE_MATCH_LIMIT:
        return None
    patch = candidate_area[y : y + template.shape[0], x : x + template.shape[1]]
    residual = np.count_nonzero(color_difference(template, patch) > MOVE_RESIDUAL_INTENSITY)
    if residual > MOVE_RESIDUAL_SHARE * template.shape[0] * template.shape[1]:
        return None
    return x - m, y - m


def find_moved_distance(reference_area, candidate_area, max_shift):
    """Return the Euclidean distance of :func:`find_moved_offset`, or None."""
    offset = find_moved_offset(reference_area, candidate_area, max_shift)
    return None if offset is None else float(np.hypot(*offset))
