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

### Find a template (logo, button, icon) in a larger image

```RobotFramework
*** Test Cases ***
Logo is shown
    ${match}=    Image Should Contain Template    Screenshot.png    Logo.png
    Should Be Equal As Numbers    ${match}[pt1][0]    200
```

`Image Should Contain Template` returns `pt1` (top-left corner), `pt2` (bottom-right corner) and `confidence`.
It uses grayscale template matching at the original scale; `threshold=0.0` (default) means an exact match.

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

## Choosing a tolerance

The default (`threshold=0`, no pixel budget) fails on any visible difference. `Compare Images` also accepts
DocTest's tolerances: `threshold` (difference score), `max_diff_pixels` / `max_diff_ratio` (pixel budgets),
`pixel_intensity_threshold` and `ignore_antialiasing`. Measured on browser screenshots, none of them tells a
small real change from rendering noise: a changed price digit differed in 54 pixels, a 0.5 px subpixel shift
in 6,344.

| Strategy | Noise passed (of 5) | Real changes falsely passed (of 8) |
|---|---|---|
| `threshold=0` (default) | 0 | 0 |
| `threshold=0.02` | 5 | 6 |
| `ignore_antialiasing` + `max_diff_pixels=0` | 2 | 3 |
| `ignore_antialiasing` + `max_diff_pixels=100` | 5 | 6 |
| `max_diff_pixels=100` | 2 | 6 |

Keep the strict default, mask dynamic areas, and render screenshots the same way (browser, fonts, device pixel
ratio). Use tolerances only where small text changes don't matter.

## Changing settings during a test

The import arguments `threshold`, `take_screenshots`, `show_diff`, `screenshot_format`, `embed_screenshots`,
`screenshot_dir` and `reference_run` can be changed during a test with `Set Threshold`, `Set Take Screenshots`,
`Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots`, `Set Screenshot Dir` and `Set Reference Run`
(the names DocTest's `VisualTest` uses). The library has test scope: a value set this way lasts until the end of
the current test, and the next test starts from the import values again. A setter in `Suite Setup` only affects
the suite setup and teardown; set suite-wide values in the `Library` import instead.

```RobotFramework
*** Test Cases ***
Allow a small difference in this test only
    Set Threshold    0.05
    Compare Images    Reference.jpg    Candidate.jpg
```

## Embedded screenshots

With `embed_screenshots=True` the screenshots are embedded in `log.html` as base64 images instead of being
written to the `screenshot_dir` folder (default `screenshots` next to the log), so the log stays complete when it
is copied on its own. Each embedded screenshot grows the log by about 1.4 times its file size; keep the default
`jpg` format to limit that.

```RobotFramework
*** Settings ***
Library    ImageCompare    embed_screenshots=True
```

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

import base64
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

from . import diff, masks, ssim
from .CompareImage import CompareImage
from .io import load_image
from .version import __version__


@library
class ImageCompare:
    ROBOT_LIBRARY_VERSION = __version__
    DEFAULT_DPI = 72
    MASK_MARGIN = 5
    MASK_COLOR = (255, 0, 0)
    # Exact template matches score up to ~1.84e-7 instead of 0.0 on OpenCV 5.
    TEMPLATE_EPSILON = 1e-6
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
        embed_screenshots: bool = False,
        screenshot_dir: str = "screenshots",
        **kwargs,
    ):
        """Library settings, used by every `Compare Images` call unless the call overrides them.

        | = Argument = | = Description = |
        | ``threshold`` | Largest difference score (``1 - SSIM``) that still passes, between ``0.0`` and ``1.0``. Default ``0.0``: any difference fails. |
        | ``take_screenshots`` | Log a side-by-side screenshot of reference and candidate for every comparison, also passing ones. Default ``False``. |
        | ``show_diff`` | Also log the per-pixel difference image of failing comparisons. Default ``False``. |
        | ``screenshot_format`` | ``jpg`` (default; ``jpeg`` is accepted) or ``png``. Other values fail the import. |
        | ``DPI`` | Resolution used to convert mask units such as ``mm`` and ``cm`` to pixels. Default ``72``. |
        | ``reference_run`` | ``True`` or ``False`` switches reference runs on or off regardless of ``${REFERENCE_RUN}``. Default ``None`` (also given as ``none``): the variable decides. See `Compare Images`. |
        | ``embed_screenshots`` | Embed screenshots in ``log.html`` as base64 images instead of writing files. Default ``False``. |
        | ``screenshot_dir`` | Folder for screenshot files: relative to the log file's folder, or an absolute path. Default ``screenshots``. |

        Every setting except ``DPI`` can be changed during a test: `Set Threshold`, `Set Take Screenshots`,
        `Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots`, `Set Screenshot Dir` and `Set Reference Run`.
        A value set that way lasts until the end of the current test (the library has test scope); the next test
        starts from the import values.

        Boolean arguments follow Robot Framework's rules: ``False``, ``no``, ``off``, ``0`` and ``none`` are false.
        Unknown arguments are ignored with a warning in the log.

        Example:
        | Library | ImageCompare | threshold=0.05 | take_screenshots=True | DPI=200 |
        """
        _warn_unknown("ImageCompare import", kwargs)
        self.threshold = _threshold(threshold)
        self.screenshot_dir = Path(screenshot_dir)
        self.embed_screenshots = embed_screenshots
        self.dpi = _dpi(DPI) if DPI is not None else self.DEFAULT_DPI
        self.take_screenshots = take_screenshots
        self.show_diff = show_diff
        self.screenshot_format = _format(screenshot_format)
        self.reference_run = reference_run

    @keyword
    def compare_images(
        self,
        reference_image: str,
        test_image: str,
        placeholder_file: str | dict | list | None = None,
        mask: str | dict | list | None = None,
        threshold: float | None = None,
        DPI: int | None = None,
        check_color: bool = True,
        max_diff_pixels: int | None = None,
        max_diff_ratio: float | None = None,
        pixel_intensity_threshold: int = 20,
        ignore_antialiasing: bool = False,
        resize_candidate: bool = False,
        blur: bool = False,
        block_based_ssim: bool = False,
        block_size: int = 32,
        move_tolerance: int | None = None,
        **kwargs,
    ):
        """Compares the images ``reference_image`` and ``test_image``.

        Result is passed if no visual differences are detected, i.e. if the difference score
        (``1 - SSIM``) is not greater than the threshold and, with ``check_color`` (default), no more than that
        share of the pixels changed colour without changing brightness.

        | = Argument = | = Description = |
        | ``placeholder_file`` | Path of a JSON file with masks for areas to ignore, or the masks as a dictionary or list. |
        | ``mask`` | Masks as a JSON string, a dictionary, a list of dictionaries or the shorthand ``top:10;bottom:10``. Combined with ``placeholder_file``. |
        | ``threshold`` | Threshold for this call only, between ``0.0`` and ``1.0``. Default: the library ``threshold``. |
        | ``DPI`` | Resolution for mask units such as ``mm`` for this call only. Default: the library ``DPI`` (72). |
        | ``check_color`` | Also fail on colour changes that keep the brightness, see below. Default ``True``. |
        | ``max_diff_pixels`` | Pass anyway if at most this many pixels differ, see *Pixel budgets*. Default: no budget. |
        | ``max_diff_ratio`` | Pass anyway if at most this share of the pixels (0.0 to 1.0) differs. Default: no budget. |
        | ``pixel_intensity_threshold`` | How much (0 to 255) a pixel must change to count for the budgets. Default ``20``. |
        | ``ignore_antialiasing`` | Don't count differences on high-contrast edges in both images. Default ``False``. |
        | ``resize_candidate`` | Scale the candidate to the reference size first if the sizes differ. Default ``False``. |
        | ``blur`` | Smooth both images before the difference score is computed. Default ``False``. |
        | ``block_based_ssim`` | Also require every ``block_size`` block to be within ``threshold``. Default ``False``. |
        | ``block_size`` | Block size in pixels for ``block_based_ssim``. Default ``32``. |
        | ``move_tolerance`` | Pass if every changed area only moved by at most this many pixels, see *Moved content*. Default: off. |

        Unknown arguments are ignored with a warning in the log.

        ``reference_image`` and ``test_image`` may be image files, e.g. png, jpg, or tiff.

        Before comparing, both images are converted to 8-bit colour:
        - Transparent pixels are composited onto white, so the colour stored under fully transparent pixels does not matter.
        - Grayscale and 16-bit images are converted to 8-bit colour, and the EXIF orientation of photos is applied.
        - Only the first page or frame of multi-page files (e.g. TIFF) is compared.

        *Colour changes.* The difference score compares brightness only, so a change from red to a green of the
        same brightness would not show up in it. With ``check_color`` (default) the keyword also counts pixels whose
        colour changed while their brightness did not, averaged over 7x7 pixel neighbourhoods so that JPEG and
        anti-aliasing noise is ignored, and fails when their share of all pixels exceeds ``threshold``. Changes
        smaller than about 7x7 pixels can be missed. Use ``check_color=False`` to compare brightness only, as 0.3
        and earlier did.

        *Preprocessing.* ``resize_candidate`` scales a candidate of a different size to the reference size (with
        ``INTER_AREA``, stretching if the aspect ratio differs) before masks are applied, so masks stay in reference
        coordinates; both sizes are logged. ``blur`` applies a Gaussian blur (kernel width/30, at least 3) to both
        grayscale images for the difference score only: the colour check, pixel budgets and screenshots use the
        original images. ``block_based_ssim`` checks, after the overall score passed, the score of every
        ``block_size`` block of the similarity map, so that a small local change is not averaged away. Use it with
        ``threshold > 0`` (with ``0`` the overall score already fails on any change), and note that a block score is
        much more sensitive than the overall one: a JPEG q95 re-encode of an A4 page scored 0.0003 overall but
        0.0035 in its worst 32 px block. Block scores reuse the overall similarity map, so they differ slightly from
        DocTest's, which recomputes SSIM per block. A block with inverted structure scores above 1 and always fails
        the block check (pixel budgets can still let the comparison pass).

        *Pixel budgets.* When the difference score exceeds ``threshold``, ``max_diff_pixels`` and ``max_diff_ratio``
        let the comparison pass anyway if few enough pixels differ by more than ``pixel_intensity_threshold`` (in any
        colour channel; in brightness with ``ignore_antialiasing``). With both budgets, both must hold. With
        ``ignore_antialiasing`` alone the budget is 0 for pixels off the edges. Budgets never fail a passing comparison
        and never excuse a colour change found by ``check_color``.

        *Choosing a tolerance.* No tolerance tells a small real change from rendering noise: in a measured set of
        browser screenshots, a changed price digit differed in 54 pixels, a 0.5 px subpixel shift in 6,344.
        | = Strategy = | = Noise passed (of 5) = | = Real changes falsely passed (of 8) = |
        | ``threshold=0`` (default) | 0 | 0 |
        | ``threshold=0.02`` | 5 | 6 |
        | ``ignore_antialiasing`` + ``max_diff_pixels=0`` | 2 | 3 |
        | ``ignore_antialiasing`` + ``max_diff_pixels=100`` | 5 | 6 |
        | ``max_diff_pixels=100`` | 2 | 6 |
        Keep the strict default, mask dynamic areas, and render screenshots the same way (browser, fonts, device
        pixel ratio). Use budgets only where small text changes don't matter.

        *Moved content.* With ``move_tolerance`` a failing comparison passes if every changed area is found in the
        candidate, unchanged, at most ``move_tolerance`` pixels (straight-line distance) from where it was. Each area
        is searched with template matching in a window around it; at the found position at most 1% of its pixels may
        differ by more than 20 in a colour channel, and an area found exactly where it was counts as changed, not
        moved. So a changed fill, border or colour is never accepted as movement (DocTest 0.36.0 accepts such changes
        as "moved 0 px"). Rotation, scaling and feature matching (ORB/SIFT) are not supported.

        *Logging.* Every comparison logs one line with the outcome, the difference score, the threshold, the
        number of changed pixels and the elapsed time (or that the images are pixel-identical or differ in size).
        Screenshots are written to the ``screenshot_dir`` folder (default ``screenshots`` next to the log file), or
        embedded in the log with ``embed_screenshots``, and shown in the log:
        - A failing comparison logs a side-by-side image with the changed regions outlined, and a blended image.
          With ``show_diff`` it also logs the per-pixel difference.
        - A comparison of images with different sizes logs one side-by-side image, padded to the same height.
        - A passing comparison logs a side-by-side image only with ``take_screenshots``.

        Screenshots are ``jpg`` (default) or ``png``, see ``screenshot_format``. A screenshot that can't be written is
        reported as a warning. Under pabot the file names start with ``${PABOTQUEUEINDEX}-``; run pabot with
        ``--artifacts jpg,png --artifactsinsubfolders`` so the screenshots are copied next to the merged log.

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
        budget = _budget(max_diff_pixels, max_diff_ratio, pixel_intensity_threshold, ignore_antialiasing)
        block_size = _whole_number("block_size", block_size, 1, None)
        if move_tolerance is not None:
            move_tolerance = _whole_number("move_tolerance", move_tolerance, 0, None)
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
        if resize_candidate and reference.shape[:2] != candidate.shape[:2]:
            logger.info(
                f"Resized the candidate from {candidate.shape[1]}x{candidate.shape[0]} "
                f"to the reference size {reference.shape[1]}x{reference.shape[0]}"
            )
            candidate = cv2.resize(candidate, (reference.shape[1], reference.shape[0]), interpolation=cv2.INTER_AREA)
        if mask_list:
            # Rectangles come from the reference size and are applied to both images.
            height, width = reference.shape[:2]
            rects = masks.resolve(mask_list, width, height, dpi)
            logger.info(f"Masked areas (px): {rects}")
            reference = self._apply_masks(reference, rects)
            candidate = self._apply_masks(candidate, rects)

        try:
            result = self.check_for_differences(
                reference,
                candidate,
                threshold,
                check_color,
                budget,
                blur=blur,
                block_size=block_size if block_based_ssim else None,
                move_tolerance=move_tolerance or None,
            )
        except ComparisonFailed as error:
            logger.info(f"Compare Images failed: {error} ({time.perf_counter() - tic:0.3f} s)")
            # Different dimensions or too small to analyse: in a reference run the candidate is the new baseline.
            if self._is_reference_run():
                self._promote(test_image, reference_image, "differed")
                return
            raise
        logger.info(f"Compare Images {result['summary']} ({time.perf_counter() - tic:0.3f} s)")
        if not result["similar"]:
            if self._is_reference_run():
                self._promote(test_image, reference_image, "differed")
                return
            raise AssertionError("The compared images are different.")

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

    @keyword
    def image_should_contain_template(
        self,
        image: str,
        template: str,
        threshold: float = 0.0,
        take_screenshots: bool = False,
        tpl_crop_x1: int | None = None,
        tpl_crop_y1: int | None = None,
        tpl_crop_x2: int | None = None,
        tpl_crop_y2: int | None = None,
    ):
        """Verifies that ``image`` contains ``template`` and returns where it was found.

        The template is searched at its original scale with normalised squared-difference template matching on
        grayscale images; the best match is used. ``threshold`` is the largest difference that still counts as
        found: ``0.0`` (default) means an exact match, up to ``1.0``. Exact matches pass on OpenCV 4 and 5.

        | = Argument = | = Description = |
        | ``image`` | Path of the image to search in. |
        | ``template`` | Path of the image to search for. It must not be larger than ``image``. |
        | ``threshold`` | Largest normalised squared difference that counts as found, between ``0.0`` and ``1.0``. |
        | ``take_screenshots`` | Log the image with the match outlined in green also when the template is found. |
        | ``tpl_crop_x1`` ... ``tpl_crop_y2`` | Search only this rectangle of the template, in template pixels: from (x1, y1) to (x2, y2), end exclusive. Give all four or none. |

        Returns a dictionary with ``pt1`` (top-left corner as x, y), ``pt2`` (``pt1`` plus the width and height
        of the searched template) and ``confidence`` (1 minus the difference), in image pixels.

        If the template is not found, the keyword fails with ``The Template was not found in the Image.`` and the
        best confidence, and logs the image with the best candidate outlined in red.

        Colours are not compared (grayscale), only the single best match is returned, and scaled templates are not
        found. For feature-based detection (SIFT/ORB) use DocTest's keyword of the same name.

        Examples:
        | ${match}= | Image Should Contain Template | screenshot.png | logo.png |
        | Should Be Equal As Numbers | ${match}[pt1][0] | 200 |
        | Image Should Contain Template | screenshot.png | logo.png | threshold=0.01 | take_screenshots=True |
        """
        threshold = _threshold(threshold)
        searched = load_image(image, "image")
        needle = load_image(template, "template")
        crop = (tpl_crop_x1, tpl_crop_y1, tpl_crop_x2, tpl_crop_y2)
        if any(value is not None for value in crop):
            needle = _crop_template(needle, crop)
        height, width = needle.shape[:2]
        if height > searched.shape[0] or width > searched.shape[1]:
            raise ValueError(
                f"The template ({width}x{height}) is larger than the image ({searched.shape[1]}x{searched.shape[0]})."
            )
        gray_image = cv2.cvtColor(searched, cv2.COLOR_BGR2GRAY)
        gray_template = cv2.cvtColor(needle, cv2.COLOR_BGR2GRAY)
        result = cv2.matchTemplate(gray_image, gray_template, cv2.TM_SQDIFF_NORMED)
        if not gray_template.any():
            # An all-black template has no norm: OpenCV reports 1 (no match) even over a black area.
            # The plain squared difference is 0 exactly where the area is black too.
            exact = cv2.matchTemplate(gray_image, gray_template, cv2.TM_SQDIFF) == 0
            result = np.where(exact, 0.0, result).astype(np.float32)
        min_val, _, min_loc, _ = cv2.minMaxLoc(result)
        found = min_val <= threshold + self.TEMPLATE_EPSILON
        pt1 = (int(min_loc[0]), int(min_loc[1]))
        pt2 = (pt1[0] + width, pt1[1] + height)
        confidence = float(1.0 - min_val)
        logger.info(
            f"Template {'found' if found else 'not found'}: best match at {pt1}-{pt2}, "
            f"confidence {confidence:.6f}, threshold {threshold}"
        )
        if not found or take_screenshots:
            outlined = searched.copy()
            cv2.rectangle(outlined, pt1, pt2, (0, 255, 0) if found else (0, 0, 255), 2)
            self._log_image(outlined, "_template_match" if found else "_template_not_found")
        if not found:
            raise AssertionError(f"The Template was not found in the Image. Best match confidence: {confidence:.6f}")
        return {"pt1": pt1, "pt2": pt2, "confidence": confidence}

    @keyword
    def set_threshold(self, threshold: float):
        """Sets the threshold for the following comparisons, between ``0.0`` and ``1.0``.

        The value lasts until the end of the current test; use the ``threshold`` import argument for all tests.
        A ``threshold`` given to `Compare Images` still takes precedence for that call.

        Example:
        | Set Threshold | 0.05 |
        """
        self.threshold = _threshold(threshold)

    @keyword
    def set_take_screenshots(self, take_screenshots: bool):
        """Sets whether passing comparisons also log a side-by-side screenshot.

        The value lasts until the end of the current test; use the ``take_screenshots`` import argument for all tests.
        """
        self.take_screenshots = take_screenshots

    @keyword
    def set_show_diff(self, show_diff: bool):
        """Sets whether failing comparisons also log the per-pixel difference image.

        The value lasts until the end of the current test; use the ``show_diff`` import argument for all tests.
        """
        self.show_diff = show_diff

    @keyword
    def set_screenshot_format(self, screenshot_format: str):
        """Sets the screenshot format: ``jpg`` (``jpeg`` is accepted) or ``png``.

        The value lasts until the end of the current test; use the ``screenshot_format`` import argument for all tests.
        """
        self.screenshot_format = _format(screenshot_format)

    @keyword
    def set_embed_screenshots(self, embed_screenshots: bool):
        """Sets whether screenshots are embedded in ``log.html`` as base64 images instead of written to files.

        Embedded screenshots make ``log.html`` self-contained but larger (about 1.4 times the image size each);
        ``jpg`` keeps them smaller than ``png``.
        The value lasts until the end of the current test; use the ``embed_screenshots`` import argument for all tests.
        """
        self.embed_screenshots = embed_screenshots

    @keyword
    def set_screenshot_dir(self, screenshot_dir: str):
        """Sets the folder for screenshot files: relative to the log file's folder, or an absolute path.

        Missing folders are created. Screenshots in an absolute folder are linked with ``file:`` URIs, which only
        work on the machine that ran the tests.
        The value lasts until the end of the current test; use the ``screenshot_dir`` import argument for all tests.
        """
        self.screenshot_dir = Path(screenshot_dir)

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

    def _labelled(self, image, label):
        labelled = image.copy()
        cv2.putText(
            labelled,
            label,
            self.BOTTOM_LEFT_CORNER_OF_TEXT,
            self.FONT,
            self.FONT_SCALE,
            self.FONT_COLOR,
            self.LINE_TYPE,
        )
        return labelled

    def _log_image(self, image, suffix):
        """Log ``image``: embedded as base64, or written to the screenshot folder and linked.

        The file name (with the pabot prefix, if any) is built once and used both on disk and in the link.
        If the image can't be written, a warning names the path and no link is logged.
        """
        params = [cv2.IMWRITE_JPEG_QUALITY, 70] if self.screenshot_format == "jpg" else []
        if self.embed_screenshots:
            try:
                ok, data = cv2.imencode(f".{self.screenshot_format}", image, params)
            except cv2.error:
                ok = False
            if not ok:
                logger.warn(f"Could not encode screenshot{suffix} as {self.screenshot_format}")
                return
            mime = "jpeg" if self.screenshot_format == "jpg" else "png"
            encoded = base64.b64encode(data.tobytes()).decode("ascii")
            logger.info(
                f'<img alt="screenshot{suffix}" src="data:image/{mime};base64,{encoded}" '
                f'style="max-width:50%; height:auto;"/>',
                html=True,
            )
            return
        prefix = ""
        try:
            pabot_index = BuiltIn().get_variable_value("${PABOTQUEUEINDEX}", None)
        except RobotNotRunningError:
            pabot_index = None
        if pabot_index is not None:
            prefix = f"{pabot_index}-"
        name = f"{prefix}{uuid.uuid4()}{suffix}.{self.screenshot_format}"
        if self.screenshot_dir.is_absolute():
            target = self.screenshot_dir / name
        else:
            target = Path(self.log_dir) / self.screenshot_dir / name
        try:
            ok, data = cv2.imencode(f".{self.screenshot_format}", image, params)
            if not ok:
                raise OSError("encoding failed")
            target.parent.mkdir(parents=True, exist_ok=True)
            # tofile instead of cv2.imwrite: works with non-ASCII paths on Windows.
            data.tofile(str(target))
        except (OSError, cv2.error) as error:
            logger.warn(f"Could not write screenshot {target}: {error}")
            return
        # A bare absolute Windows path in href is read as a URL scheme, so absolute folders get a file: URI.
        link = target.as_uri() if self.screenshot_dir.is_absolute() else (self.screenshot_dir / name).as_posix()
        # Double quotes: pabot --artifacts only rewrites src="..." and href="..." links to the copied files.
        logger.info(
            f'<a href="{link}" target="_blank"><img src="{link}" style="max-width:50%; height:auto;"/></a>',
            html=True,
        )

    @property
    def log_dir(self):
        try:
            logfile = BuiltIn().get_variable_value("${LOG FILE}")
            if logfile == "NONE":
                return BuiltIn().get_variable_value("${OUTPUTDIR}")
            return os.path.dirname(logfile)
        except RobotNotRunningError:
            return os.getcwd()

    def _log_side_by_side(self, reference, candidate, suffix):
        self._log_image(
            diff.concatenate_safely(
                self._labelled(reference, self.REFERENCE_LABEL), self._labelled(candidate, self.CANDIDATE_LABEL)
            ),
            suffix,
        )

    def check_for_differences(
        self,
        reference,
        candidate,
        threshold,
        check_color=True,
        budget=None,
        blur=False,
        block_size=None,
        move_tolerance=None,
    ):
        """Compare two loaded images and log the screenshots.

        Returns a dict with ``similar``, ``score`` (``1 - SSIM``), ``threshold``, ``changed_pixels`` and a
        one-line ``summary``. Raises ``ComparisonFailed`` for different dimensions or differing images too
        small for the similarity analysis.
        """
        if reference.shape[0] != candidate.shape[0] or reference.shape[1] != candidate.shape[1]:
            self._log_side_by_side(reference, candidate, "_dimensions")
            raise ComparisonFailed(
                f"The compared images have different dimensions:\nreference:{reference.shape}\ncandidate:{candidate.shape}"
            )

        # Pixel-identical images (after masking) need no similarity analysis.
        if np.array_equal(reference, candidate):
            if self.take_screenshots:
                self._log_side_by_side(reference, candidate, "_compare_concat")
            return {
                "similar": True,
                "score": 0.0,
                "threshold": threshold,
                "changed_pixels": 0,
                "summary": "passed: the images are pixel-identical",
            }

        if min(reference.shape[:2]) < ssim.WIN_SIZE:
            raise ComparisonFailed(
                f"Images must be at least {ssim.WIN_SIZE}x{ssim.WIN_SIZE} pixels for the similarity analysis, "
                f"got {reference.shape[1]}x{reference.shape[0]}."
            )

        gray_reference = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
        gray_candidate = cv2.cvtColor(candidate, cv2.COLOR_BGR2GRAY)
        if blur:
            # Only the difference score uses the blurred images.
            kernel = _blur_kernel(reference.shape[1])
            gray_reference = cv2.GaussianBlur(gray_reference, (kernel, kernel), 1.5)
            gray_candidate = cv2.GaussianBlur(gray_candidate, (kernel, kernel), 1.5)
        mean, ssim_map = ssim.structural_similarity(gray_reference, gray_candidate)
        score = 1 - mean
        difference = diff.color_difference(reference, candidate)
        changed_pixels = int(np.count_nonzero(difference))
        similar = score <= threshold
        notes = []
        if similar and block_size:
            worst = diff.worst_block_score(ssim_map, block_size)
            notes.append(f"worst {block_size} px block score {worst:.6f}")
            similar = worst <= threshold
        if not similar and budget is not None:
            similar, note = self._within_budget(reference, candidate, budget)
            notes.append(note)
        # Runs also after a budget let the comparison pass: budgets never excuse a colour change.
        if similar and check_color:
            # Grayscale SSIM can't see colour changes that keep the brightness.
            color_only = diff.color_only_pixels(reference, candidate)
            if color_only / difference.size > threshold:
                similar = False
                notes.append(f"{color_only} pixels changed colour without changing brightness")
        if not similar and move_tolerance:
            similar, note = self._only_moved(reference, candidate, difference, move_tolerance)
            notes.append(note)
        outcome = "passed" if similar else "failed"
        summary = f"{outcome}: difference score {score:.10f}, threshold {threshold}, {changed_pixels} changed pixels"
        summary += "".join(f"; {note}" for note in notes)

        if not similar:
            self._log_differences(reference, candidate, difference, budget["intensity"] if budget else 0)
        elif self.take_screenshots:
            self._log_side_by_side(reference, candidate, "_compare_concat")
        return {
            "similar": similar,
            "score": score,
            "threshold": threshold,
            "changed_pixels": changed_pixels,
            "summary": summary,
        }

    def _only_moved(self, reference, candidate, difference, move_tolerance):
        """Return whether every changed area only moved by at most ``move_tolerance`` px, and a note."""
        rects = diff.diff_rectangles(difference)
        if not rects:
            return False, "no changed areas to search for movement"
        pad = move_tolerance + 2
        height, width = reference.shape[:2]
        for rect in rects:
            y0, x0 = max(0, rect["y"] - pad), max(0, rect["x"] - pad)
            y1 = min(height, rect["y"] + rect["height"] + pad)
            x1 = min(width, rect["x"] + rect["width"] + pad)
            area = f"area at ({rect['x']}, {rect['y']}) {rect['width']}x{rect['height']}"
            offset = diff.find_moved_offset(reference[y0:y1, x0:x1], candidate[y0:y1, x0:x1], move_tolerance)
            if offset is None:
                reason = f"{area} could not be matched as moved content within {move_tolerance} px"
            elif offset == (0, 0):
                reason = f"{area} changed in place, it did not move"
            elif np.hypot(*offset) > move_tolerance:
                reason = f"{area} moved {np.hypot(*offset):.2f} px, more than the {move_tolerance} px tolerance"
            else:
                logger.info(
                    f"Movement: {area} moved {np.hypot(*offset):.2f} px, within the {move_tolerance} px tolerance"
                )
                continue
            # The first area that did not just move decides; the areas after it are not searched.
            logger.info(f"Movement: {reason}")
            return False, reason
        return True, f"all {len(rects)} changed areas moved within the {move_tolerance} px tolerance"

    def _within_budget(self, reference, candidate, budget):
        """Return whether the differing pixels fit the budget, and a note for the summary."""
        differing, antialiased, real = diff.count_difference_pixels(
            reference, candidate, budget["intensity"], budget["ignore_antialiasing"]
        )
        counted = real if budget["ignore_antialiasing"] else differing
        total = reference.shape[0] * reference.shape[1]
        within = True
        if budget["max_pixels"] is not None:
            within = within and counted <= budget["max_pixels"]
        if budget["max_ratio"] is not None:
            within = within and counted / total <= budget["max_ratio"]
        # Without ignore_antialiasing nothing is classed as anti-aliasing, so the count is 0.
        note = f"{counted} of {total} pixels differ by more than {budget['intensity']} (+{antialiased} anti-aliasing)"
        note += ", within the pixel budget" if within else ", above the pixel budget"
        return within, note

    def _log_differences(self, reference, candidate, difference, intensity=0):
        # Outline what the budget counted; fall back to every change if nothing exceeds the intensity threshold.
        rects = diff.diff_rectangles(difference, intensity) or diff.diff_rectangles(difference)
        reference_with_rects = diff.highlight(reference, rects)
        candidate_with_rects = diff.highlight(candidate, rects)
        self._log_side_by_side(reference_with_rects, candidate_with_rects, "_rectangles_concat")
        self._log_image(diff.blend(reference_with_rects, candidate_with_rects), "_blended")
        if self.show_diff:
            self._log_image(difference, "_diff")


class ComparisonFailed(AssertionError):
    """The images can't be compared as equal for a reason other than the score: different sizes, or too small."""

    # Robot Framework would otherwise prefix the message with "ComparisonFailed: ".
    ROBOT_SUPPRESS_NAME = True


def _crop_template(template, crop):
    """Return ``template[y1:y2, x1:x2]`` or raise ``ValueError`` naming the crop arguments."""
    names = "tpl_crop_x1, tpl_crop_y1, tpl_crop_x2 and tpl_crop_y2"
    if any(value is None for value in crop):
        raise ValueError(f"Give all of {names} or none of them, got {crop}.")
    values = []
    for value in crop:
        try:
            if isinstance(value, bool):
                raise ValueError
            number = float(value)
            if number != int(number):
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f"{names} must be whole numbers, got {crop}.") from None
        values.append(int(number))
    x1, y1, x2, y2 = values
    height, width = template.shape[:2]
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError(
            f"{names} must describe a rectangle inside the {width}x{height} template "
            f"with x1 < x2 and y1 < y2, got ({x1}, {y1}) to ({x2}, {y2})."
        )
    return template[y1:y2, x1:x2]


def _budget(max_diff_pixels, max_diff_ratio, pixel_intensity_threshold, ignore_antialiasing):
    """Validate the pixel-budget arguments; return None when no budget applies."""
    if max_diff_pixels is not None:
        max_diff_pixels = _whole_number("max_diff_pixels", max_diff_pixels, 0, None)
    if max_diff_ratio is not None:
        try:
            if isinstance(max_diff_ratio, bool):
                raise ValueError
            max_diff_ratio = float(max_diff_ratio)
        except (TypeError, ValueError):
            raise ValueError(f"max_diff_ratio must be between 0.0 and 1.0, got {max_diff_ratio!r}") from None
        if not 0.0 <= max_diff_ratio <= 1.0:
            raise ValueError(f"max_diff_ratio must be between 0.0 and 1.0, got {max_diff_ratio}")
    pixel_intensity_threshold = _whole_number("pixel_intensity_threshold", pixel_intensity_threshold, 0, 255)
    if max_diff_pixels is None and max_diff_ratio is None and not ignore_antialiasing:
        return None
    if max_diff_pixels is None and max_diff_ratio is None:
        # ignore_antialiasing alone: no difference off the edges is allowed.
        max_diff_pixels = 0
    return {
        "max_pixels": None if max_diff_pixels is None else int(max_diff_pixels),
        "max_ratio": None if max_diff_ratio is None else float(max_diff_ratio),
        "intensity": int(pixel_intensity_threshold),
        "ignore_antialiasing": bool(ignore_antialiasing),
    }


def _whole_number(name, value, minimum, maximum):
    """Return ``value`` as an int within ``minimum``..``maximum`` (no maximum if None), or raise ``ValueError``."""
    allowed = f"between {minimum} and {maximum}" if maximum is not None else f"{minimum} or more"
    try:
        if isinstance(value, bool):
            raise ValueError
        number = float(value)
        if number != int(number):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a whole number {allowed}, got {value!r}") from None
    if number < minimum or (maximum is not None and number > maximum):
        raise ValueError(f"{name} must be {allowed}, got {value!r}")
    return int(number)


def _blur_kernel(width):
    """Gaussian kernel size for ``blur``: width / 30, rounded up to an odd number, at least 3 (as DocTest)."""
    kernel = max(3, int(np.ceil(width / 30)))
    return kernel if kernel % 2 else kernel + 1


def _format(value):
    """Return ``jpg`` or ``png`` for a screenshot format (``jpeg`` and a leading dot accepted), or raise ``ValueError``."""
    screenshot_format = str(value).strip().lower().removeprefix(".")
    screenshot_format = "jpg" if screenshot_format == "jpeg" else screenshot_format
    if screenshot_format not in ("jpg", "png"):
        raise ValueError(f"screenshot_format must be 'jpg' or 'png', got {value!r}")
    return screenshot_format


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
