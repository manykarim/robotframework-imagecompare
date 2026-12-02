# Proposal

## Why

The screenshots and log messages from `Compare Images` are how a user works out why a comparison failed, and today several of them are wrong or missing (solution proposal §3, §5.3):

- **D10**: The `screenshot_format` check compares where it should assign (`self.screenshot_format == 'jpg'`), so `gif` or a typo is written as given. E17 fails.
- **D11**: Under pabot the link in `log.html` gets a `{PABOTQUEUEINDEX}-` prefix but the file on disk doesn't, and the link uses single quotes, which pabot's `--artifacts` relinking ignores, so every screenshot link in the merged log is broken.
- **D16**: Screenshots are shown with `width:50%`, so small images are scaled up.
- On a dimension mismatch, two separate screenshots are logged and there is no side-by-side view. `np.concatenate` can't join images of different heights.
- Difference rectangles come from Otsu thresholding of the SSIM map, so they are fuzzy, need an undocumented `EXTENSION` env var (D18), and can't show a tiny change.
- Results go through `print()`. The score, threshold and number of changed pixels are never logged, so a failure can only be diagnosed by re-running locally.

## What Changes

- Validate `screenshot_format` at import: accept `jpg`, `png` and `jpeg` (as an alias of `jpg`, case-insensitive). Reject anything else with an error that names `screenshot_format`. **BREAKING** for suites that pass an unsupported format; today it is written as given.
- Use one file name, with the pabot prefix if any, both for the file on disk and for the link in the log.
- Show logged screenshots with `max-width:50%; height:auto`, so they are never upscaled.
- Log a padded side-by-side image of reference and candidate even when their dimensions differ. The failure message `The compared images have different dimensions:` stays.
- Compute difference rectangles from the per-pixel absolute colour difference, with a minimum-area filter. When every changed region is below that area, fall back to the unfiltered regions so a tiny change is still highlighted. Remove the `EXTENSION` env var.
- Log, through `robot.api.logger` and for every comparison, the difference score, the threshold in effect, the outcome and the number of changed pixels. Remove all `print()` calls.
- Write screenshot files in a way that works with non-ASCII output paths on Windows.

## Capabilities

### New Capabilities
- `comparison-logging`: What `Compare Images` writes to the Robot Framework log: the screenshot format, files and links, the side-by-side, blended and difference images, the highlighted difference regions and the diagnostic summary of each comparison.

### Modified Capabilities

## Impact

- Code: `ImageCompare/imagecompare.py` (`add_screenshot_to_log`, `get_images_with_highlighted_differences`, `check_for_differences`, `__init__`); new helpers for rectangles and safe concatenation (see `docs/proposal/prototype/ImageCompare/diff.py`).
- Tests: new unit tests and Robot tests for formats, pabot naming, rectangles and padding.
- Related changes:
  - `add-setter-keywords-and-embedded-screenshots` builds on the logging path defined here: configurable `screenshot_dir`, base64 embedding and format setters.
  - `typed-library-arguments` owns argument typing. This change only adds the format validation.
  - `robust-image-loading` owns unicode-safe reading. This change covers writing.
- No new dependencies.
