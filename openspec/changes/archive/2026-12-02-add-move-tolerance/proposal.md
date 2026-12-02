# Proposal

## Why

Screenshots of web and desktop UIs often differ only because an element shifted by a pixel or two (font metrics, layout rounding). Today that fails at any useful `threshold`. DocTest `VisualTest` offers `move_tolerance` for this, but its implementation has two problems for ImageCompare:
- It is a ~1,300-line template/ORB/SIFT/text fallback chain that would break the "slim" promise.
- It accepts in-place style changes as movement. With `effective_threshold = max(threshold, 0.5)` and no check of the content at the found offset, a button whose fill or border changed matches at offset 0 and passes as "moved 0.00 px". This was verified on DocTest 0.36.0 (proposal §8, issue #49).

## What Changes

- Add `move_tolerance` (int pixels, default `None`, meaning disabled) to `Compare Images`. When the other checks fail, each differing region is searched in the candidate with template matching within ±`move_tolerance` px. The comparison passes if every region is found at a distance ≤ `move_tolerance`.
- Add a residual check that DocTest lacks: at the found offset, at most 1% of the region's pixels may differ in colour by more than 20. In E19, a true 2 px shift left 0.2% residual pixels, while fill and border style changes left 13–87%.
- Log each region with its measured distance, or the reason it was rejected.
- Use template matching only. No ORB, SIFT or text-based fallbacks (proposal §4.2, §4.3).
- Acceptance of a match is independent of OpenCV's major version (OpenCV 5 reports 1.84e-7 instead of 0.0 for exact matches, E6).

## Capabilities

### New Capabilities
- `image-comparison`: how `Compare Images` decides whether two images match. This change adds only the movement tolerance requirements.

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: `ImageCompare/imagecompare.py` (`compare_images` signature and decision flow), plus region-finding and movement helpers (the prototype's `diff_rectangles` and `find_moved_distance` in `diff.py`, `_only_moved` in `imagecompare.py`).
- API: new keyword argument `move_tolerance: Optional[int] = None`, the same name as in DocTest.
- Dependencies: none new (`cv2.matchTemplate`).
- Depends on: `replace-scikit-image-with-opencv-ssim` (pipeline), `typed-library-arguments` (type conversion) and `fix-screenshot-logging` (diff rectangles from `absdiff`, shared with the log highlights). The OpenCV 4/5 CI matrix comes from `modernize-packaging-and-ci`.
