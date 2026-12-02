# Design

## Context

Today `compare_images` fails at once on a dimension mismatch, scores with `abs(1 - SSIM)` from scikit-image, and has no preprocessing options. `replace-scikit-image-with-opencv-ssim` adds an OpenCV SSIM that returns `(score, ssim_map)`, matching scikit-image's `full=True`. DocTest implements the three options in `compare_images`, `Page.compare_with` and `block_based_ssim_comparison`. The prototype (`docs/proposal/prototype/ImageCompare/imagecompare.py` `_compare`, `diff.py` `block_ssim_min`) ports them.

## Goals / Non-Goals

**Goals:**
- DocTest-compatible names and defaults (`resize_candidate=False`, `blur=False`, `block_based_ssim=False`, `block_size=32`).
- Block SSIM at almost no extra cost, by reusing the full SSIM map.
- No change when the options are off.

**Non-Goals:**
- Aspect-ratio-preserving resizing or cropping. Mismatched aspect ratios are stretched, as in DocTest.
- Configurable blur kernel or sigma.
- A separate threshold for block scores.

## Decisions

### Pipeline order

Load → **resize candidate** → resolve and apply masks (against the reference size) → dimension check → identical fast path → grayscale conversion → **blur** → SSIM → **block check** → colour check / budgets / movement (sibling changes). Resizing before masking keeps mask coordinates in reference space, so one mask file works for both images.

### Resize with `INTER_AREA` only when sizes differ

`cv2.resize(candidate, (ref_w, ref_h), interpolation=cv2.INTER_AREA)`. INTER_AREA gives the fewest moiré artefacts when downscaling, which is the common DPR case (a 2× capture against a 1× reference). Upscaling uses the same call; the quality difference is small next to the inherent blur. Both sizes are logged so that a passing resized comparison can be told apart from a native one.

### Blur only feeds the SSIM score

Both grayscale images are blurred with `GaussianBlur(k×k, σ=1.5)`, where `k = max(3, width/30)` rounded up to an odd number (DocTest's scaling, from the prototype). The blurred images are used only for the SSIM score and map, and therefore for block SSIM. The colour check, pixel budgets, anti-aliasing classification, movement search and log images use the unblurred images.

The prototype also fed blurred gray into the anti-aliasing classifier. That is dropped: blurring removes the very edges the classifier looks for. Alternative considered: blur the colour images before everything. Rejected, because it would weaken the colour check and pixel budgets in ways their own specs don't describe.

### Block scores from the full SSIM map

Iterate over the SSIM map in `block_size` steps (edge blocks are smaller) and take `1 − mean(block)`. Fail if the worst block exceeds `threshold`. DocTest instead recomputes SSIM per block with a 7×7 uniform window. Reusing the 11×11 Gaussian map costs one pass over an array we already have. The cost is that block scores differ slightly from DocTest's (proposal §8); the docs say so.

The block check runs only when the global SSIM check passed; if the global check already failed, block scores are only logged when useful. `block_size` must be ≥ 1 (error otherwise). With `threshold=0`, the global check already fails on any change, so the docs recommend `block_based_ssim` together with `threshold > 0`.

### Signed block score (anti-correlation fix)

The score is `1 − mean`, never `abs(...)`. A block whose structure is inverted has SSIM < 0, so it scores > 1 and fails at any valid threshold. DocTest fixed exactly this bug, where `abs()` turned SSIM −0.9 into "0.9 similar". The global score follows the same rule (owned by `replace-scikit-image-with-opencv-ssim`).

## Risks / Trade-offs

- [`resize_candidate` hides real layout changes that coincide with a size change] → It is off by default, and the resize is logged with both sizes.
- [Block scores differ from DocTest's numerically] → Documented; parity is in names and semantics, not exact numbers.
- [The block check misses changes that straddle block borders and average out] → The 11×11 SSIM window already spreads a change across neighbouring map pixels; acceptable for a coarse local check.
- [Spec scenarios rely on synthetic fixtures] → Measured in a spike (scratchpad `ic-spikes/` (Windows 11, Python 3.13, OpenCV 5.1.0 and 4.14.0, 2026-12-02), `preprocessing_spike.py`):
  - *Blur:* ±3 noise on Beach_left/Farm_left scores 0.0312/0.0259 unblurred and 0.0018/0.0016 blurred (k = 15). The real Beach/Farm L/R changes still score 0.0159/0.0062 blurred. At `threshold=0.005` the noisy copy passes only with `blur=True`, and both real changes still fail.
  - *A4 block check:* the "CHANGED" pair scores 0.0010241 globally (OpenCV 5.1) or 0.0011400 (OpenCV 4.14). The fixture is drawn with `cv2.putText`, whose anti-aliasing differs between OpenCV majors. The worst 32 px block scores 0.748/0.798, so the pair passes at `threshold=0.002` without blocks and fails with them on both versions. Tests assert the pass/fail split, not the exact global score.
  - *Inverted block:* a 32×32 inverted block of random noise has block mean SSIM −0.835, so it scores 1.835 and fails at 0.5. An `abs()` score would be 0.165, which passes. The global score is 0.034. An inverted block of a *photo* has mean SSIM +0.448 (smooth areas stay structurally similar), so fixtures must use fine detail such as noise, as the spec scenario says.
  - *Resize:* a 800×480 page scored 0.0020 after a 2× capture was scaled back with `INTER_AREA` (equal to `INTER_LINEAR`). A ½× capture scaled up scored 0.0229 with `INTER_AREA`, 0.0303 with `INTER_LINEAR` and 0.0235 with `INTER_CUBIC`, so `INTER_AREA` is also the best choice for upscaling.
- [The block check is far more sensitive than the global score] → A JPEG q95 re-encode of the A4 page scores 0.0003 globally, but its worst 32 px block scores 0.0035 (OpenCV 5.1) / 0.0042 (4.14), so it fails at `threshold=0.002`. The docs must say that the threshold has to cover per-block noise when `block_based_ssim` is on (roughly 10× the global noise score in this case).

## Implementation notes

- Order inside the comparison: SSIM → block check (only if SSIM passed) → pixel budgets (relax SSIM and block failures) → colour check.
- `block_size` is validated (≥ 1) with the other arguments, only when `block_based_ssim` is on, before any file is read.
- The A4 fixture is generated in the tests (40 text lines, "CHANGED" added at x=1100, y=600).

## Cross-review (agy, plan mode)

The implementation notes were confirmed. Fixed: `block_size` is validated as a positive whole number (booleans, fractions and text rejected) on every call; tests for `block_size=64` and its log line, masks applied to the resized candidate, a non-square resize and its log line, and pixel budgets that count the unblurred images; the docs say that pixel budgets can still pass a comparison whose block check failed.

## Migration Plan

Additive, ships in 0.4.0. No migration.
