# Design

## Context

ImageCompare has no movement handling today. DocTest's `move_tolerance` (`_check_movement_with_images`, `find_partial_image_distance_with_matchtemplate` plus ORB/SIFT/text fallbacks, ~1,300 lines) accepts a match with `effective_threshold = max(threshold, 0.5)` and never re-checks the content at the found offset. In-place style changes therefore pass as "moved 0.00 px" (verified on 0.36.0: fill gray→blue/red/dark, darker border). The prototype (`docs/proposal/prototype/ImageCompare/diff.py` `find_moved_distance`, `imagecompare.py` `_only_moved`) implements template matching with a residual check. Its first version without the residual check had the same flaw as DocTest. Behaviour tests: E14 (2 px shift, `move_tolerance=3` passes), E15 (`move_tolerance=1` fails), E19 (button fill/border changes fail with `move_tolerance=5`).

## Goals / Non-Goals

**Goals:**
- Tolerate small layout shifts with a few lines of template matching.
- Never accept changed content as moved content.
- The same decision on OpenCV 4.x and 5.x.

**Non-Goals:**
- ORB/SIFT feature matching, text-based movement detection, rotation or scale. These stay DocTest-only (proposal §4.3).
- Tolerating moves beyond the search window around each region.

## Decisions

### Where it runs

Movement tolerance is the last route to a pass. It is evaluated only when SSIM, the colour check and the pixel budgets (sibling changes) left the comparison failing. It reuses the diff rectangles built for the log highlights: connected regions of the per-pixel colour difference, dilated and eroded 5 times, with a minimum area of 100 px and a fallback to all regions when every region is smaller (`fix-screenshot-logging`). If there are no rectangles, it fails.

### Per-region template search

For each rectangle, cut a window padded by `move_tolerance + 2` px from both images (clipped to the image). The template is the reference window cropped by `move_tolerance` on each side; `cv2.matchTemplate(..., TM_SQDIFF_NORMED)` searches it in the candidate window, so the offset per axis is limited to ±`move_tolerance`. The template is rejected when it is smaller than 3×3 or has zero contrast (`ptp == 0`): a flat area can match anywhere. A match is accepted when its normalized squared difference is ≤ 0.05.

The 0.05 acceptance bound is the OpenCV-version safeguard. OpenCV 5 returns 1.84e-7 instead of 0.0 for an exact match (E6), which is far below 0.05, so no extra epsilon is needed here. The exact-match epsilon (`+1e-6`) belongs to `add-template-search-keyword`. The CI matrix runs the movement tests on both majors.

Alternative: accept matches up to 0.5 like DocTest. Rejected, because that bound is what lets style changes through.

### Residual check at the found offset

After the best offset is found, compare the reference template patch with the candidate patch at that offset in colour. Count pixels whose maximum channel difference is > 20; reject the region if they exceed 1% of the patch. Measured (E19 fixtures): a true 2 px page shift leaves 0.2% (content entering the cropped border); fill and border style changes leave 13–87%. A 1% bound sits well between them. Using colour rather than grayscale means an equal-brightness recolour is not accepted as movement either.

Re-measured in a spike (scratchpad `ic-spikes/` (Windows 11, Python 3.13, OpenCV 5.1.0 and 4.14.0, 2026-12-02), `move_spike.py`, Chromium renders of `page.html`). On the E14 pair, all 11 regions are found at offset (2, 0); the largest residual is 0.20% and most are 0.00%. On E19, the fill change leaves 87.65% at offset (0, 0) and the border change 16.61% (best offset (−5, −5)). The r_border_1px regions leave 16–17%. Results are identical on OpenCV 4.14 and 5.1.

### A match at the original position is not movement

The residual check alone is not enough. It ignores differences of 20 levels or less, so a subtle in-place recolour matches at offset (0, 0) with 0.00% residual and would pass as "moved 0.00 px". The spike measured this for the E3 variants `r_color_btn` (button background, max channel difference 2) and `r_circle_color` (`#36c` → `#36d`, max difference 17): both passed with `move_tolerance=3`, and both fail at the strict default. Decision: a region whose best match is at offset (0, 0) is rejected ("changed in place, not moved"). A differing region found exactly where it was is by definition not a move. With this rule, every E3 real change except the 2 px shift fails with `move_tolerance=3`, and the true shift still passes.

### Distance and decision

Distance = Euclidean norm of the offset from the template's original position. A region passes when the distance is ≤ `move_tolerance`. The prototype allowed +0.75 px of slack. It is dropped: offsets are whole pixels and the search window already bounds each axis, so the slack only let diagonal moves such as (3, 2) through at tolerance 3, which the argument's documented meaning doesn't cover. The spike confirmed that dropping it changes nothing for axis-aligned moves: E14 (2 px, tolerance 3) and a 2 px shift at tolerance 2 still pass, and E15 (tolerance 1) still fails, because its best offsets are 1 px with 3–44% residual. A diagonal (3, 2) text shift (distance 3.61) passes at tolerance 3 only with the slack and passes at 4 without it. All regions must pass; the first failure ends the search and is logged.

### Validation

`move_tolerance` must be an integer ≥ 0; `None` or `0` disables it. Negative values raise `ValueError` naming the argument.

### Implementation notes

- `diff.find_moved_offset` returns the offset `(dx, dy)`, so the comparison can reject an area found at (0, 0); `find_moved_distance` wraps it for the distance.
- Movement is the last route in the comparison (after SSIM, block check, budgets and colour check), and it can relax any of their failures, because its own residual check is colour-aware.
- `move_tolerance` is validated with the other arguments, before any file is read.

### Cross-review (agy, plan mode)

Found that passing comparisons did not log each region with its rectangle, distance and the tolerance (unmet logging requirement), and a real bug: `minMaxLoc` breaks ties toward the top-left, so a subtly recoloured region that is uniform along one axis (a full-width band) matched at a shifted offset instead of (0, 0) and passed as moved. Fixed: each region is logged (`Movement: area at (x, y) WxH moved d px, within the n px tolerance`, or the reason it was rejected); the original position wins a tie, so such a band is reported as changed in place. Also: `move_tolerance` is validated as a whole number ≥ 0, and tests cover the disabled default, 0, no changed areas, tiny templates and the rejection log.

## Risks / Trade-offs

- [A large shift splits one element into many regions, which makes the search slower] → Each search is local and small. Measured cost is negligible next to SSIM on the E3 page.
- [Repetitive patterns (tables, grids) can match at a wrong offset within the window] → The residual check still requires the content to match there. A wrong but identical-looking offset is visually indistinguishable, which is acceptable.
- [Regions on the image border are clipped, so their templates are smaller and may fall under 3×3] → They are rejected and the comparison fails. Strict by design; the reason is logged.
- [The 1% residual bound is tuned on browser renders] → It is a module constant. Tests cover both sides (0.2% vs. 13–87%), so a regression in either direction is caught.

## Migration Plan

Additive, ships in 0.4.0. No migration. Users moving from DocTest may see style changes fail that DocTest passed; the changelog calls this out as intended.
