# Design

## Context

All log output comes from `ImageCompare/imagecompare.py`:

- `add_screenshot_to_log` builds the file name. It adds the pabot prefix to the link only (D11), writes with `cv2.imwrite` (fails on non-ASCII paths on Windows) and prints `*HTML*` with `width:50%` (D16).
- `check_for_differences` thresholds the SSIM map with Otsu, dilates/erodes it `EXTENSION` times (env var, default 2) and draws rectangles. It concatenates with `np.concatenate`, which raises for different heights. On a dimension mismatch it logs reference and candidate separately.
- `__init__` compares where it should assign for the format (D10).

The prototype (`docs/proposal/prototype/ImageCompare/imagecompare.py` `_log_image`, `_log_comparison`; `diff.py` `diff_rectangles`, `concatenate_safely`, `highlight`, `blend`) implements the target behaviour and passes E12/E17 and the original `atest/Compare.robot`. Requirements: `specs/comparison-logging/spec.md`.

## Goals / Non-Goals

**Goals:**
- One function owns the screenshot write path (name, encode, write, link), so `add-setter-keywords-and-embedded-screenshots` can add embedding and a configurable directory in one place.
- Rectangles that match what actually changed, using no tuning env var.

**Non-Goals:**
- Configurable screenshot directory, base64 embedding and setter keywords (`add-setter-keywords-and-embedded-screenshots`). The directory stays `screenshots/`.
- Changing the pass/fail decision or the SSIM score (`replace-scikit-image-with-opencv-ssim`, tolerance changes).
- The page-count mismatch path for multi-page inputs. ImageCompare only loads single images, so it stays as is apart from using the shared logging helper.

## Decisions

1. **Build the screenshot name once.** `name = f"{PABOTQUEUEINDEX}-" (if set) + uuid4 + suffix + .ext`, and use `rel = screenshot_dir / name` for both the absolute write path (`output_dir / rel`) and the link (`rel.as_posix()`). This removes the asymmetry instead of adding a second prefix. `uuid4` replaces `uuid1`, which leaks the host MAC address and gains nothing.
   *Found during implementation:* under pabot the files are written to `pabot_results/<n>/screenshots/`, not next to the merged log, so the prefix alone never made links work. pabot 5.x `--artifacts jpg,png --artifactsinsubfolders` copies them to `<outputdir>/screenshots/<timestamp>-<n>-<file>` and rewrites matching links, but only `src="…"`/`href="…"` (double quotes); 0.2.0 wrote `src='…'`, so its pabot links were never rewritten. The link HTML therefore uses double quotes, and the docs tell pabot users to pass those two options. Measured with pabot 5.2.2 on `atest/` (2 processes): 24 of 24 links resolve; with single quotes 24 of 24 were broken.
2. **Encode with `cv2.imencode` and write with `ndarray.tofile`.** This is unicode-safe on Windows, and the same encoded bytes can later be base64-embedded. The alternative, `cv2.imwrite` on a temporary ASCII path plus a move, costs an extra copy and has more edge cases. JPEG quality stays 70, as today.
3. **Validate the format with a pure helper** (`_format(value) -> "jpg" | "png"`: lower-case, strip a leading dot, `jpeg` → `jpg`, otherwise `ValueError`). The setter keyword in the follow-up change reuses it. Raising rather than falling back to `jpg` was chosen because a silent fallback is the defect D10 describes. The proposal's compatibility table accepts this break.
4. **Log through `robot.api.logger.info(..., html=True)`** instead of `print("*HTML* …")`. It works from threads and outside Robot, and doesn't depend on stdout capture. The style changes from `width:50%` to `max-width:50%; height:auto` (DocTest #140).
5. **Rectangles from the absolute colour difference.**
   - Compute the per-pixel max over channels of `cv2.absdiff` and binarise at `> 0` (no tolerance option exists in this change).
   - Apply a fixed 5-iteration dilate/erode to merge nearby glyph fragments.
   - Find external contours, using an inlined `grab_contours` so this doesn't depend on `imutils`.
   - Keep contours with area ≥ 100 px. If none survive but changed pixels exist, keep all of them.

   This follows DocTest `get_diff_rectangles` / `_small_difference_regions`. Otsu on the SSIM map was rejected because SSIM is a windowed statistic: its regions bleed by about 5 px and Otsu picks an arbitrary cut on near-uniform maps. The `EXTENSION` env var is removed. It was undocumented (D18) and the fixed iteration count replaces it.
6. **Padded side-by-side** (`concatenate_safely`): convert grayscale to BGR, pad the shorter image at the bottom with (240, 240, 240) and `hstack`. Used for every side-by-side, including the dimension-mismatch path, which then logs one image instead of two. The blended image and the difference image are only logged for equal sizes, because they are undefined otherwise.
7. **Diagnostic summary.** The comparison returns a result dict (`similar`, `score`, `threshold`, `changed_pixels`, `summary`), and the keyword logs one INFO line with the summary and the elapsed time. The changed-pixel count is `count_nonzero(colour_diff > 0)`, reusing the diff computed for the rectangles. Later tolerance changes append their own notes to `summary`.
8. **The show_diff image is the colour difference map, not `[ssim_diff | thresh]`.** It is the same data the rectangles come from, so what the user sees matches the outline.

9. **Helpers live in `ImageCompare/diff.py`** (`grab_contours`, `color_difference`, `diff_rectangles`, `highlight`, `blend`, `concatenate_safely`), so later changes (pixel tolerance, block SSIM, move tolerance) extend one module. The unused `get_images_with_highlighted_differences`, `get_diff_rectangle`, `overlay_two_images` and `_create_directory` methods are removed. Only the `E501` ruff exception for docstring tables remains.

10. **Cross-review (agy, plan mode).** Confirmed the double-quote/pabot spec change as sound. Found that `_log_image` crashed outside Robot (unguarded `${PABOTQUEUEINDEX}` lookup), that `..jpg` was accepted as a format, and test gaps: `href`, the `${LOG FILE}` = `NONE` fallback, the pabot scenario, outlines on both halves, and two rectangle tests. All fixed; the pabot scenario is now an automated test (`utest/test_pabot_links.py`, `robotframework-pabot` added to the dev group). The changelog now also lists the take_screenshots/label changes and the `check_for_differences` return type.

## Risks / Trade-offs

- [A suite that sets `screenshot_format=gif` or `bmp` now fails at import] → The changelog notes this. The error names the argument and the accepted values.
- [Rectangles change shape compared with 0.2.0] → Only the visual evidence changes, not the pass/fail result. The Robot acceptance suite still passes unchanged.
- [Anti-aliasing noise can produce many small rectangles] → The minimum-area filter drops them when larger regions exist. Tolerance-aware rectangles come with `add-pixel-tolerance-options`, which passes its intensity threshold to the same helper.
- [Without a fast path the colour diff is computed even for identical images] → The cost is one `absdiff` of the image size. `replace-scikit-image-with-opencv-ssim` adds the `np.array_equal` short-circuit before this.

## Migration Plan

Ships in 0.3.0 with no data migration. Old screenshot folders aren't touched. To roll back, revert the commit.
