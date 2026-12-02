# Tasks

## 1. Mask parsing

- [ ] 1.1 Create `ImageCompare/masks.py` with `load_masks(placeholder_file, mask)` handling JSON string, dict, list, shorthand and file path (dict/list accepted for `placeholder_file`), concatenating both sources; verify with pytest `utest/test_masks.py` cases for each input form, both sources combined, and `None`/empty input
- [ ] 1.2 Raise `ValueError` for a missing file, invalid JSON in a file, non-object entries and strings that are neither JSON nor shorthand, each message naming the input; verify with pytest cases asserting the message text

## 2. Mask resolution

- [ ] 2.1 Implement `resolve(masks, width, height, dpi)` for area masks (top/bottom/left/right, default 10%, 0–100 check) and coordinates masks (px/mm/cm/pt/in, rounded once); verify with pytest: 450 px top 10% → height 45; 25.4 mm @ 200 DPI → 200 px; 1 pt @ 72 DPI → 1 px; percent 150 → `ValueError`
- [ ] 2.2 Implement page handling (`all`/None/1/"1" applied, other ints skipped, non-numeric → `ValueError`) and unknown `type`/`location`/`unit` and missing-key errors; verify with pytest cases for each, including `"page": "1"` from the README

## 3. Integrate into Compare Images

- [ ] 3.1 Replace `identify_placeholders`/`get_image_with_placeholders` in `CompareImage.py` with calls to `masks.load_masks` + `masks.resolve` (reference size, effective DPI) and an `_apply_masks` that draws on copies with `MASK_MARGIN = 5` and `MASK_COLOR = (255, 0, 0)`; verify `atest/Compare.robot` "with mask" still passes and a pytest test asserts the loaded image array is unchanged after masking
- [ ] 3.2 Accept dict/list values for `placeholder_file` and `mask` in the keyword signature; verify E04, E05 and E06 pass in a new `atest/Masks.robot`
- [ ] 3.3 Make sure mask validation runs before any comparison or reference-run promotion; verify E07 and E08 pass (expected errors `*Placeholder file does not exist*` and `*Unsupported mask type*`)
- [ ] 3.4 Log resolved rectangles with `logger.info` instead of `print`; verify the message `Masked areas (px):` appears in `log.html` for a masked run
- [ ] 3.5 Add margin tests: a difference fully inside a mask passes, a difference 6 px outside it fails; verify both in `atest/Masks.robot` with generated fixtures

## 4. Documentation

- [ ] 4.1 Rewrite the mask section of the library docstring/README: input forms, shorthand, `page` rules, units and DPI, the 5 px margin, validation errors, DocTest compatibility; fix the README example so it runs; verify the README example is copied into `atest/Masks.robot` and passes
- [ ] 4.2 Add changelog entries for D6–D9/D19 including the stricter validation, the combined file+mask behaviour and the rounding change; verify the entries exist in `CHANGELOG.md`
