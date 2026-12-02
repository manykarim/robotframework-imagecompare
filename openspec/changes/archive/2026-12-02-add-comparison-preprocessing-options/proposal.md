# Proposal

## Why

Three DocTest `VisualTest` options are missing from ImageCompare, and users have no workaround for the cases they cover:
- Screenshots whose size drifts by device pixel ratio or window size fail with the dimension message before any content is compared.
- Noisy photos and scans need smoothing before SSIM.
- With `threshold > 0`, a small local change is averaged away in the global SSIM score.

Porting `resize_candidate`, `blur` and `block_based_ssim` closes these gaps and keeps keyword parity with DocTest (proposal §4.1, §7.2).

## What Changes

- Add `resize_candidate` (bool, default `False`) to `Compare Images`: when dimensions differ, scale the candidate to the reference size before masking and comparing, and log that it was resized.
- Add `blur` (bool, default `False`): Gaussian-blur both grayscale images before computing the SSIM score.
- Add `block_based_ssim` (bool, default `False`) and `block_size` (int, default `32`): after the global SSIM check passes, also require the worst block's score (1 − mean SSIM over the block) to be within `threshold`. The block scores come from the full-image SSIM map that is already computed, so the option is nearly free. Unlike DocTest, SSIM is not recomputed per block.
- Block scores keep their sign: an anti-correlated block (SSIM < 0) scores above 1 and fails, matching DocTest's anti-correlation fix (no `abs()`).
- All defaults leave today's behaviour unchanged.

## Capabilities

### New Capabilities
- `image-comparison`: how `Compare Images` decides whether two images match. This change adds only the candidate-resizing, blur and block-based SSIM requirements.

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: `ImageCompare/imagecompare.py` (`compare_images` signature and pipeline), plus a block-score helper (the prototype's `block_ssim_min` in `diff.py`).
- API: four new keyword arguments on `Compare Images`, named and defaulted as in DocTest.
- Dependencies: none new (`cv2.resize`, `cv2.GaussianBlur`).
- Depends on: `replace-scikit-image-with-opencv-ssim` (OpenCV SSIM that returns the full SSIM map; dimension-mismatch message) and `typed-library-arguments` (type conversion). Masks (`robust-mask-handling`) are resolved against the reference size, which is why resizing happens before masking.
