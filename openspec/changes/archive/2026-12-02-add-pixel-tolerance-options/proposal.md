# Proposal

## Why

The only tolerance ImageCompare offers is the global SSIM `threshold`. Screenshot users ask for Playwright-style "allow N differing pixels" budgets and for anti-aliasing tolerance. DocTest `VisualTest` has both (`max_diff_pixels`, `max_diff_ratio`, `pixel_intensity_threshold`, `ignore_antialiasing`), and porting them keeps keyword parity, so switching libraries stays a one-line change (proposal §4.1, §7). Experiment E3 also showed that every tolerance trades away detection of small text changes. Users need that trade-off documented with numbers, not just the knobs.

## What Changes

- Add `max_diff_pixels` (int, default `None`) and `max_diff_ratio` (float 0–1, default `None`) to `Compare Images`. When SSIM fails, the comparison still passes if the number (or ratio) of significantly differing pixels is within the budget.
- Add `pixel_intensity_threshold` (int 0–255, default `20`): how much a pixel must change in any colour channel to count as differing.
- Add `ignore_antialiasing` (bool, default `False`): differing pixels on high-contrast edges in both images do not count against the budget (DocTest's edge classifier). Used alone, it sets a zero budget for the remaining pixels.
- Validate the new arguments and log, on every budgeted comparison, the differing, anti-aliasing and total pixel counts.
- Document the measured trade-off in the keyword docs (E3): no global tolerance tells a changed price digit (54 px) apart from a 0.5 px subpixel shift (6,344 px). Masks plus the strict default are the reliable approach.
- Defaults are unchanged (`threshold=0`, no budget), so existing suites behave the same.

## Capabilities

### New Capabilities
- `image-comparison`: how `Compare Images` decides whether two images match. This change adds only the pixel-budget and anti-aliasing tolerance requirements.

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: `ImageCompare/imagecompare.py` (`compare_images` signature and decision flow), plus a pixel-counting helper (the prototype's `count_real_difference_pixels` in `diff.py`).
- API: four new keyword arguments on `Compare Images`, named and defaulted as in DocTest `VisualTest`.
- Docs: a "Choosing a tolerance" section in the library/keyword documentation with the E3 table.
- Dependencies: none new.
- Depends on: `replace-scikit-image-with-opencv-ssim` (comparison pipeline) and `typed-library-arguments` (Robot type conversion, unknown-argument warnings). Interacts with `add-color-change-guard`: budgets count colour differences, so a colour-only change is not let through by an anti-aliasing allowance.
