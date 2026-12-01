"""Difference analysis helpers (pure OpenCV/NumPy)."""

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

Rect = Dict[str, int]


def grab_contours(cnts):
    """cv2.findContours return shape across OpenCV versions (replaces imutils)."""
    if len(cnts) == 2:
        return cnts[0]
    if len(cnts) == 3:
        return cnts[1]
    raise ValueError("Unexpected cv2.findContours return value")


def color_difference(reference: np.ndarray, candidate: np.ndarray) -> np.ndarray:
    """Per-pixel maximum absolute difference over all colour channels (uint8).

    Unlike a grayscale difference this also sees hue-only changes
    (e.g. red -> green of equal luminance), which grayscale SSIM cannot.
    """
    if reference.ndim == 2:
        return cv2.absdiff(reference, candidate)
    return cv2.absdiff(reference, candidate).max(axis=2)


def count_real_difference_pixels(
    gray_reference: np.ndarray, gray_candidate: np.ndarray, intensity_threshold: int, edge_range: int = 60
) -> Tuple[int, int, int]:
    """(differing, antialiased, real) — same heuristic as DocTest.VisualTest."""
    differing = cv2.absdiff(gray_reference, gray_candidate) > intensity_threshold
    kernel = np.ones((3, 3), np.uint8)

    def local_range(gray):
        return cv2.subtract(cv2.dilate(gray, kernel), cv2.erode(gray, kernel))

    on_edge = (local_range(gray_reference) > edge_range) & (local_range(gray_candidate) > edge_range)
    antialiased = differing & on_edge
    return int(differing.sum()), int(antialiased.sum()), int((differing & ~on_edge).sum())


def diff_rectangles(diff: np.ndarray, intensity_threshold: int = 0, min_area: int = 100) -> List[Rect]:
    """Rectangles around connected difference regions (DocTest.get_diff_rectangles)."""
    binary = (diff > intensity_threshold).astype(np.uint8) * 255
    binary = cv2.dilate(binary, None, iterations=5)
    binary = cv2.erode(binary, None, iterations=5)
    contours = grab_contours(cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE))
    rects = [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) >= min_area]
    if not rects and cv2.countNonZero(binary):
        # every change is tiny: still give the reviewer somewhere to look
        rects = [cv2.boundingRect(c) for c in contours]
    return [{"x": x, "y": y, "width": w, "height": h} for x, y, w, h in rects]


def highlight(image: np.ndarray, rects: List[Rect], color=(0, 0, 255), thickness: int = 4) -> np.ndarray:
    out = image.copy()
    for r in rects:
        cv2.rectangle(out, (r["x"], r["y"]), (r["x"] + r["width"], r["y"] + r["height"]), color, thickness)
    return out


def blend(image: np.ndarray, overlay: np.ndarray, ignore_color=(255, 255, 255)) -> np.ndarray:
    mask = ~(overlay == np.asarray(ignore_color)).all(-1)
    out = image.copy()
    out[mask] = image[mask] * 0.5 + overlay[mask] * 0.5
    return out


def concatenate_safely(img1: np.ndarray, img2: np.ndarray, fill=(240, 240, 240)) -> np.ndarray:
    """Side-by-side image even when heights differ (DocTest.concatenate_images_safely)."""
    def to_bgr(img):
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if img.ndim == 2 else img

    img1, img2 = to_bgr(img1), to_bgr(img2)
    height = max(img1.shape[0], img2.shape[0])

    def pad(img):
        if img.shape[0] == height:
            return img
        filler = np.full((height - img.shape[0], img.shape[1], 3), fill, dtype=img.dtype)
        return np.vstack([img, filler])

    return np.hstack([pad(img1), pad(img2)])


def block_ssim_min(ssim_map: np.ndarray, block_size: int) -> float:
    """Lowest mean SSIM over ``block_size`` blocks of an existing SSIM map.

    Reuses the full-image map instead of recomputing SSIM per block as
    DocTest does, so it is practically free.
    """
    h, w = ssim_map.shape
    lowest = 1.0
    for y in range(0, h, block_size):
        for x in range(0, w, block_size):
            lowest = min(lowest, float(ssim_map[y:y + block_size, x:x + block_size].mean()))
    return lowest


def find_moved_distance(reference_area: np.ndarray, candidate_area: np.ndarray, max_shift: int) -> Optional[float]:
    """Distance a reference patch moved inside the candidate area (template matching).

    Crops the reference area by ``max_shift`` on each side (the movable
    content) and searches it in the candidate area. Returns None when no
    convincing match (normalized squared difference > 0.05) is found.
    """
    ref = cv2.cvtColor(reference_area, cv2.COLOR_BGR2GRAY) if reference_area.ndim == 3 else reference_area
    cand = cv2.cvtColor(candidate_area, cv2.COLOR_BGR2GRAY) if candidate_area.ndim == 3 else candidate_area
    m = max_shift
    template = ref[m:ref.shape[0] - m, m:ref.shape[1] - m]
    if template.shape[0] < 3 or template.shape[1] < 3 or np.ptp(template) == 0:
        return None
    result = cv2.matchTemplate(cand, template, cv2.TM_SQDIFF_NORMED)
    min_val, _, min_loc, _ = cv2.minMaxLoc(result)
    if min_val > 0.05:
        return None
    # Residual check: a region counts as "moved" only if the content at the
    # found offset really matches. Otherwise an element that changed in place
    # (fill/border colour) matches at offset 0 and passes as "moved 0 px".
    x, y = min_loc
    ref_patch = reference_area[m:reference_area.shape[0] - m, m:reference_area.shape[1] - m]
    cand_patch = candidate_area[y:y + ref_patch.shape[0], x:x + ref_patch.shape[1]]
    # Measured: a true 2 px page shift leaves 0.2% residual pixels (content
    # entering the crop border); fill/border changes leave 13-87%.
    residual = color_difference(ref_patch, cand_patch) > 20
    if np.count_nonzero(residual) > 0.01 * residual.size:
        return None
    return float(np.hypot(x - m, y - m))


def color_only_pixels(reference: np.ndarray, candidate: np.ndarray, delta_c: float = 20.0,
                      gray_tolerance: float = 20.0, kernel: int = 7) -> int:
    """Pixels whose chroma changed while brightness did not.

    Grayscale SSIM is blind to such changes (red -> green of equal
    luminance). Lab a*/b* differences are box-blurred first so JPEG chroma
    subsampling and anti-aliasing fringes do not count (verified: 0 pixels
    for JPEG q70 re-encodes and sub-pixel shifted web screenshots).
    """
    lab_ref = cv2.cvtColor(reference, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab_cand = cv2.cvtColor(candidate, cv2.COLOR_BGR2LAB).astype(np.float32)
    chroma = cv2.blur(lab_ref[..., 1:] - lab_cand[..., 1:], (kernel, kernel))
    delta = np.sqrt((chroma ** 2).sum(axis=-1))
    gray = cv2.absdiff(cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY), cv2.cvtColor(candidate, cv2.COLOR_BGR2GRAY))
    gray = cv2.blur(gray.astype(np.float32), (kernel, kernel))
    return int(np.count_nonzero((delta > delta_c) & (gray <= gray_tolerance)))
