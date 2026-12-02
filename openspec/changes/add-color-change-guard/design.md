# Design

## Context

Today `check_for_differences` in `ImageCompare/imagecompare.py` converts both images to grayscale and decides using `1 - SSIM` alone. After `replace-scikit-image-with-opencv-ssim`, the decision runs in a single comparison function: dimension check, then the identical-image fast path, then grayscale SSIM against `threshold`. The colour check slots into that function. The prototype on branch `claude/imagecompare-doctestlibrary-sync-ig1rtj` (`docs/proposal/prototype/ImageCompare/diff.py`, `color_only_pixels`) implements it, and `experiments/colour_guard.py` (E4) measured the alternatives below.

## Goals / Non-Goals

**Goals:**
- Catch equal-brightness colour changes (D12) at `threshold=0`.
- Report zero colour-only pixels for JPEG re-encodes and browser rendering noise, so users with `threshold > 0` are not broken.
- Add little cost: one extra pass over the image, skipped for identical images.

**Non-Goals:**
- Replacing grayscale SSIM with a colour SSIM. That would change the meaning of existing `threshold` values.
- Perceptual colour metrics (CIEDE2000). ΔC on a\*/b\* is enough to separate the measured cases.
- Exposing ΔC, gray tolerance or kernel size as keyword arguments. Keep them as module constants until a user needs them.

## Decisions

### Detect "chroma changed, brightness did not" on blurred Lab differences

For each pixel, compute the a\*/b\* difference between reference and candidate in OpenCV's 8-bit Lab space, box-blur the difference with a 7×7 kernel, and take its Euclidean norm ΔC. In parallel, box-blur the absolute grayscale difference with the same kernel. A pixel is colour-only when ΔC > 20 and the blurred gray difference is ≤ 20.

Blurring the *signed* chroma difference averages out the alternating chroma errors of JPEG 4:2:0 subsampling and anti-aliasing fringes, while a solid colour change survives. The gray condition keeps this check to the blind spot of grayscale SSIM, so a brightness change is not counted twice.

E4 results (`experiments/colour_guard.py`):

| Case | Naive colour-only px | Guarded colour-only px |
|---|---|---|
| Browser noise (hinting, subpixel shifts, GPU raster) | 0–17 | 0 |
| JPEG re-encode q95/q85/q70 of three photos | up to 27,634 | 0 |
| Real photo differences (Beach L/R, Farm L/R) | 249 / 2,970 | 31 / 49 |
| Red vs. green rectangle | 20,301 | 21,513 |
| Red vs. green "OK" text | 1,805 | 2,488 |

Alternatives considered:
- *Naive per-pixel test* (max channel diff > 20 and gray diff ≤ 20): 6–14% false colour-only pixels on JPEG re-encodes. Rejected.
- *SSIM per colour channel*: changes the meaning of existing threshold values and roughly triples the SSIM cost. Rejected.
- *Hue difference in HSV*: unstable for low-saturation pixels (hue undefined near gray). Rejected.

### Reuse `threshold` as the colour-only ratio limit

Fail when `colour_only_pixels / total_pixels > threshold`. With the default `threshold=0`, any colour-only pixel fails, which matches the strict default. Users who already raised `threshold` to absorb noise get the same leeway here; E4 verified that JPEG re-encodes pass at `threshold=0.05`. A separate `color_threshold` argument was considered and rejected: it adds API surface and offers no measured benefit.

### Position in the decision flow

Dimension check → identical fast path → SSIM (and block SSIM, if enabled) → **colour check** → pixel budgets / move tolerance (overrides added by sibling changes). The colour check runs only when the earlier checks still pass, because it can only turn a pass into a fail. The overrides added by sibling changes (pixel budgets, movement tolerance) relax only SSIM/block-SSIM failures and never a colour-check failure. A spike showed that a 1 px-stroke red/green label is classed entirely as anti-aliasing by any edge heuristic (459 differing px), while the guard reports 888 colour-only px (see `add-pixel-tolerance-options` design).

### Masked areas

The check runs on the masked images, like SSIM. Mask fill is identical in both images, so masked pixels never count.

## Risks / Trade-offs

- [Suites that pass today fail after upgrade because of a real colour change] → This is the intended fix. It is documented as a behaviour change in the changelog and keyword docs; `check_color=False` opts out.
- [Natural photos with real local colour shifts produce a few colour-only pixels (31 and 49 px on Beach/Farm L/R)] → Those pairs already fail SSIM at `threshold=0`, and at any `threshold` ≥ 0.001 the colour ratio (< 0.03%) is far below the limit. No new failures there.
- [Small colour changes under 7×7 px are diluted by the blur and can be missed] → Accepted: the check exists for blind-spot regressions such as fills, badges and text colour. The "OK" text case (2,488 px) is detected. Documented in the keyword docs.
- [Numbers measured on Linux only] → Re-measured in a spike (scratchpad `ic-spikes/` (Windows 11, Python 3.13, OpenCV 5.1.0 and 4.14.0, 2026-12-02), `exp/colour_guard.py`, `jpeg_ssim.py`), identical on both OpenCV versions. JPEG q95/q85/q70 re-encodes of Beach_left.jpg, Farm_left.jpg and Beach_left.png give 0 guarded px (naive: up to 27,634), with 1−SSIM 0.0009–0.0385, so all pass at `threshold=0.05`. Windows Chromium noise (subpixel 0.25/0.5 px) gives 0 guarded px. Red/green rectangle 21,513 px, "OK" text 2,488 (2,616 on OpenCV 4.14, whose `putText` differs), 1 px-stroke label 888.
- [Extra cost per comparison] → Lab conversion plus two box blurs, linear in the pixel count; small next to SSIM's Gaussian filters. Skipped for identical images.

## Cross-review (agy, plan mode)

No bugs; the task note on Robot's string conversion was confirmed. Fixed: the text test uses a threshold just above the anti-aliasing SSIM score, so it fails on the colour check; the ratio-within-threshold scenario is tested with a nonzero count; subpixel-shifted coloured text (0.25 and 0.5 px, rendered at 4x) gives 0 colour-only pixels, standing in for browser rendering noise; the mask test keeps an unmasked difference so the colour check runs; the keyword summary mentions the colour check.

## Migration Plan

Ships in the 0.4.0 "parity" release (proposal §11). The changelog entry names the behaviour change and `check_color=False`. Rollback: users set `check_color=False`; no data migration.
