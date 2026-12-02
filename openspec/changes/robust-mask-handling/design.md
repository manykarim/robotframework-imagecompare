# Design

## Context

Today mask handling lives in `ImageCompare/CompareImage.py`:

- `identify_placeholders()` reads the file with `json.load`, or the `mask` with `json.loads`. Because the branches are `if/elif` and the `except` only prints, a dict/list mask or a missing file leaves `placeholders` unbound (D6, D8). `mask` is ignored whenever `placeholder_file` is given.
- An area mask with `page` other than `'all'` does `self.opencv_images[page-1]`, so `"page": "1"` raises a `TypeError` (D7) and `page: 2` raises an `IndexError`.
- An unknown `type` falls through both branches, so the mask is skipped silently. An unknown `location` leaves `placeholder_coordinates` unbound (D9).
- Unit conversion truncates each value (`int(x*constant)`), using `self.DPI`, which `load_image_into_array` always sets to 72.
- `get_image_with_placeholders()` assigns `images_with_placeholders = self.opencv_images` and draws into it, which mutates the loaded image (D19). It draws `cv2.rectangle(..., (255, 0, 0), -1)` (blue in BGR) from `(x-5, y-5)` to `(x+w+5, y+h+5)`.
- The reference image's masks are copied to the candidate (`candidate.placeholders = reference.placeholders`), so both images get the same rectangles.

The prototype `docs/proposal/prototype/ImageCompare/masks.py` (127 lines) implements the target behaviour with two pure functions: `load_masks(placeholder_file, mask)` and `resolve(masks, width, height, dpi)`.

## Goals / Non-Goals

**Goals:**
- One pure, unit-testable module that turns user input into pixel rectangles.
- Same pixels masked as 0.2.0 for every mask that worked in 0.2.0, except for sub-pixel rounding of physical units (see Risks).
- The mask format and error behaviour match DocTest, and are stricter where DocTest is silent (§8 of the solution proposal).

**Non-Goals:**
- DocTest's `pattern`, `line_pattern` and `word_pattern` masks: they need OCR, which this library doesn't do (§4.3).
- Multi-page documents. `page` is parsed and validated, but only page 1 exists.
- Choosing the DPI. `typed-library-arguments` provides the effective DPI; this change only uses it.

## Decisions

1. **New module `ImageCompare/masks.py` with `load_masks()` and `resolve()`.** Parsing (input forms → list of dicts) is separate from resolution (dicts + image size + DPI → pixel rects). *Why:* both can be unit-tested without images, and `CompareImage` loses its mask state. *Alternative:* patch `identify_placeholders()` in place. Rejected because the `if/elif` + bare-`except` structure is the cause of D6/D8.

2. **Input detection order for `mask`:** dict/list → used as is; string → `json.loads`; on `JSONDecodeError` → shorthand parser (`location:percent` separated by `;`); otherwise a `ValueError` that quotes the string and gives an example. `placeholder_file`: dict/list → used as is (DocTest compatibility); otherwise it must be an existing file, read as UTF-8 JSON. Results from both are concatenated.

3. **Validation raises `ValueError`.** Robot shows `ValueError: <message>` as the keyword failure. The message always includes the offending mask dict or file path. Validation happens before any comparison, so an invalid mask never produces a pass. *Alternative:* `AssertionError`. Rejected because a bad mask is a usage error, not a visual difference, and `Run Keyword And Expect Error    The compared images are different.` should not match it.

4. **Page handling.** `None`/`"all"` → apply; anything `int()`-convertible → apply only when it equals 1; anything else → `ValueError`. Out-of-range pages are skipped, not errors, so mask files shared with DocTest PDF suites keep working.

5. **Units:** `UNITS = {px: None, mm: 25.4, cm: 2.54, pt: 72.0, in: 1.0}`, `factor = dpi / UNITS[unit]`, then `int(round(v * factor))` once per value. Area percent: `int(size * percent / 100)` (truncation kept from 0.2.0). Zero-sized rects are dropped.

6. **Apply on copies, shared constants.** `MASK_MARGIN = 5` and `MASK_COLOR = (255, 0, 0)` become class constants on `ImageCompare`. `_apply_masks(image, rects)` returns `image.copy()` with filled rectangles. Rects are resolved once from the reference image's size and applied to both images, which keeps the 0.2.0 behaviour.

7. **Log resolved masks** with `logger.info("Masked areas (px): ...")` instead of `print('Identified Masks: ...')`, so users can check unit conversions.

8. **Validation before anything else.** `load_masks` ends with `validate(masks)`, which runs the same checks as `resolve` on a 1×1 image, so a mask error is raised before the reference-run branch can copy a file and before any image is loaded. `CompareImage` keeps only loading (no mask state and no `DPI`); `Compare Images` resolves the rectangles from the reference size and applies them with `_apply_masks`.

9. **Signature.** `placeholder_file` and `mask` are typed `str | dict | list | None`, so Robot passes dictionaries and lists through unchanged instead of converting them to strings.

10. **Cross-review (agy, plan mode).** Found that masks for other pages skipped validation, that booleans and fractional values were accepted as `page`, that negative sizes, `bool`/`NaN` numbers and `";"` slipped through, that the singular `coordinate` type was accepted, and that unreadable or non-UTF-8 files raised raw errors; plus missing tests and changelog entries. All fixed in PR #12. The suggestion to type the mask arguments `dict | list | str | None` (so tuples become lists) was not taken: Robot passes dictionaries and lists through unchanged already, and tuples are not a documented input.

## Risks / Trade-offs

- [Rounding instead of truncation changes `mm`/`cm` masks by at most 1 px] → the 5 px margin absorbs it. Documented in the changelog.
- [Typos that used to be ignored now fail the test] → intended (D9). The error names the mask and the valid values.
- [Combining `placeholder_file` and `mask` changes behaviour for suites that passed both] → previously `mask` was ignored silently. The new behaviour is what such a suite most likely intended. Changelog.
- [Area-mask size computed from the reference when the candidate size differs] → a dimension mismatch fails the comparison anyway. `resize_candidate` (separate change) resizes before masks are applied.

## Migration Plan

Part of 0.3.0. Existing JSON mask files need no changes. Rollback: revert to the previous `CompareImage` mask code. No stored data is affected.
