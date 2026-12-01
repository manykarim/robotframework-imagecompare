"""
# ImageCompare Library for Robot Framework®  (prototype 0.3 — see solution proposal)

Screenshot and image comparison with masks/placeholders. Depends only on
OpenCV (headless), NumPy and Robot Framework.
"""

import base64
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import cv2
import numpy as np
from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn, RobotNotRunningError
from robot.utils import is_truthy

from . import diff as D
from . import masks as M
from .ssim import structural_similarity

MaskArg = Union[str, dict, list, None]


def _robot_variable(name: str, default: Any = None) -> Any:
    try:
        return BuiltIn().get_variable_value(name, default)
    except RobotNotRunningError:
        return default


def load_image(path: Union[str, Path]) -> np.ndarray:
    """Read an image as 8-bit BGR.

    * works with non-ASCII paths on Windows (``cv2.imread`` does not)
    * composites transparent images onto white instead of exposing the
      (undefined) colour of fully transparent pixels
    * converts 16-bit and grayscale images to 8-bit BGR
    """
    path = str(path)
    if not os.path.isfile(path):
        raise AssertionError(f"The file does not exist: {path}")
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
    if image is None:
        raise AssertionError(f"No image could be read from {path}. Is the file corrupt or not an image?")
    if image.dtype != np.uint8:
        image = cv2.convertScaleAbs(image, alpha=255.0 / max(1, np.iinfo(image.dtype).max))
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if image.shape[2] == 4:
        alpha = image[:, :, 3:4].astype(np.float32) / 255.0
        rgb = image[:, :, :3].astype(np.float32)
        return (rgb * alpha + 255.0 * (1.0 - alpha) + 0.5).astype(np.uint8)
    return image


@library(auto_keywords=False)  # TEST scope, as ImageCompare <= 0.2 and DocTest
class ImageCompare:
    """Compare images/screenshots, ignoring masked areas.

    See the solution proposal for the full keyword documentation.
    """

    MASK_MARGIN = 5  # px added around every mask, as in ImageCompare <= 0.2
    MASK_COLOR = (255, 0, 0)
    FONT = cv2.FONT_HERSHEY_SIMPLEX
    REFERENCE_LABEL = "Expected Result (Reference)"
    CANDIDATE_LABEL = "Actual Result (Candidate)"
    DIFFERENT = "The compared images are different."

    def __init__(
        self,
        threshold: float = 0.0,
        take_screenshots: bool = False,
        show_diff: bool = False,
        screenshot_format: str = "jpg",
        embed_screenshots: bool = False,
        screenshot_dir: str = "screenshots",
        reference_run: Optional[bool] = None,
        DPI: Optional[int] = None,
        **kwargs,
    ):
        self.threshold = self._threshold(threshold)
        self.take_screenshots = take_screenshots
        self.show_diff = show_diff
        self.screenshot_format = self._format(screenshot_format)
        self.embed_screenshots = embed_screenshots
        self.screenshot_dir = Path(screenshot_dir)
        self.reference_run = reference_run  # None: follow ${REFERENCE_RUN}
        self.dpi = int(DPI) if DPI else 72  # images carry no DPI; 72 as before
        for name in kwargs:
            logger.warn(f"ImageCompare: unknown import argument '{name}' is ignored.")

    # ------------------------------------------------------------------ keywords
    @keyword
    def compare_images(
        self,
        reference_image: str,
        test_image: str,
        placeholder_file: MaskArg = None,
        mask: MaskArg = None,
        threshold: Optional[float] = None,
        resize_candidate: bool = False,
        blur: bool = False,
        block_based_ssim: bool = False,
        block_size: int = 32,
        check_color: bool = True,
        max_diff_pixels: Optional[int] = None,
        max_diff_ratio: Optional[float] = None,
        pixel_intensity_threshold: int = 20,
        ignore_antialiasing: bool = False,
        move_tolerance: Optional[int] = None,
        DPI: Optional[int] = None,
        **kwargs,
    ):
        """Compares ``reference_image`` with ``test_image``; fails with
        ``The compared images are different.`` on visual differences."""
        for name in kwargs:
            logger.warn(f"Compare Images: unknown argument '{name}' is ignored.")
        tic = time.perf_counter()
        threshold = self.threshold if threshold is None else self._threshold(threshold)
        dpi = int(DPI) if DPI else self.dpi

        if not os.path.isfile(test_image):
            raise AssertionError(f"The candidate file does not exist: {test_image}")
        if not os.path.isfile(reference_image):
            if self._is_reference_run():
                self._promote(test_image, reference_image, "did not exist")
                return
            raise AssertionError(
                f"The reference file does not exist: {reference_image}. "
                "Run with --variable REFERENCE_RUN:True to create it from the candidate."
            )

        reference = load_image(reference_image)
        candidate = load_image(test_image)
        if resize_candidate and reference.shape != candidate.shape:
            candidate = cv2.resize(candidate, (reference.shape[1], reference.shape[0]), interpolation=cv2.INTER_AREA)

        rects = M.resolve(M.load_masks(placeholder_file, mask), reference.shape[1], reference.shape[0], dpi)
        if rects:
            logger.info(f"Masked areas (px): {rects}")
            reference = self._apply_masks(reference, rects)
            candidate = self._apply_masks(candidate, rects)

        result = self._compare(
            reference, candidate, threshold, blur, block_based_ssim, int(block_size), check_color,
            max_diff_pixels, max_diff_ratio, int(pixel_intensity_threshold), ignore_antialiasing, move_tolerance,
        )
        logger.info(f"Comparison took {time.perf_counter() - tic:.3f}s: {result['summary']}")
        if self.take_screenshots or not result["similar"]:
            self._log_comparison(reference, candidate, result)
        if result["similar"]:
            return
        if self._is_reference_run():
            self._promote(test_image, reference_image, "differed")
            return
        if reference.shape != candidate.shape:  # message kept from ImageCompare <= 0.2
            raise AssertionError(f"The compared images have different dimensions:\nreference:{reference.shape}"
                                 f"\ncandidate:{candidate.shape}")
        raise AssertionError(self.DIFFERENT)

    @keyword
    def image_should_contain_template(self, image: str, template: str, threshold: float = 0.0, take_screenshots: bool = False):
        """Verifies that ``image`` contains ``template``; returns ``{pt1, pt2, confidence}``."""
        img, tpl = load_image(image), load_image(template)
        if tpl.shape[0] > img.shape[0] or tpl.shape[1] > img.shape[1]:
            raise ValueError(f"Template {tpl.shape[1]}x{tpl.shape[0]} is larger than image {img.shape[1]}x{img.shape[0]}")
        res = cv2.matchTemplate(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY), cv2.TM_SQDIFF_NORMED)
        min_val, _, top_left, _ = cv2.minMaxLoc(res)
        bottom_right = (top_left[0] + tpl.shape[1], top_left[1] + tpl.shape[0])
        # OpenCV 5 reports ~1e-7 instead of 0.0 for an exact match: allow float noise
        found = min_val <= float(threshold) + 1e-6
        if take_screenshots:
            marked = img.copy()
            cv2.rectangle(marked, top_left, bottom_right, (0, 255, 0) if found else (0, 0, 255), 2)
            self._log_image(marked, "_template")
        if not found:
            raise AssertionError(f"The Template was not found in the Image. Best match confidence: {1 - min_val:.6f}")
        return {"pt1": top_left, "pt2": bottom_right, "confidence": 1 - min_val}

    @keyword
    def set_threshold(self, threshold: float):
        self.threshold = self._threshold(threshold)

    @keyword
    def set_take_screenshots(self, take_screenshots: bool):
        self.take_screenshots = take_screenshots

    @keyword
    def set_show_diff(self, show_diff: bool):
        self.show_diff = show_diff

    @keyword
    def set_screenshot_format(self, screenshot_format: str):
        self.screenshot_format = self._format(screenshot_format)

    @keyword
    def set_embed_screenshots(self, embed_screenshots: bool):
        self.embed_screenshots = embed_screenshots

    @keyword
    def set_screenshot_dir(self, screenshot_dir: str):
        self.screenshot_dir = Path(screenshot_dir)

    @keyword
    def set_reference_run(self, reference_run: bool):
        self.reference_run = reference_run

    # ----------------------------------------------------------------- internals
    def _compare(self, ref, cand, threshold, blur, block_based_ssim, block_size, check_color,
                 max_diff_pixels, max_diff_ratio, intensity, ignore_aa, move_tolerance) -> Dict[str, Any]:
        result: Dict[str, Any] = {"similar": True, "score": 0.0, "threshold": threshold, "rects": [], "diff": None}
        if ref.shape != cand.shape:
            result.update(similar=False, summary=f"different dimensions: reference {ref.shape[1]}x{ref.shape[0]}, "
                                                 f"candidate {cand.shape[1]}x{cand.shape[0]}")
            return result
        if np.array_equal(ref, cand):
            result["summary"] = "images are pixel-identical"
            return result

        gray_ref, gray_cand = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), cv2.cvtColor(cand, cv2.COLOR_BGR2GRAY)
        if blur:
            k = max(3, int(gray_ref.shape[1] / 30) | 1)
            gray_ref, gray_cand = (cv2.GaussianBlur(g, (k, k), 1.5) for g in (gray_ref, gray_cand))
        score, ssim_map = structural_similarity(gray_ref, gray_cand)
        score = 1.0 - score
        similar = score <= threshold
        notes = [f"difference score (1 - SSIM) {score:.6f}, threshold {threshold}"]
        if similar and block_based_ssim:
            block_score = 1.0 - D.block_ssim_min(ssim_map, block_size)
            notes.append(f"worst {block_size}px block score {block_score:.6f}")
            similar = block_score <= threshold
        color_diff = D.color_difference(ref, cand)
        if similar and check_color:
            # pixels whose colour changed while their grayscale value did not
            chroma = D.color_only_pixels(ref, cand)
            if chroma and chroma / color_diff.size > threshold:
                similar = False
                notes.append(f"{chroma} pixels changed colour without changing brightness")

        if not similar and (max_diff_pixels is not None or max_diff_ratio is not None or ignore_aa):
            total = color_diff.size
            aa = 0
            if ignore_aa:
                _, aa, changed = D.count_real_difference_pixels(gray_ref, gray_cand, intensity)
            else:
                changed = int(np.count_nonzero(color_diff > intensity))
            budget = int(max_diff_pixels) if max_diff_pixels is not None else (0 if max_diff_ratio is None else None)
            within = (budget is None or changed <= budget) and (
                max_diff_ratio is None or changed / total <= float(max_diff_ratio))
            notes.append(f"{changed} of {total} pixels differ by more than {intensity} (+{aa} anti-aliasing)")
            similar = within

        rects = D.diff_rectangles(color_diff, intensity) or D.diff_rectangles(color_diff, 0)
        if not similar and move_tolerance and int(move_tolerance) > 0:
            similar = self._only_moved(ref, cand, rects, int(move_tolerance), notes)

        result.update(similar=similar, score=score, rects=rects, diff=color_diff, summary="; ".join(notes))
        return result

    def _only_moved(self, ref, cand, rects, tolerance, notes) -> bool:
        if not rects:
            return False
        h, w = ref.shape[:2]
        for r in rects:
            pad = tolerance + 2
            x0, y0 = max(0, r["x"] - pad), max(0, r["y"] - pad)
            x1, y1 = min(w, r["x"] + r["width"] + pad), min(h, r["y"] + r["height"] + pad)
            distance = D.find_moved_distance(ref[y0:y1, x0:x1], cand[y0:y1, x0:x1], tolerance)
            if distance is None or distance > tolerance + 0.75:
                notes.append(f"area {r} moved {'beyond detection' if distance is None else f'{distance:.1f}px'} "
                             f"(tolerance {tolerance}px)")
                return False
            notes.append(f"area {r} moved {distance:.1f}px (within {tolerance}px)")
        return True

    def _apply_masks(self, image: np.ndarray, rects: List[Dict[str, int]]) -> np.ndarray:
        out = image.copy()
        m = self.MASK_MARGIN
        for r in rects:
            cv2.rectangle(out, (r["x"] - m, r["y"] - m), (r["x"] + r["width"] + m, r["y"] + r["height"] + m),
                          self.MASK_COLOR, -1)
        return out

    def _log_comparison(self, ref, cand, result):
        logger.info(f"{'Images are similar' if result['similar'] else 'Images differ'}: {result['summary']}")
        ref_l, cand_l = ref.copy(), cand.copy()
        if not result["similar"] and result["rects"]:
            ref_l, cand_l = D.highlight(ref_l, result["rects"]), D.highlight(cand_l, result["rects"])
        for img, label in ((ref_l, self.REFERENCE_LABEL), (cand_l, self.CANDIDATE_LABEL)):
            cv2.putText(img, label, (20, 60), self.FONT, 0.7, (255, 0, 0), 2)
        self._log_image(D.concatenate_safely(ref_l, cand_l), "_compare_concat")
        if not result["similar"] and ref.shape == cand.shape:
            self._log_image(D.blend(ref_l, cand_l), "_blended")
            if self.show_diff and result["diff"] is not None:
                self._log_image(result["diff"], "_diff")

    def _log_image(self, image: np.ndarray, suffix: str):
        fmt = self.screenshot_format
        params = [int(cv2.IMWRITE_JPEG_QUALITY), 70] if fmt == "jpg" else []
        style = "max-width:50%; height:auto;"  # never upscale small images (DocTest #140)
        if self.embed_screenshots:
            ok, encoded = cv2.imencode(f".{fmt}", image, params)
            mime = "jpeg" if fmt == "jpg" else "png"
            logger.info(f'<img alt="{suffix}" src="data:image/{mime};base64,{base64.b64encode(encoded).decode()}" '
                        f'style="{style}">', html=True)
            return
        index = _robot_variable("${PABOTQUEUEINDEX}")
        name = f"{index}-" if index is not None else ""
        name += f"{uuid.uuid4()}{suffix}.{fmt}"
        rel_path = self.screenshot_dir / name  # the same name on disk and in the link
        abs_path = Path(self._output_dir()) / rel_path
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        ok, encoded = cv2.imencode(f".{fmt}", image, params)
        encoded.tofile(str(abs_path))  # unicode-safe on Windows
        link = rel_path.as_posix()
        logger.info(f'<a href="{link}" target="_blank"><img src="{link}" style="{style}"></a>', html=True)

    def _output_dir(self) -> str:
        log_file = _robot_variable("${LOG FILE}")
        if log_file and log_file != "NONE":
            return os.path.dirname(log_file)
        return _robot_variable("${OUTPUT DIR}") or os.getcwd()

    def _is_reference_run(self) -> bool:
        if self.reference_run is not None:
            return is_truthy(self.reference_run)
        return is_truthy(_robot_variable("${REFERENCE_RUN}", False))

    @staticmethod
    def _promote(candidate: str, reference: str, why: str):
        if os.path.abspath(candidate) != os.path.abspath(reference):
            os.makedirs(os.path.dirname(os.path.abspath(reference)), exist_ok=True)
            shutil.copyfile(candidate, reference)
        logger.warn(f"Reference run: reference '{reference}' {why} and was replaced by the candidate.")

    @staticmethod
    def _threshold(value) -> float:
        value = float(value)
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"threshold must be between 0.0 and 1.0, got {value}")
        return value

    @staticmethod
    def _format(value: str) -> str:
        value = str(value).lower().lstrip(".")
        value = "jpg" if value == "jpeg" else value
        if value not in ("jpg", "png"):
            raise ValueError(f"screenshot_format must be 'jpg' or 'png', got '{value}'")
        return value
