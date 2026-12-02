# Tasks

## 1. Pixel counting

- [x] 1.1 Add a helper that returns `(differing, antialiased, real)`: without `ignore_antialiasing`, differing = max channel `absdiff` > intensity threshold; with it, differing = grayscale `absdiff` > threshold and on-edge = grayscale 3×3 local range > 60 in both images (DocTest parity). Verify it imports and returns ints.
- [x] 1.2 Unit tests in `utest/test_pixel_tolerance.py` (adapted from DocTest's `test_pixel_tolerance.py`): 10-level uniform change → 0 differing at intensity 20; a 1 px-shifted text line → most differing pixels classed as anti-aliasing; filled-area change → 0 anti-aliasing; red/green equal brightness → 0 differing in `ignore_antialiasing` mode (colour-only changes are the colour check's job), all differing in plain mode. Verify with `pytest utest/test_pixel_tolerance.py`.

## 2. Keyword arguments and decision flow

- [x] 2.1 Add `max_diff_pixels: Optional[int] = None`, `max_diff_ratio: Optional[float] = None`, `pixel_intensity_threshold: int = 20` and `ignore_antialiasing: bool = False` to `compare_images`, with range validation that raises `ValueError` naming the argument. Verify with unit tests for -1, 1.5 and 300.
- [x] 2.2 Evaluate budgets only when the SSIM-based checks failed, using the effective-budget rules in design.md; append `"<n> of <total> pixels differ by more than <t> (+<aa> anti-aliasing)"` to the logged summary. Verify with unit tests: within budget passes, above budget fails, both budgets must hold, `ignore_antialiasing` alone means budget 0, a passing SSIM comparison is never failed by a budget.
- [x] 2.3 Make the budget route relax only SSIM/block-SSIM failures, never a colour-check failure. Verify with unit tests that the red/green rectangle, the red/green "OK" and a 1 px-stroke red/green label (`cv2.putText` scale 0.6, thickness 1; measured guard count 888 px) all fail with `ignore_antialiasing=True` and `max_diff_pixels=100`, and pass that call with `check_color=False`. Needs `add-color-change-guard`; if this change lands first, add the test when the guard lands.
- [x] 2.4 Make diff rectangles fall back to intensity 0 when nothing exceeds the intensity threshold. Verify a unit test where a sub-threshold change fails and still yields at least one rectangle.

## 3. Acceptance tests and documentation

- [x] 3.1 Add Robot acceptance tests in `atest/` with generated fixtures: `Pixel Budget Tolerates Small Change` (a small text change passes with a budget above its pixel count) and `Pixel Budget Exceeded Fails`. Verify with `robot atest/`.
- [x] 3.2 Add a "Choosing a tolerance" section to the library docstring with the E3 table and guidance from design.md, plus argument docs in `Compare Images`. Regenerate README/libdoc via `tasks.py`; verify the section appears in the generated docs.
- [x] 3.3 Add a changelog entry for the new arguments. Verify it appears in the 0.4.0 section.
