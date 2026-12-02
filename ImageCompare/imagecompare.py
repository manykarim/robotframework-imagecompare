"""
# ImageCompare Library for Robot Framework®

A library for simple screenshot comparison.
Supports image files like .png and .jpg.

Image Parts can be ignored via simple coordinate masks or area masks.

See [Keyword Documentation](https://manykarim.github.io/robotframework-imagecompare/imagecompare.html) for more information.

## Install robotframework-imagecompare

Requires Python 3.11 or newer (every CPython version that has not reached end of life).
Python 3.8–3.10 users can install the 0.2.x releases.

### Installation via `pip`

* `pip install --upgrade robotframework-imagecompare`

### Installation via `uv`

* `uv add robotframework-imagecompare`

## Examples

Check the `/atest/Compare.robot` test suite for some examples.

### Testing with [Robot Framework](https://robotframework.org)
```RobotFramework
*** Settings ***
Library    ImageCompare

*** Test Cases ***
Compare two Images and highlight differences
    Compare Images    Reference.jpg    Candidate.jpg
```

### Use masks/placeholders to exclude parts from visual comparison

```RobotFramework
*** Settings ***
Library    ImageCompare

*** Test Cases ***
Compare two Images and ignore parts by using masks
    Compare Images    Reference.jpg    Candidate.jpg    placeholder_file=masks.json

Mask the top and bottom 10 percent
    Compare Images    Reference.jpg    Candidate.jpg    mask=top:10;bottom:10
```

Masks can be given in two arguments, and masks from both are applied:

* `placeholder_file`: the path of a UTF-8 JSON file with one mask or a list of masks (or the masks as a dictionary or list).
* `mask`: a JSON string, a dictionary, a list of dictionaries, or the shorthand `location:percent[;location:percent]`, e.g. `top:10;bottom:5`.

Each masked area is filled with the same colour in both images, extended by 5 px on every side, before the images are compared.
The format is the one used by [DocTest](https://github.com/manykarim/robotframework-doctestlibrary) (area and coordinates masks).

#### Mask types

```json
[
    {
    "page": "1",
    "name": "Top Border",
    "type": "area",
    "location": "top",
    "percent":  5
    },
    {
    "page": "1",
    "name": "Left Border",
    "type": "area",
    "location": "left",
    "percent":  5
    },
    {
    "page": 1,
    "name": "Top Rectangle",
    "type": "coordinates",
    "x": 0,
    "y": 0,
    "height": 10,
    "width": 210,
    "unit": "mm"
    }
]
```

* `area`: `percent` (0–100, default 10) of the image height (`location` `top` or `bottom`) or width (`left` or `right`).
* `coordinates`: a rectangle `x`, `y`, `width`, `height` in `unit` `px` (default), `mm`, `cm`, `pt` or `in`.
  Physical units are converted with the library or per-call `DPI` (default 72) and rounded to whole pixels.
* `page`: `all` (default), or a page number. Images have one page, so masks for other pages are skipped.
* `name`: optional, for your own reference.

An unknown `type`, `location` or `unit`, a `percent` outside 0–100, missing coordinates, an invalid `page`,
a missing or invalid placeholder file, or a mask string that is neither JSON nor shorthand fail the keyword
with an error naming the mask, before anything is compared.

## Reference runs

A reference run creates and updates reference images instead of failing:

```
robot --variable REFERENCE_RUN:True tests/
```

* A missing reference is created from the candidate, including missing directories, and the keyword passes.
* An existing reference is compared first. It is replaced by the candidate only if the comparison would fail;
  identical references are not rewritten.
* Each created or replaced reference is logged as a warning.

`REFERENCE_RUN:False` (or `no`, `off`, `0`) means a normal run. The `reference_run` import argument and the
`Set Reference Run` keyword override the variable; `Set Reference Run` lasts until the end of the current test
(the library has test scope). Without a reference run, a missing reference fails the keyword.

## More info will be added soon
"""

import os
import shutil
import time
import uuid
from pathlib import Path

import cv2
import numpy as np
from robot.api import logger
from robot.api.deco import keyword, library
from robot.libraries.BuiltIn import BuiltIn, RobotNotRunningError
from robot.utils import is_truthy

from . import masks, ssim
from .CompareImage import CompareImage
from .version import __version__


@library
class ImageCompare:
    ROBOT_LIBRARY_VERSION = __version__
    DEFAULT_DPI = 72
    MASK_MARGIN = 5
    MASK_COLOR = (255, 0, 0)
    FONT = cv2.FONT_HERSHEY_SIMPLEX
    BOTTOM_LEFT_CORNER_OF_TEXT = (20, 60)
    FONT_SCALE = 0.7
    FONT_COLOR = (255, 0, 0)
    LINE_TYPE = 2
    REFERENCE_LABEL = "Expected Result (Reference)"
    CANDIDATE_LABEL = "Actual Result (Candidate)"

    def __init__(
        self,
        threshold: float = 0.0,
        take_screenshots: bool = False,
        show_diff: bool = False,
        screenshot_format: str = "jpg",
        DPI: int | None = None,
        reference_run: bool | None = None,
        **kwargs,
    ):
        """Library settings, used by every `Compare Images` call unless the call overrides them.

        | = Argument = | = Description = |
        | ``threshold`` | Largest difference score (``1 - SSIM``) that still passes, between ``0.0`` and ``1.0``. Default ``0.0``: any difference fails. |
        | ``take_screenshots`` | Log a side-by-side screenshot of reference and candidate for every comparison, also passing ones. Default ``False``. |
        | ``show_diff`` | Also log the difference map of failing comparisons. Default ``False``. |
        | ``screenshot_format`` | ``jpg`` (default) or ``png``. |
        | ``DPI`` | Resolution used to convert mask units such as ``mm`` and ``cm`` to pixels. Default ``72``. |
        | ``reference_run`` | ``True`` or ``False`` switches reference runs on or off regardless of ``${REFERENCE_RUN}``. Default ``None`` (also given as ``none``): the variable decides. See `Compare Images`. |

        Boolean arguments follow Robot Framework's rules: ``False``, ``no``, ``off``, ``0`` and ``none`` are false.
        Unknown arguments are ignored with a warning in the log.

        Example:
        | Library | ImageCompare | threshold=0.05 | take_screenshots=True | DPI=200 |
        """
        _warn_unknown("ImageCompare import", kwargs)
        self.threshold = _threshold(threshold)
        self.SCREENSHOT_DIRECTORY = Path("screenshots/")
        self.dpi = _dpi(DPI) if DPI is not None else self.DEFAULT_DPI
        self.take_screenshots = take_screenshots
        self.show_diff = show_diff
        self.screenshot_format = screenshot_format
        self.reference_run = reference_run
        if not (self.screenshot_format == "jpg" or self.screenshot_format == "png"):
            self.screenshot_format == "jpg"

    @keyword
    def compare_images(
        self,
        reference_image: str,
        test_image: str,
        placeholder_file: str | dict | list | None = None,
        mask: str | dict | list | None = None,
        threshold: float | None = None,
        DPI: int | None = None,
        **kwargs,
    ):
        """Compares the images ``reference_image`` and ``test_image``.

        Result is passed if no visual differences are detected, i.e. if the difference score
        (``1 - SSIM``) is not greater than the threshold.

        | = Argument = | = Description = |
        | ``placeholder_file`` | Path of a JSON file with masks for areas to ignore, or the masks as a dictionary or list. |
        | ``mask`` | Masks as a JSON string, a dictionary, a list of dictionaries or the shorthand ``top:10;bottom:10``. Combined with ``placeholder_file``. |
        | ``threshold`` | Threshold for this call only, between ``0.0`` and ``1.0``. Default: the library ``threshold``. |
        | ``DPI`` | Resolution for mask units such as ``mm`` for this call only. Default: the library ``DPI`` (72). |

        Unknown arguments are ignored with a warning in the log.

        ``reference_image`` and ``test_image`` may be image files, e.g. png, jpg, or tiff.

        Before comparing, both images are converted to 8-bit colour:
        - Transparent pixels are composited onto white, so the colour stored under fully transparent pixels does not matter.
        - Grayscale and 16-bit images are converted to 8-bit colour, and the EXIF orientation of photos is applied.
        - Only the first page or frame of multi-page files (e.g. TIFF) is compared.

        *Reference runs* create and update reference images. A reference run is on when
        ``${REFERENCE_RUN}`` is true (e.g. ``--variable REFERENCE_RUN:True``); ``False``, ``no``, ``off``,
        ``0`` and ``none`` mean off. The ``reference_run`` import argument and `Set Reference Run` override the variable.
        In a reference run:
        - A missing reference is created from the candidate (with missing directories) and the keyword passes.
        - An existing reference is compared first, with masks and threshold. It is replaced by the candidate only if
          the comparison would fail; otherwise the file is not touched.
        - Every created or replaced reference is reported as a warning.

        Outside a reference run a missing reference fails the keyword. A missing candidate or an invalid mask fails
        in both modes, and no reference is written.


        Examples:
        | = Keyword =    |  = reference_image =  | = test_image =       |  = **kwargs = | = comment = |
        | Compare Images | reference.png | candidate.png |                              | #Performs a pixel comparison of both files |
        | Compare Images | reference.png (not existing)  | candidate.png |              | #Fails, unless in a reference run: then saves candidate.png as reference.png and passes |
        | Compare Images | reference.png (different)     | candidate.png |              | #Fails, unless in a reference run: then replaces reference.png with candidate.png and passes |
        | Compare Images | reference.png | candidate.png | placeholder_file=mask.json   | #Performs a pixel comparison of both files and excludes some areas defined in mask.json |
        | Compare Images | reference.png | candidate.png | threshold=0.05               | #Passes if the difference score is at most 0.05 |

        """
        _warn_unknown("Compare Images", kwargs)
        threshold = self.threshold if threshold is None else _threshold(threshold)
        dpi = self.dpi if DPI is None else _dpi(DPI)
        # Validate masks before anything is compared or saved as a new reference.
        mask_list = masks.load_masks(placeholder_file, mask)

        if not os.path.isfile(test_image):
            raise AssertionError(f"The candidate file does not exist: {test_image}")

        if not os.path.isfile(reference_image):
            if self._is_reference_run():
                # Only a readable image may become a reference.
                CompareImage(test_image, role="candidate")
                self._promote(test_image, reference_image, "did not exist")
                return
            raise AssertionError(
                f"The reference file does not exist: {reference_image}. "
                "Run with --variable REFERENCE_RUN:True to create it from the candidate."
            )

        reference = CompareImage(reference_image, role="reference").opencv_images[0]
        candidate = CompareImage(test_image, role="candidate").opencv_images[0]

        tic = time.perf_counter()
        if mask_list:
            # Rectangles come from the reference size and are applied to both images.
            height, width = reference.shape[:2]
            rects = masks.resolve(mask_list, width, height, dpi)
            logger.info(f"Masked areas (px): {rects}")
            reference = self._apply_masks(reference, rects)
            candidate = self._apply_masks(candidate, rects)

        try:
            score = self.check_for_differences(reference, candidate, threshold)
        except ComparisonFailed:
            # Different dimensions or too small to analyse: in a reference run the candidate is the new baseline.
            if self._is_reference_run():
                self._promote(test_image, reference_image, "differed")
                return
            raise
        if score > threshold:
            if self._is_reference_run():
                self._promote(test_image, reference_image, "differed")
                return
            logger.info("The compared images are different")
            raise AssertionError("The compared images are different.")

        logger.info("The compared images are equal")

        toc = time.perf_counter()
        logger.info(f"Visual Image comparison performed in {toc - tic:0.4f} seconds")

    @keyword
    def set_reference_run(self, reference_run: bool):
        """Switches reference runs on or off for the following comparisons, regardless of ``${REFERENCE_RUN}``.

        The setting lasts until the end of the current test (the library has test scope).
        Use ``--variable REFERENCE_RUN:True`` or the ``reference_run`` import argument for a whole run.
        See `Compare Images` for what a reference run does.

        Example:
        | Set Reference Run | True |
        """
        self.reference_run = reference_run

    def _is_reference_run(self):
        if self.reference_run is not None:
            return is_truthy(self.reference_run)
        try:
            return is_truthy(BuiltIn().get_variable_value("${REFERENCE_RUN}", False))
        except RobotNotRunningError:
            return False

    def _promote(self, candidate, reference, why):
        """Copy ``candidate`` to ``reference`` (creating directories) and log a warning saying ``why``."""
        os.makedirs(os.path.dirname(os.path.abspath(reference)), exist_ok=True)
        if not (os.path.exists(reference) and os.path.samefile(candidate, reference)):
            shutil.copyfile(candidate, reference)
        logger.warn(f"Reference run: reference '{reference}' {why} and was replaced by the candidate.")

    def _apply_masks(self, image, rects):
        """Return a copy of ``image`` with each rectangle filled, extended by ``MASK_MARGIN`` on every side."""
        masked = image.copy()
        margin = self.MASK_MARGIN
        for rect in rects:
            start = (rect["x"] - margin, rect["y"] - margin)
            end = (rect["x"] + rect["width"] + margin, rect["y"] + rect["height"] + margin)
            cv2.rectangle(masked, start, end, self.MASK_COLOR, -1)
        return masked

    def get_images_with_highlighted_differences(self, thresh, reference, candidate, extension=10):
        thresh = cv2.dilate(thresh, None, iterations=extension)
        thresh = cv2.erode(thresh, None, iterations=extension)
        cnts = grab_contours(cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE))

        # loop over the contours
        for c in cnts:
            # compute the bounding box of the contour and then draw the
            # bounding box on both input images to represent where the two
            # images differ
            (x, y, w, h) = cv2.boundingRect(c)
            cv2.rectangle(reference, (x, y), (x + w, y + h), (0, 0, 255), 4)
            cv2.rectangle(candidate, (x, y), (x + w, y + h), (0, 0, 255), 4)
        return reference, candidate, cnts

    def get_diff_rectangle(self, thresh):
        points = cv2.findNonZero(thresh)
        (x, y, w, h) = cv2.boundingRect(points)
        return x, y, w, h

    def add_screenshot_to_log(self, image, suffix):
        screenshot_name = str(str(uuid.uuid1()) + suffix + f".{self.screenshot_format}")
        PABOTQUEUEINDEX = BuiltIn().get_variable_value("${PABOTQUEUEINDEX}", None)
        if PABOTQUEUEINDEX is not None:
            rel_screenshot_path = str(self.SCREENSHOT_DIRECTORY / f"{PABOTQUEUEINDEX}-{screenshot_name}")
        else:
            rel_screenshot_path = str(self.SCREENSHOT_DIRECTORY / screenshot_name)
        abs_screenshot_path = str(self.log_dir / self.SCREENSHOT_DIRECTORY / screenshot_name)
        self._create_directory(abs_screenshot_path)
        if self.screenshot_format == "jpg":
            cv2.imwrite(abs_screenshot_path, image, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
        else:
            cv2.imwrite(abs_screenshot_path, image)
        logger.info(
            "<a href='"
            + rel_screenshot_path
            + "' target='_blank'><img src='"
            + rel_screenshot_path
            + "' style='width:50%; height: auto;'/></a>",
            html=True,
        )

    def _create_directory(self, path):
        target_dir = os.path.dirname(path)
        if not os.path.exists(target_dir):
            os.makedirs(target_dir)

    @property
    def log_dir(self):
        try:
            logfile = BuiltIn().get_variable_value("${LOG FILE}")
            if logfile == "NONE":
                return BuiltIn().get_variable_value("${OUTPUTDIR}")
            return os.path.dirname(logfile)
        except RobotNotRunningError:
            return os.getcwd()

    def overlay_two_images(self, image, overlay, ignore_color=[255, 255, 255]):
        ignore_color = np.asarray(ignore_color)
        mask = ~(overlay == ignore_color).all(-1)
        # Or mask = (overlay!=ignore_color).any(-1)
        out = image.copy()
        out[mask] = image[mask] * 0.5 + overlay[mask] * 0.5
        return out

    def check_for_differences(self, reference, candidate, threshold):
        """Return the difference score ``1 - SSIM``; log the highlighted differences if it exceeds ``threshold``."""
        if reference.shape[0] != candidate.shape[0] or reference.shape[1] != candidate.shape[1]:
            self.add_screenshot_to_log(reference, "_reference_page_1")
            self.add_screenshot_to_log(candidate, "_candidate_page_1")
            raise ComparisonFailed(
                f"The compared images have different dimensions:\nreference:{reference.shape}\ncandidate:{candidate.shape}"
            )

        if self.take_screenshots:
            # Not necessary to take screenshots for every successful comparison
            self.add_screenshot_to_log(np.concatenate((reference, candidate), axis=1), "_page_1_compare_concat")

        # Pixel-identical images (after masking) need no similarity analysis.
        if np.array_equal(reference, candidate):
            return 0.0

        if min(reference.shape[:2]) < ssim.WIN_SIZE:
            raise ComparisonFailed(
                f"Images must be at least {ssim.WIN_SIZE}x{ssim.WIN_SIZE} pixels for the similarity analysis, "
                f"got {reference.shape[1]}x{reference.shape[0]}."
            )

        grayA = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
        grayB = cv2.cvtColor(candidate, cv2.COLOR_BGR2GRAY)
        # compute the Structural Similarity Index (SSIM) between the two
        # images, ensuring that the difference image is returned
        mean, diff = ssim.structural_similarity(grayA, grayB)
        score = 1 - mean

        if score > threshold:
            diff = (diff * 255).astype("uint8")

            thresh = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]

            reference_with_rect, candidate_with_rect, cnts = self.get_images_with_highlighted_differences(
                thresh, reference.copy(), candidate.copy(), extension=int(os.getenv("EXTENSION", 2))
            )
            blended_images = self.overlay_two_images(reference_with_rect, candidate_with_rect)

            cv2.putText(
                reference_with_rect,
                self.REFERENCE_LABEL,
                self.BOTTOM_LEFT_CORNER_OF_TEXT,
                self.FONT,
                self.FONT_SCALE,
                self.FONT_COLOR,
                self.LINE_TYPE,
            )
            cv2.putText(
                candidate_with_rect,
                self.CANDIDATE_LABEL,
                self.BOTTOM_LEFT_CORNER_OF_TEXT,
                self.FONT,
                self.FONT_SCALE,
                self.FONT_COLOR,
                self.LINE_TYPE,
            )

            self.add_screenshot_to_log(
                np.concatenate((reference_with_rect, candidate_with_rect), axis=1), "_page_1_rectangles_concat"
            )
            self.add_screenshot_to_log(blended_images, "_page_1_blended")

            if self.show_diff:
                self.add_screenshot_to_log(np.concatenate((diff, thresh), axis=1), "_page_1_diff")

        return score


class ComparisonFailed(AssertionError):
    """The images can't be compared as equal for a reason other than the score: different sizes, or too small."""

    # Robot Framework would otherwise prefix the message with "ComparisonFailed: ".
    ROBOT_SUPPRESS_NAME = True


def _threshold(value):
    """Return ``value`` as a float between 0.0 and 1.0, or raise ``ValueError`` naming ``threshold``."""
    try:
        threshold = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"threshold must be a number between 0.0 and 1.0, got {value!r}") from None
    if not 0.0 <= threshold <= 1.0:
        raise ValueError(f"threshold must be between 0.0 and 1.0, got {threshold}")
    return threshold


def _dpi(value):
    """Return ``value`` as a positive int, or raise ``ValueError`` naming ``DPI``.

    Booleans and numbers with a fractional part are rejected instead of being converted.
    """
    if isinstance(value, bool):
        raise ValueError(f"DPI must be a positive whole number, got {value!r}")
    try:
        number = float(value)
        dpi = int(number)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"DPI must be a positive whole number, got {value!r}") from None
    if dpi != number or dpi <= 0:
        raise ValueError(f"DPI must be a positive whole number, got {dpi}")
    return dpi


def _warn_unknown(where, kwargs):
    for name in kwargs:
        logger.warn(f"{where}: unknown argument '{name}' is ignored.")


def grab_contours(contours):
    """Return the contour list of a ``cv2.findContours`` result (2 values on OpenCV 4/5, 3 on OpenCV 3)."""
    if len(contours) == 2:
        return contours[0]
    if len(contours) == 3:
        return contours[1]
    raise ValueError(f"Unexpected cv2.findContours result with {len(contours)} values")
