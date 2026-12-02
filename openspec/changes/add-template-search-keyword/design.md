# Design

## Context

ImageCompare 0.2.0 has no template search. The prototype (`docs/proposal/prototype/ImageCompare/imagecompare.py`, `image_should_contain_template`) implements the core in about 20 lines: grayscale `cv2.matchTemplate(TM_SQDIFF_NORMED)`, `minMaxLoc` and an epsilon check. It passes E16 but lacks the `tpl_crop_*` arguments, threshold validation and failure screenshots.

Experiment E6 (solution proposal §6.6) measured an exact-crop minimum of `0.0` on OpenCV 4.14 and `1.84e-7` on OpenCV 5.1. ImageCompare has no OpenCV cap, so users already get OpenCV 5. Requirements: `specs/template-search/spec.md`.

## Goals / Non-Goals

**Goals:**
- Keyword name, argument names and return shape identical to DocTest `VisualTest.Image Should Contain Template` in template mode.
- Deterministic results across OpenCV 4.x and 5.x.

**Non-Goals:**
- DocTest's `detection=sift|orb` modes, multi-scale search and `log_template`. The keyword deliberately doesn't accept a `detection` argument, so a suite that needs SIFT/ORB fails loudly instead of being silently downgraded.
- Returning all occurrences above the threshold.
- Masks on the search image.

## Decisions

1. **Use `TM_SQDIFF_NORMED` on grayscale.** The score is in 0–1 and 0 means identical, so `threshold` reads the same way as in `Compare Images` (0 = exact). The DocTest template mode uses the same method, so thresholds carry over. *Alternative:* `TM_CCOEFF_NORMED` (1 = perfect) is more robust to brightness changes, but would invert the threshold's meaning and break parity.

   Grayscale keeps parity and halves the cost. Its colour blind spot (see `add-color-change-guard`) is accepted here, because templates are located by shape. This is documented in the keyword doc.
2. **Use the epsilon `min_val <= threshold + 1e-6`.** The 1e-6 margin is about five times the measured OpenCV 5 noise (1.84e-7) and far below any meaningful visual difference. A real one-pixel change in a 100×50 template moves the score by roughly 1e-4. *Alternative:* pinning `opencv<5` as DocTest does was rejected, because it blocks Python versions that only get OpenCV 5 wheels and hides the issue instead of fixing it.
3. **Validate inputs before matching.**
   - `threshold` goes through the shared `_threshold` validator (0–1) from `typed-library-arguments`.
   - The crop requires all four arguments or none, with integers, `0 <= x1 < x2 <= w` and `0 <= y1 < y2 <= h`, and is applied as `tpl[y1:y2, x1:x2]`.
   - A size check runs after cropping, because `matchTemplate` raises an unreadable OpenCV assertion when the template is larger than the image.

   The crop is in template coordinates and the end coordinates are exclusive (NumPy slicing). The returned `pt1`/`pt2` describe the cropped region's position in the image. The apply phase confirms these against the DocTest source (task 1.2) before coding.
4. **Return `{"pt1": (x, y), "pt2": (x + w, y + h), "confidence": 1 - min_val}`** as plain Python tuples and float (not NumPy types), so Robot logs it cleanly and `${r}[pt1][0]` works.
5. **Logging.**
   - Use the shared `_log_image` helper. Format, pabot naming, embedding and the directory then follow the library settings.
   - Draw the outline on a copy: green (0, 255, 0) when found, red (0, 0, 255) when not, 2 px.
   - Log on failure or when the keyword's `take_screenshots` argument is true. The library-level `take_screenshots` setting doesn't apply here, matching DocTest, where the argument is per call.
   - Always log an INFO line with the location and confidence.

   Logging the image on every failure goes beyond the prototype. It matches the `Compare Images` rule that failures always carry visual evidence.
6. **Read images with the shared loader** from `robust-image-loading` (unicode paths, RGBA onto white, 16-bit → 8-bit). Until that change lands, the keyword uses whatever loader `Compare Images` uses, so both keywords read files the same way.

## Risks / Trade-offs

- [A template that appears several times matches only the best occurrence, or ties by scan order] → Documented. Users can crop the search region beforehand. A find-all keyword is a possible follow-up.
- [Scaled screenshots (different DPR) are never found at the original scale] → Documented. The failure message includes the best confidence and the screenshot to make the cause visible. Multi-scale search is a non-goal.
- [An all-black template over a black region divides 0 by 0 in `TM_SQDIFF_NORMED`] → *Corrected during implementation:* OpenCV does not return `NaN` there but 1 (no match), measured on OpenCV 4.14 and 5.1. For an all-black template the keyword also computes plain `TM_SQDIFF` and sets the normalised result to 0 where that is exactly 0. Other templates are unaffected. A unit test covers this.
- [Large images make `matchTemplate` slow (A4 @ 200 dpi with a 300 px template takes several hundred ms)] → Acceptable for a test keyword. No downscaling, because that would change the result.

## Cross-review (agy, plan mode)

No blockers or unmet scenarios; the all-black and DocTest-difference notes were confirmed. Fixed: the crop arguments reject booleans and fractional or non-numeric values with an error naming them; the logging tests check the outline colour in the saved image; an all-black template is tested on a white image with a black area and on a white image; the acceptance test checks the screenshot file; fixtures load through `load_image`; task 2.2 describes the all-black handling.

## Migration Plan

Additive. Ships in 0.4.0 (parity release). No migration.
