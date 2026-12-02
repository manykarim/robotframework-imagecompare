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
```
#### Different Mask Types to Ignore Parts When Comparing
##### Areas, Coordinates
```python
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

from . import ssim
from .CompareImage import CompareImage
from .version import __version__


@library
class ImageCompare:
    ROBOT_LIBRARY_VERSION = __version__
    DPI = 200
    FONT = cv2.FONT_HERSHEY_SIMPLEX
    BOTTOM_LEFT_CORNER_OF_TEXT = (20, 60)
    FONT_SCALE = 0.7
    FONT_COLOR = (255, 0, 0)
    LINE_TYPE = 2
    REFERENCE_LABEL = "Expected Result (Reference)"
    CANDIDATE_LABEL = "Actual Result (Candidate)"

    def __init__(self, **kwargs):
        self.threshold = kwargs.pop("threshold", 0.0000)
        self.SCREENSHOT_DIRECTORY = Path("screenshots/")
        self.DPI = int(kwargs.pop("DPI", 200))
        self.take_screenshots = bool(kwargs.pop("take_screenshots", False))
        self.show_diff = bool(kwargs.pop("show_diff", False))
        self.screenshot_format = kwargs.pop("screenshot_format", "jpg")
        if not (self.screenshot_format == "jpg" or self.screenshot_format == "png"):
            self.screenshot_format == "jpg"

    @keyword
    def compare_images(self, reference_image, test_image, **kwargs):
        """Compares the images ``reference_image`` and ``test_image``.

        ``**kwargs`` can be used to add settings for ``placeholder_file``

        Result is passed if no visual differences are detected.

        ``reference_image`` and ``test_image`` may be image files, e.g. png, jpg, or tiff.

        Before comparing, both images are converted to 8-bit colour:
        - Transparent pixels are composited onto white, so the colour stored under fully transparent pixels does not matter.
        - Grayscale and 16-bit images are converted to 8-bit colour, and the EXIF orientation of photos is applied.
        - Only the first page or frame of multi-page files (e.g. TIFF) is compared.


        Examples:
        | = Keyword =    |  = reference_image =  | = test_image =       |  = **kwargs = | = comment = |
        | Compare Images | reference.png | candidate.png |                              | #Performs a pixel comparison of both files |
        | Compare Images | reference.png (not existing)  | candidate.png |              | #Will always return passed and save the candidate.png as reference.png |
        | Compare Images | reference.png | candidate.png | placeholder_file=mask.json   | #Performs a pixel comparison of both files and excludes some areas defined in mask.json |

        """
        placeholder_file = kwargs.pop("placeholder_file", None)
        mask = kwargs.pop("mask", None)
        self.DPI = int(kwargs.pop("DPI", self.DPI))
        reference_run = BuiltIn().get_variable_value("${REFERENCE_RUN}", False)

        if reference_run and (os.path.isfile(test_image) == True):
            shutil.copyfile(test_image, reference_image)
            logger.info(f"A new reference file was saved: {reference_image}")
            return

        if os.path.isfile(reference_image) is False:
            raise AssertionError(f"The reference file does not exist: {reference_image}")

        if os.path.isfile(test_image) is False:
            raise AssertionError(f"The candidate file does not exist: {test_image}")

        reference_compare_image = CompareImage(
            reference_image, placeholder_file=placeholder_file, DPI=self.DPI, mask=mask, role="reference"
        )
        candidate_compare_image = CompareImage(test_image, DPI=self.DPI, role="candidate")

        tic = time.perf_counter()
        if reference_compare_image.placeholders != []:
            candidate_compare_image.placeholders = reference_compare_image.placeholders
            reference = reference_compare_image.get_image_with_placeholders()[0]
            candidate = candidate_compare_image.get_image_with_placeholders()[0]
        else:
            reference = reference_compare_image.opencv_images[0]
            candidate = candidate_compare_image.opencv_images[0]

        score = self.check_for_differences(reference, candidate)
        if score > self.threshold:
            logger.info("The compared images are different")
            raise AssertionError("The compared images are different.")

        logger.info("The compared images are equal")

        toc = time.perf_counter()
        logger.info(f"Visual Image comparison performed in {toc - tic:0.4f} seconds")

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

    def check_for_differences(self, reference, candidate):
        """Return the difference score ``1 - SSIM``; log the highlighted differences if it exceeds the threshold."""
        if reference.shape[0] != candidate.shape[0] or reference.shape[1] != candidate.shape[1]:
            self.add_screenshot_to_log(reference, "_reference_page_1")
            self.add_screenshot_to_log(candidate, "_candidate_page_1")
            raise AssertionError(
                f"The compared images have different dimensions:\nreference:{reference.shape}\ncandidate:{candidate.shape}"
            )

        if self.take_screenshots:
            # Not necessary to take screenshots for every successful comparison
            self.add_screenshot_to_log(np.concatenate((reference, candidate), axis=1), "_page_1_compare_concat")

        # Pixel-identical images (after masking) need no similarity analysis.
        if np.array_equal(reference, candidate):
            return 0.0

        if min(reference.shape[:2]) < ssim.WIN_SIZE:
            raise AssertionError(
                f"Images must be at least {ssim.WIN_SIZE}x{ssim.WIN_SIZE} pixels for the similarity analysis, "
                f"got {reference.shape[1]}x{reference.shape[0]}."
            )

        grayA = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
        grayB = cv2.cvtColor(candidate, cv2.COLOR_BGR2GRAY)
        # compute the Structural Similarity Index (SSIM) between the two
        # images, ensuring that the difference image is returned
        mean, diff = ssim.structural_similarity(grayA, grayB)
        score = 1 - mean

        if score > self.threshold:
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


def grab_contours(contours):
    """Return the contour list of a ``cv2.findContours`` result (2 values on OpenCV 4/5, 3 on OpenCV 3)."""
    if len(contours) == 2:
        return contours[0]
    if len(contours) == 3:
        return contours[1]
    raise ValueError(f"Unexpected cv2.findContours result with {len(contours)} values")
