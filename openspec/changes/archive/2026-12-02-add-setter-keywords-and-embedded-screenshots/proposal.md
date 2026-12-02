# Proposal

## Why

ImageCompare's settings can only be chosen once, at `Library` import. A suite that needs a looser threshold or screenshots for one test has to import the library a second time under an alias. Screenshots are always separate files in a fixed `screenshots/` folder, so a `log.html` copied from a CI job shows broken images unless the folder is copied with it. DocTest `VisualTest` solved both with setter keywords and with the `embed_screenshots`/`screenshot_dir` options (solution proposal §4.1, §7.1). Matching its names lets users switch between the two libraries by changing one `Library` line.

## What Changes

- New import argument `embed_screenshots` (bool, default `False`). When enabled, screenshots are embedded into `log.html` as base64 data URIs and no screenshot files are written.
- New import argument `screenshot_dir` (default `screenshots`). Sets the folder that screenshot files are written to: relative paths resolve against the log directory, absolute paths are used as given.
- New setter keywords, named as in DocTest `VisualTest`:
  - `Set Threshold`
  - `Set Take Screenshots`
  - `Set Show Diff`
  - `Set Screenshot Format`
  - `Set Embed Screenshots`
  - `Set Screenshot Dir`

  Each validates its value like the matching import argument.
- The library scope stays `TEST`. Setter values last until the end of the current test, and the next test starts from the import values. This is documented in the keyword docs, as DocTest does.
- `Set Reference Run` is not part of this change. It comes with `fix-reference-run-semantics`.

## Capabilities

### New Capabilities
- `library-configuration`: Adds requirements for the setter keywords and their per-test lifetime. The import/per-call typing requirements come from `typed-library-arguments`.
- `comparison-logging`: Adds requirements for embedding screenshots and for the configurable screenshot directory. The base logging behaviour comes from `fix-screenshot-logging`.

### Modified Capabilities

## Impact

- Code: `ImageCompare/imagecompare.py`:
  - two new `__init__` arguments;
  - six `@keyword` setters;
  - `_log_image` gains an embedding branch and the directory setting;
  - the module docstring and README gain an "Embedded screenshots" section.
- API: six new keywords and two new import arguments, all additive. The keyword-signature snapshot (`utest/keyword_signatures.json`, from `modernize-packaging-and-ci`) is updated.
- Depends on:
  - `typed-library-arguments`: typed import arguments and the shared `_threshold` validator;
  - `fix-screenshot-logging`: the single `_log_image` write path and the `_format` validator.
- Log size: with embedding enabled, `log.html` grows by roughly 1.37× the encoded size of each screenshot.
