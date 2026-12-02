# Tasks

## 1. Parity check before coding

- [x] 1.1 Generate test fixtures in `utest/conftest.py`:
  - an exact 100×50 crop of `Beach_left.jpg` at (200, 120);
  - a crop of `Farm_left.jpg`;
  - a crop with a 10 px foreign border;
  - a JPEG q90 re-encoded crop;
  - an all-black image/template pair.

  Generate them into `tmp_path` and add no binaries. Verify that the fixtures load in a smoke test.
- [x] 1.2 Read DocTest `VisualTest.image_should_contain_template` and note its argument names, its `tpl_crop_*` semantics (template coordinates, exclusive ends) and its return shape. If they differ from design.md decision 3/4, update design.md and the spec before coding. Verify by recording the comparison in the PR description. (DocTest 0.36.0 matches decisions 3 and 4: template coordinates, exclusive ends, `{pt1, pt2, confidence}`. Differences: DocTest tests the crop arguments by truthiness, so `tpl_crop_x1=0` counts as missing, and rejects templates under 3x3 px; ImageCompare uses `is None` and has no minimum size.)

## 2. Keyword implementation

- [x] 2.1 Add `image_should_contain_template(image, template, threshold: float = 0.0, take_screenshots: bool = False, tpl_crop_x1: int | None = None, …, tpl_crop_y2: int | None = None)`:
  - load both images with the shared loader;
  - validate `threshold` with `_threshold`;
  - apply and validate the crop (all or none, inside bounds, x1<x2, y1<y2);
  - reject a template larger than the image with both sizes in the message.

  Verify with unit tests for each error case (missing file, incomplete crop, crop outside the template, oversized template, `threshold=2`).
- [x] 2.2 Implement the search: grayscale `cv2.matchTemplate(TM_SQDIFF_NORMED)`, an all-black template matched via `TM_SQDIFF == 0` (OpenCV returns 1, not `NaN`, for 0/0; see design.md), `minMaxLoc`, found if `min_val <= threshold + 1e-6`, return `{"pt1": (x, y), "pt2": (x + w, y + h), "confidence": float(1 - min_val)}` with plain Python types, or raise `AssertionError("The Template was not found in the Image. Best match confidence: …")`. Verify with unit tests:
  - the exact crop returns pt1 (200, 120), pt2 (300, 170) and confidence ≥ 0.999999;
  - the Farm crop fails with the message;
  - the JPEG crop passes at `threshold=0.01`;
  - the bordered crop with crop arguments passes at the expected location;
  - black-on-black passes.
- [x] 2.3 Add a unit test that monkeypatches `cv2.matchTemplate` to return the exact-match result plus 1.84e-7, to emulate OpenCV 5 on any installed version. Verify that `threshold=0.0` passes. Also verify in CI that the real exact-match test passes in both OpenCV 4.x and 5.x legs. (PR #16 CI: both opencv jobs passed `utest/test_template.py`.)

## 3. Logging

- [x] 3.1 Log through `_log_image`: on failure, the image with the best candidate outlined in red; on success with `take_screenshots=True`, the image with the match outlined in green; always an INFO line with the location and confidence. Verify with unit tests that capture `logger.info` and count `<img` entries for the three cases (fail, pass with screenshots, pass without).

## 4. Acceptance tests and documentation

- [x] 4.1 Add `atest/Template.robot`:
  - E16 (template found, result logged);
  - a not-found case with `Run Keyword And Expect Error    The Template was not found in the Image.*`;
  - a crop-argument case;
  - a `take_screenshots=True` case.

  Generate the fixtures in a `Suite Setup` with a small Python helper library in `atest/`. Verify that `invoke atests` passes.
- [x] 4.2 Write the keyword docstring:
  - arguments, return value (with a `${r}[pt1]` example) and threshold meaning (0 = exact, normalised squared difference);
  - grayscale matching, single best match, original scale only;
  - a pointer to DocTest for SIFT/ORB.

  Add the keyword to the README examples and update the keyword-signature snapshot. Verify that the signature test passes and that `invoke libdoc` renders the keyword.
