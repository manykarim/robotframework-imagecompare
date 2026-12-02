# Proposal

## Why

`Compare Images` runs SSIM on grayscale images only, so a change that keeps brightness the same is invisible: an equal-brightness red/green swap, or "OK" printed in red instead of green (gray values differ by 2), passes at the default `threshold=0` (D12). The proposal's E4 experiment reproduced this in ImageCompare 0.2.0 and in DocTest 0.36.0. A status colour that flips from green to red is exactly the kind of regression a visual test exists to catch.

## What Changes

- Add a colour-aware check after the grayscale SSIM check. It counts pixels whose chroma (Lab a\*/b\*) changed noticeably while their brightness did not, after both are smoothed with a 7×7 box blur. The comparison fails when the ratio of such pixels exceeds the effective `threshold`.
- Add a `check_color` argument to `Compare Images` (default `True`) to switch the check off.
- Log the number of colour-only pixels when the check fails the comparison.
- **BREAKING (behaviour):** the check is on by default. Comparisons that pass today despite a colour-only change will fail. These are real regressions; `check_color=False` restores the old behaviour, and the changelog says so (proposal §9).

The obvious approach, counting pixels whose colour changed while their gray value did not, is rejected. On a q95 to q70 JPEG re-encode, chroma subsampling makes 6–14% of a photo's pixels "colour-only" (up to 27,634 px). That would break every user who relies on `threshold > 0` to absorb JPEG noise.

## Capabilities

### New Capabilities
- `image-comparison`: how `Compare Images` decides whether two images match. This change adds only the colour-only change detection requirements. The base SSIM score, threshold and dimension-mismatch requirements belong to `replace-scikit-image-with-opencv-ssim`.

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: `ImageCompare/imagecompare.py` (`compare_images` signature and decision flow), plus the comparison helpers introduced by `replace-scikit-image-with-opencv-ssim` (the prototype keeps them in `diff.py`, `color_only_pixels`).
- API: new keyword argument `check_color: bool = True` on `Compare Images`; failure message unchanged (`The compared images are different.`).
- Dependencies: none new (OpenCV `cvtColor` to Lab, `blur`).
- Performance: one Lab conversion and two box blurs per non-identical comparison. Pixel-identical images skip it through the fast path.
- Depends on: `replace-scikit-image-with-opencv-ssim` (comparison pipeline, identical-image fast path) and `typed-library-arguments` (per-call `threshold`, Robot boolean conversion).
