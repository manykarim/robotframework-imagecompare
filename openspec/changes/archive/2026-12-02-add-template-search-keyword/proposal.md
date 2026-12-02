# Proposal

## Why

Users often need to check that a known element (a logo, a button, an icon) appears somewhere in a screenshot whose layout or size changes, which a full-image comparison can't do. DocTest `VisualTest` provides `Image Should Contain Template` for this; ImageCompare has no equivalent (E16 fails on 0.2.0). Porting it in template-matching-only form keeps the library slim (no SIFT/ORB) and keeps keyword parity with DocTest (solution proposal §4.2, §7.3). It also fixes, from the start, an OpenCV 5 float issue that DocTest only hides with its `opencv<5` pin: an exact match scores 1.84e-7 instead of 0.0, so `threshold=0.0` searches fail (E6).

## What Changes

- New keyword `Image Should Contain Template    image    template    threshold=0.0    take_screenshots=False    tpl_crop_x1=None    tpl_crop_y1=None    tpl_crop_x2=None    tpl_crop_y2=None`.
- It searches `template` in `image` by normalised squared-difference template matching and returns a dictionary `{pt1, pt2, confidence}` for the best match: the top-left and bottom-right corners in image pixels, and `1 − difference`.
- It fails with `The Template was not found in the Image.` and the best confidence when the best match differs by more than `threshold`. A tolerance of 1e-6 covers OpenCV 5's float noise on exact matches.
- The optional `tpl_crop_*` arguments crop the template to a rectangle before searching (DocTest parity).
- It logs the image with the match outlined when `take_screenshots` is enabled, and always on failure (best candidate outlined).
- It rejects a template larger than the image, an incomplete or out-of-bounds crop, and a `threshold` outside 0–1 with clear errors.

## Capabilities

### New Capabilities
- `template-search`: Locating a template image inside a larger image, including the match criterion, return value, crop options, error handling and logged evidence.

### Modified Capabilities

## Impact

- Code: `ImageCompare/imagecompare.py` gets a new `@keyword` method. Images are read with the shared loader from `robust-image-loading` and screenshots are logged through the `_log_image` helper from `fix-screenshot-logging`.
- API: one new keyword (additive). The keyword-signature snapshot is updated.
- Dependencies: none new (OpenCV `matchTemplate`). Works with OpenCV 4.x and 5.x and needs no version cap.
- Tests: E16 becomes an acceptance test. New unit tests cover OpenCV 4/5 exact matches, which run in both OpenCV CI legs from `modernize-packaging-and-ci`.
- Out of scope: SIFT/ORB detection, multi-scale search and finding all occurrences. Users who need these use DocTest.
