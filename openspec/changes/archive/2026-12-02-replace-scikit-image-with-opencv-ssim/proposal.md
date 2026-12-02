# Proposal

## Why

ImageCompare pulls in scikit-image (with scipy, networkx, pillow, imageio, tifffile, lazy-loader, packaging) for one function, `structural_similarity`, and `imutils` (sdist only) for one helper, `grab_contours`. Together they cost ~175 MB of site-packages and 130 ms of import time, and they are why the library depends on third parties publishing wheels for every new Python (§5.1, E7). On top of that, identical images go through the full SSIM pipeline (868 ms for an A4 page at 200 dpi, D17), and the modules carry dead imports, an unused temporary directory per image and `print()` logging (D18).

## What Changes

- Compute SSIM with OpenCV and NumPy only, numerically equivalent to the scikit-image call used today (`gaussian_weights=True`: 11×11 Gaussian window, σ = 1.5, reflected borders, sample covariance, edge-cropped mean). E1 measured a maximum score difference of 3.8e-15 on real pairs, on OpenCV 4.14 and 5.1. The difference score `1 − SSIM`, and therefore every existing `threshold`, keeps its meaning.
- Add a fast path: pixel-identical images (after masks are applied) pass immediately with score 0 (A4 @ 200 dpi: 868 ms → 74 ms; 450 px photo: 39.5 ms → 4.5 ms; E5).
- Inline `grab_contours` and remove `imutils`.
- Remove dead code (D18): unused `skimage`, `decimal *` and `imutils.non_max_suppression` imports, the per-image `TemporaryDirectory`, `EAST_CONFIDENCE`, the unreachable page-count branch, and the thread pools used for one image pair. Replace `print()` with `robot.api.logger` (same messages, proper levels).
- Keep the user-visible failure messages unchanged: `The compared images are different.` and `The compared images have different dimensions: …`.
- Runtime dependencies become exactly `opencv-python-headless`, `numpy` and `robotframework`.

## Capabilities

### New Capabilities
- `image-comparison`: how two images are judged equal or different: the difference score, the threshold decision, the identical-image fast path and the failure messages.
- `packaging`: adds the runtime-dependency requirement to the capability introduced by `modernize-packaging-and-ci`.

### Modified Capabilities
- None (no main specs exist yet).

## Impact

- Code: new `ImageCompare/ssim.py`; `ImageCompare/imagecompare.py` (SSIM call, fast path, contour helper, logger, thread pools removed); `ImageCompare/CompareImage.py` (dead imports, temp directory, prints).
- Dependencies: scikit-image and imutils removed from `pyproject.toml`. Anyone who imported `skimage` only through this package must install it themselves.
- CI: the temporary `--no-binary imutils` exception and the ruff `per-file-ignores` from `modernize-packaging-and-ci` are removed.
- Depends on `modernize-packaging-and-ci` (pyproject, `utest/` scaffold, CI). Later changes (`add-comparison-preprocessing-options` for block SSIM, `fix-screenshot-logging` for diff highlights) build on the SSIM map this change exposes.
