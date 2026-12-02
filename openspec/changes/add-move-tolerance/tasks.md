# Tasks

## 1. Movement search helper

- [ ] 1.1 Add `find_moved_distance(reference_area, candidate_area, max_shift)`: crop the template by `max_shift` per side, reject templates under 3×3 or with zero contrast, `matchTemplate(TM_SQDIFF_NORMED)`, accept min ≤ 0.05, return the Euclidean offset or `None`. Verify with unit tests in `utest/test_move_tolerance.py`: a synthetic patch shifted by (2, 0) gives 2.0, (0, 0) gives 0.0, a flat patch gives `None`.
- [ ] 1.2 Add the residual check (max-channel colour difference > 20 on more than 1% of the patch → `None`). Verify with unit tests using generated button fixtures (fill gray→blue, border light→dark 2 px), which return `None`, and a 2 px shift of a text block, which returns 2.0. Assert and record the residual percentages (measured on the E14/E19 fixtures: ≤ 0.20% for the 2 px shift; 87.65% fill, 16.61% border).
- [ ] 1.3 In the region decision, reject a region whose best match is at offset (0, 0) ("changed in place, not moved"), even though the helper reports distance 0.0 and the residual is 0%. Verify with unit tests: a subtle recolour (max channel difference ≤ 20, e.g. a button background `#efefef` → `#eeeeee`) is rejected; a (2, 0) shift is still accepted at 2.0.

## 2. Wire into `Compare Images`

- [ ] 2.1 Add `move_tolerance: Optional[int] = None` to `compare_images` (≥ 0, otherwise `ValueError` naming the argument; 0/None disables). Verify with a unit test for -2 and for the string `"3"` from Robot.
- [ ] 2.2 After the other checks fail, run the search over every diff rectangle with a window padded by `move_tolerance + 2`; pass only if all regions are found at distance ≤ `move_tolerance` (no extra slack). Log each region with its distance or rejection reason. Verify with unit tests: a 2 px shift passes at 3 and fails at 1, new content fails, no rectangles fails, and a diagonal (3, 2) shift fails at 3.
- [ ] 2.3 Run the movement unit tests on OpenCV 4.x and 5.x (CI matrix from `modernize-packaging-and-ci`, or locally in two venvs). Verify both pass with identical results.

## 3. Acceptance tests and documentation

- [ ] 3.1 Add Robot acceptance tests in `atest/` with generated fixtures, ported from E14, E15 and E19: `Moved Content Within Tolerance Passes`, `Moved Content Beyond Tolerance Fails`, `Style Change In Place Is Not Accepted As Movement` (fill and border), and `Subtle Recolour Is Not Accepted As Movement` (the E3 `r_color_btn` or `r_circle_color` render with `move_tolerance=3`). Verify with `robot atest/`.
- [ ] 3.2 Document `move_tolerance` in the `Compare Images` docstring: Euclidean px, per-region search, the residual rule, the template-matching-only scope, and that style changes are never treated as movement (unlike DocTest 0.36.0). Regenerate the docs via `tasks.py`; verify the argument appears.
- [ ] 3.3 Add a changelog entry. Verify it appears in the 0.4.0 section.
