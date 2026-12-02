# Design

## Context

- `imagecompare.py` calls `skimage.metrics.structural_similarity(grayA, grayB, gaussian_weights=True, full=True)` on uint8 grayscale (data range 255 inferred from the dtype), sets `score = abs(1 - score)`, and fails if `score > self.threshold`. It thresholds the SSIM map with Otsu to draw highlight rectangles, using `imutils.grab_contours`.
- Each comparison creates two `CompareImage` objects in a 2-worker thread pool, applies masks in another pool, checks a page count that is always 1 for images, and runs `check_for_differences` in an 8-worker pool, for a single image pair.
- `CompareImage.py` imports `skimage.io/measure/util/draw`, `decimal *`, `imutils.non_max_suppression`, creates a `tempfile.TemporaryDirectory()` per image that is never used, and reports through `print()`.
- The prototype (`docs/proposal/prototype/ImageCompare/ssim.py`, `diff.grab_contours`, `_compare` fast path) on `claude/imagecompare-doctestlibrary-sync-ig1rtj` implements all three parts. `experiments/ssim_equivalence.py` (E1) and `experiments/benchmark.py` (E5) give the numbers in the proposal.
- `modernize-packaging-and-ci` provides `utest/`, the CI matrix with OpenCV 4.x and 5.x jobs, and the temporary `--no-binary imutils` / ruff exceptions that this change removes.

## Goals / Non-Goals

**Goals:**
- Exact score compatibility (≤ 1e-9; measured ≤ 1.3e-13 on synthetic pages) so no user has to retune `threshold`.
- The SSIM map is available to later changes (block SSIM, highlights) without recomputation.

**Non-Goals:**
- New highlight rectangles, the score in the log, or the undocumented `EXTENSION` environment variable: `fix-screenshot-logging` replaces the highlight pipeline and decides about `EXTENSION` there.
- Copying images before masking (D19): `robust-mask-handling`.
- Image decoding changes: `robust-image-loading`.
- The uniform 7×7 window variant (DocTest's `gaussian_weights=False`): add it only if a later change needs it.

## Decisions

### SSIM in `ImageCompare/ssim.py`, float64, `GaussianBlur` with `BORDER_REFLECT`
Port the prototype function: convert to float64, filter with `cv2.GaussianBlur(x, (11, 11), 1.5, borderType=cv2.BORDER_REFLECT)` (scikit-image: `truncate=3.5` → radius 5; scipy's `mode="reflect"` is OpenCV's `BORDER_REFLECT`), use the sample covariance factor `N/(N−1)` with N = 121, constants `K1 = 0.01`, `K2 = 0.03`, data range 255, and average the map without the 5-pixel border, as scikit-image does. The function returns `(mean, map)`.
*Alternatives:* float32 halves memory but breaks the 1e-9 tolerance on A4 pages; `cv2.quality.QualitySSIM` lives in opencv-contrib (not in the headless wheel) and uses a different window, so scores would change.

### Score is `1 − mean SSIM` (no `abs`)
Mean SSIM is at most 1, so `abs(1 − s)` and `1 − s` are equal for every input; the plain form is clearer and matches the prototype. Decision rule unchanged: fail when `score > threshold`.

### Fast path after masking, before grayscale conversion
`np.array_equal(reference, candidate)` runs on the masked BGR arrays, after the dimension check (where shapes differ it can't be true anyway). Masks are applied identically to both images, so masked-out differences still lead to the fast path. When `take_screenshots` is on, the side-by-side image is still logged, so log output for passing comparisons does not change.

### Too-small images
SSIM needs at least an 11×11 window. scikit-image raised a `ValueError` here. The new code raises `AssertionError("Images must be at least 11x11 pixels for the similarity analysis …")` after the fast path, so identical tiny images still pass.

### Remove thread pools and dead code
With one image pair, the pools only add overhead and hide exceptions behind `future.exception()`. Load, mask and compare sequentially. `check_for_differences(reference, candidate)` returns the score and `compare_images` makes the threshold decision; the page index and the shared result list are gone. The page-count branch is removed because an image always has one page. `CompareImage` keeps its loading/mask role (other changes rework it) but loses the temporary directory, the unused imports and `EAST_CONFIDENCE`.

### `grab_contours` inlined
Six lines handle the 2-tuple (OpenCV 4/5) and 3-tuple (OpenCV 3) return shapes of `cv2.findContours`; they live next to the highlight code.

### Logging via `robot.api.logger`
Replace each `print()` with `logger.info` (results, timing) or `logger.debug` (object creation time), and the `*HTML*` print with `logger.info(..., html=True)`. Message texts stay the same; `fix-screenshot-logging` later adds the score and threshold.
The error prints in `CompareImage` (unreadable mask file or JSON, mask on a missing page) become `logger.warn`, so they show up in the log's warning list.

### Tests
- `utest/test_ssim.py`: golden scores for the three `atest/testdata` pairs (spec values, ±1e-9) and generated pairs (noise, shifted text). An equivalence test against scikit-image on random images runs only when scikit-image is installed (`pytest.importorskip`); the CI `opencv` job installs scikit-image for that step only.
- `utest/test_compare.py`: threshold decision, fast path (score 0, no highlight images logged; monkeypatched `BuiltIn.get_variable_value` so tests run outside Robot), dimension message, tiny images.
- `atest/Compare.robot` passes unchanged.

### Lock constraint for scipy removed
The `[tool.uv] constraint-dependencies` scipy floor from `modernize-packaging-and-ci` existed only because scikit-image pulled in scipy; it goes with scikit-image. The NumPy floor for Python 3.15 stays: NumPy itself still needs it.

## Risks / Trade-offs

- [Golden values on other platforms] → Re-measured in a spike (scratchpad `ic-spikes/` (Windows 11, Python 3.13, OpenCV 5.1.0 and 4.14.0, 2026-12-02), `exp/ssim_equivalence.py`, `exp/benchmark.py`). The three atest pairs give 0.0183035356 / 0.0140404655 / 0.0301775123 on both OpenCV 4.14 and 5.1 (Linux values identical). The OpenCV implementation matches scikit-image 0.26 within 4.4e-14 (score) and 1.4e-11 (map) for both window modes. The synthetic A4 page's score differs between OpenCV majors (0.0010241 vs 0.0011400), because `cv2.putText` draws the fixture differently, not because of SSIM. Equivalence tests on generated pages therefore compare against scikit-image on the same image, and golden values come only from the committed atest photos. Timings on Windows: identical 450 px photo 17.4 → 2.6 ms, identical A4 369 → 53.5 ms (14.5%, within the 25% spec bound), different A4 484 → 379 ms.
- [Float rounding differs on some CPU/BLAS] → OpenCV's GaussianBlur on float64 is deterministic per platform; the 1e-9 tolerance is about four orders of magnitude above the measured differences, and CI runs on Linux, Windows and macOS.
- [Users relying on `skimage` installed transitively] → Changelog entry; the import was never part of the API.
- [Peak memory on large pages] → Five float64 maps of an A4 page at 200 dpi are ~155 MB, the same order as scikit-image today. Acceptable; revisit only if users report problems.
- [Removing the thread pools makes very large comparisons slower] → E5 shows the sequential prototype is faster (A4 different: 905 → 576 ms) because the pools were never doing parallel work.

## Cross-review (agy, plan mode, after the merge)

This change was merged (PR #9) before the agy review; the review ran afterwards on the merged diff and the current code. All spec scenarios are met and the implementation notes are sound. Fixed in a follow-up PR: `structural_similarity` rejects non-2D input; the dependency test ignores requirements behind extras; the CI wheels-only job asserts that exactly numpy, opencv-python-headless, robotframework and robotframework-imagecompare are installed; tests for a score equal to the threshold, no screenshots on the masked fast path, an image under 11 px wide and the 11x11 minimum.

## Migration Plan

Ships in 0.3.0 with `modernize-packaging-and-ci`. No user action is needed; thresholds keep their meaning. Rollback: revert the commit and restore the two dependencies.
