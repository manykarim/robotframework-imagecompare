# Proposal

## Why

Masks are the main way to exclude dynamic regions, but today they break or are silently ignored for most inputs. `mask` only accepts a JSON string, so a dict, a list or the `top:10;bottom:10` shorthand raise `UnboundLocalError` (D6, E05, E06). The README's own example (`"page": "1"`) crashes with a `TypeError` (D7, E04). A missing placeholder file raises `UnboundLocalError` (D8, E07). An unknown mask `type` is ignored, so the comparison runs unmasked and may pass or fail for the wrong reason (D9, E08). Masks also mutate the loaded image in place (D19). DocTest's `IgnoreAreaManager` accepts all these inputs, and sharing its format lets users switch between the libraries.

## What Changes

- `mask` accepts a JSON string, a dict, a list of dicts, or the `location:percent` shorthand (`top:10;bottom:10`).
- `placeholder_file` accepts a path to a JSON file, or (as in DocTest) a dict or list. When both `placeholder_file` and `mask` are given, both are applied. Today `mask` is ignored when a file is given.
- `page` may be an int, a numeric string or `"all"`. Masks for pages other than 1 are skipped, because images have one page.
- Coordinates masks support the units `px`, `mm`, `cm`, `pt` and `in`, converted with the effective DPI (see `typed-library-arguments`). Values are rounded once after conversion instead of truncated per value.
- Strict validation: an unknown `type`, `location` or `unit`, an invalid `page`, a `percent` outside 0–100, missing coordinate keys, a missing or invalid placeholder file, or an unparseable mask string raise a `ValueError` that names the offending mask. **BREAKING** (low risk): suites with typos in their masks now fail instead of comparing unmasked or crashing with an unrelated error. Mitigation: the error names the mask; changelog entry.
- Masks are drawn on copies of the images; the loaded images are not modified.
- The 5 px margin around each mask and the blue fill are kept, so existing valid masks give the same results.

## Capabilities

### New Capabilities
- `comparison-masks`: the accepted mask input forms, the shared mask format (area and coordinates), unit conversion, validation errors and how masks are applied to both images before comparison.

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: mask parsing and resolution move out of `ImageCompare/CompareImage.py` (`identify_placeholders`, `get_image_with_placeholders`) into a new module `ImageCompare/masks.py`, modelled on the prototype `docs/proposal/prototype/ImageCompare/masks.py`. `ImageCompare/imagecompare.py` applies the resolved rectangles to copies of both images.
- API: `Compare Images` arguments `placeholder_file` and `mask` accept more types. The JSON format is unchanged and stays compatible with DocTest (§7.4 of the solution proposal).
- Depends on `typed-library-arguments` for the effective DPI. Without it, mask units use 72 DPI as today.
- Tests: E04–E08 become acceptance tests; new unit tests for parsing, validation, unit conversion and non-mutation; `atest/Compare.robot` "with mask" keeps passing.
