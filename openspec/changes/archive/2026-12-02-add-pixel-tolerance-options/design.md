# Design

## Context

After `replace-scikit-image-with-opencv-ssim`, `Compare Images` decides in one comparison function: dimension check, identical fast path, grayscale SSIM against `threshold`, and then the optional checks added by sibling changes. DocTest `VisualTest` (0.36.0) implements pixel budgets in `compare_images`/`count_real_difference_pixels`; the prototype ports them in `docs/proposal/prototype/ImageCompare/diff.py` (`count_real_difference_pixels`) and in `imagecompare.py` (`_compare`). Experiment E3 (`experiments/tolerance_matrix.py`) measured all tolerance strategies against a Chromium-rendered order page: 5 non-identical noise variants and 8 real changes.

## Goals / Non-Goals

**Goals:**
- Argument names, defaults and semantics match DocTest, so the same Robot calls work in both libraries.
- Budgets only relax a failing comparison; the defaults stay strict.
- Honest documentation, backed by E3 numbers.

**Non-Goals:**
- The neighbourhood-envelope test (E3: absorbs hinting completely, 3,428 → 0 px, but not subpixel shifts). Kept for the optional 0.5.0 `rendering_noise_tolerance`.
- Per-region budgets. Masks cover that need.

## Decisions

### Budgets as a second pass route after SSIM

The budget is evaluated only when the SSIM-based checks (SSIM, block SSIM, colour check) fail. If the differing-pixel count is within budget, the comparison passes. This matches DocTest and the prototype: adding `max_diff_pixels` never makes a passing comparison fail. With `threshold=0`, SSIM passes only for practically identical images, so in practice the budget decides.

Effective budget rules (as in the prototype):
- `max_diff_pixels` given → absolute limit.
- Only `max_diff_ratio` given → ratio limit, no absolute limit.
- Only `ignore_antialiasing=True` → absolute limit 0 for non-edge pixels.
- Both budgets given → both must hold.

Alternative: run budgets as an independent check that can also fail a comparison SSIM passed (Playwright style). Rejected: it diverges from DocTest and would change results for existing `threshold > 0` users who add a budget.

### Count differing pixels; colour-only changes belong to the colour check

Plain budgets: differing = max over B, G, R of `|ref − cand|` > `pixel_intensity_threshold` (as in the prototype). With `ignore_antialiasing`: differing = grayscale `|ref − cand|` > threshold, with the edge classification on grayscale too (DocTest parity). Colour-only changes are not counted by budgets at all. They are decided by the colour check (`add-color-change-guard`), and **a budget never turns a colour-check failure into a pass**. Budgets relax only SSIM and block-SSIM failures.

This replaces an earlier decision to count colours in both modes with only the edge classification from grayscale. A spike (scratchpad `ic-spikes/` (Windows 11, Python 3.13, OpenCV 5.1.0 and 4.14.0, 2026-12-02), `pixel_spike.py`, `guard_text.py`) measured three counting rules under `ignore_antialiasing`. It used the Windows Chromium renders: 4 non-identical noise cases (subpixel shifts 0.25/0.5 px, JPEG q95/q85; the hinting and GPU variants rendered pixel-identical on Windows), the 8 E3 real changes, and red/green pairs:

| Counting rule | Noise passed, budget 0 / 100 | E3 real changes passed, budget 0 / 100 | Red/green rect, "OK", thin 1 px text |
|---|---|---|---|
| Grayscale (DocTest, prototype) | 2 / 4 | 4 / 6 | all pass (0 px) |
| Colour count, edges from grayscale (earlier decision) | 1 / 2 | 3 / 6 | thin text passes (459 px, all classed as anti-aliasing) |
| Colour count, colour-only pixels never anti-aliasing | 0 / 0 | 3 / 6 | all fail, but JPEG chroma and subpixel colour fringes break every noise case |

No counting rule both tolerates noise and catches colour changes on text. The colour guard does: it reports 888 px for the thin text, 2,488 for "OK" and 21,513 for the rectangle, and 0 px for all four noise cases. So: grayscale counting (best noise tolerance, DocTest-compatible counts) plus a colour check that budgets cannot override.

### Anti-aliasing classifier (DocTest heuristic)

A differing pixel counts as anti-aliasing when the local range (3×3 dilate minus erode) of the grayscale image is > 60 in *both* reference and candidate. Ported unchanged for parity. E3 shows its limit: it classes 52 of a changed price digit's 54 pixels as anti-aliasing, so with any budget ≥ 2 the digit change passes.

### Validation

`max_diff_pixels` ≥ 0 (int), `max_diff_ratio` in [0, 1], `pixel_intensity_threshold` in [0, 255]. Out-of-range values raise `ValueError` naming the argument. Robot type conversion comes from typed signatures (`typed-library-arguments`).

### Documentation built on E3

The keyword docs get a "Choosing a tolerance" section with this table:

| Strategy | Noise passed (of 5) | Real changes falsely passed (of 8) |
|---|---|---|
| SSIM `threshold=0` (default) | 0 | 0 |
| SSIM `threshold=0.02` | 5 | 6 |
| `ignore_antialiasing` + `max_diff_pixels=0` | 2 | 3 |
| `ignore_antialiasing` + `max_diff_pixels=100` | 5 | 6 |
| `max_diff_pixels=100` | 2 | 6 |

Guidance: keep `threshold=0` and no budget by default; mask dynamic regions; stabilise rendering (same browser, fonts and DPR); and use budgets only where small text changes don't matter.

### Implementation notes

- Order in the comparison: SSIM → (if SSIM failed and a budget is given) budget → colour check. The colour check runs after a budget passed, so a budget can't excuse a colour change even when SSIM also failed.
- The budget arguments are validated with the other arguments, before masks, files or a reference-run copy.
- Difference rectangles use `pixel_intensity_threshold` only when a budget is in use (otherwise 0, as in `fix-screenshot-logging`), and fall back to 0 when nothing exceeds it.
- The "Choosing a tolerance" table is in the `Compare Images` keyword docs (libdoc doesn't show the module docstring) and in the README.
- The E3 order-page renders are not in the repository; the tests use a generated one-digit text change instead (`Total 19.99 EUR` → `Total 18.99 EUR`).

### Cross-review (agy, plan mode)

Confirmed the implementation notes. Fixed: the summary always names the anti-aliasing count (0 without `ignore_antialiasing`), as the logging requirement asks; budget arguments reject booleans, fractional and non-numeric values with errors naming them; new end-to-end tests for a sub-threshold change with budget 0 and for edge-only differences passing only with `ignore_antialiasing`, plus negative-value and plain-mode logging tests.

## Risks / Trade-offs

- [Budgets let real one-digit changes pass] → Inherent; documented with numbers, defaults stay strict.
- [With `check_color=False`, colour-only changes pass under any budget] → The user opted out of colour detection; the `check_color` docs say so. DocTest has the same blind spot (follow-up issue, proposal §8).
- [Diff rectangles in the log use the same intensity threshold, so sub-threshold changes produce no highlight] → Fall back to rectangles at threshold 0 (as in the prototype), so a failing comparison always shows where to look.

## Migration Plan

Additive, ships in 0.4.0. No migration; existing calls behave identically.
