# Changelog

## 0.4.0 (2026-12-02)

First release since 0.2.0. It contains the work planned for 0.3.0 (Python support, OpenCV-only comparison, robustness fixes) and 0.4.0 (DocTest-compatible keywords and options).

### Breaking changes

- Requires Python 3.11 or newer. Python 3.8–3.10 have reached end of life; their users keep getting 0.2.x from pip.
- scikit-image and imutils are no longer installed with ImageCompare. Install them yourself if your own code imported `skimage` or `imutils` only because ImageCompare pulled them in.
- Images with transparency are composited onto white before comparing. Comparisons involving transparent pixels can therefore get a different score than in 0.2.0, which compared whatever colour happened to be stored under those pixels. Check references with transparent areas once. Opaque images, including fully opaque PNGs with an alpha channel, give the same pixels and scores as before.
- `DPI` is now honoured when converting `mm` and `cm` mask units to pixels. 0.2.0 ignored it and always used 72 DPI, which stays the default: suites that pass `DPI=` together with `mm`/`cm` masks get different mask sizes; omit `DPI` to keep the old sizes.
- Import arguments are converted by Robot Framework: `show_diff=False` and `take_screenshots=False` are now false (0.2.0 treated any non-empty string as true), and `threshold=0.05` given in the import is used instead of crashing every comparison.
- Invalid masks fail the keyword with an error naming the mask: an unknown `type`, `location` or `unit`, a `percent` outside 0–100, missing coordinates, an invalid `page`, a missing or invalid placeholder file, or an unparseable mask string. 0.2.0 compared without the mask or crashed with an unrelated error.
- When both `placeholder_file` and `mask` are given, both are applied (0.2.0 ignored `mask`).
- `mm`/`cm` mask coordinates are rounded once after conversion instead of truncated, so they can move by up to 1 px; the 5 px margin around masks absorbs that.
- Masks of zero width or height (e.g. `percent: 0`) are left out; 0.2.0 still filled their 5 px margin. Negative sizes fail.
- Placeholder files are read as UTF-8 (0.2.0 used the system encoding).
- Only `"type": "coordinates"` and `"type": "area"` are accepted.
- `${REFERENCE_RUN}` follows Robot Framework's truth rules: `--variable REFERENCE_RUN:False` (or `no`, `off`, `0`) no longer overwrites references and passes; differences now fail as in a normal run.
- In a reference run an existing reference is compared first and replaced only when the comparison would fail. Identical references are no longer rewritten.
- Without a reference run, a missing reference fails with a message that explains how to create it. The documentation claimed it would pass; it never did.
- `screenshot_format` accepts only `jpg`, `jpeg` (saved as `jpg`) and `png`; other values fail the import. 0.2.0 meant to fall back to `jpg` but wrote whatever was given.
- The difference rectangles in failure screenshots come from the per-pixel colour difference instead of a threshold of the SSIM map, so they are tighter and also mark tiny changes. The undocumented `EXTENSION` environment variable is gone. Pass/fail results are unchanged.
- `Compare Images` also fails on colour changes that keep the brightness (e.g. a red status badge turning a green of the same brightness), which the grayscale difference score can't see. Such comparisons passed before. Use `check_color=False` to compare brightness only. JPEG re-encodes and anti-aliasing noise are not reported as colour changes.

### New features

- New setter keywords with DocTest `VisualTest` names: `Set Threshold`, `Set Take Screenshots`, `Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots` and `Set Screenshot Dir`. Values last until the end of the current test.
- New `Compare Images` arguments from DocTest: `max_diff_pixels` and `max_diff_ratio` (pixel budgets that let a comparison pass when few pixels differ), `pixel_intensity_threshold` (default 20) and `ignore_antialiasing`. Defaults are unchanged and strict; the keyword docs show measured trade-offs.
- New `Compare Images` arguments from DocTest: `resize_candidate` (scale a candidate of a different size to the reference size), `blur` (smooth before the difference score) and `block_based_ssim` with `block_size` (also check every block, so a small local change is not averaged away; blocks with inverted structure always fail the block check).
- New `Compare Images` argument `move_tolerance` (DocTest name): a failing comparison passes if every changed area only moved by at most that many pixels. Unlike DocTest, an area that changed in place (fill, border, colour) is never accepted as moved; only template matching is used (no ORB/SIFT).
- New import argument `embed_screenshots`: embeds screenshots in `log.html` as base64 images instead of writing files.
- For Python code that uses the library class directly: the `SCREENSHOT_DIRECTORY` attribute is replaced by `screenshot_dir` (a `Path`).
- New keyword `Image Should Contain Template` (DocTest name and arguments, template matching only): finds a template image in a larger image, optionally cropped with `tpl_crop_x1`..`tpl_crop_y2`, and returns `pt1`, `pt2` and `confidence`. Exact matches pass on OpenCV 4 and 5.
- New import argument `screenshot_dir`: the folder for screenshot files, relative to the log folder (default `screenshots`) or absolute.

### Changes and fixes

- Every comparison logs one line with the outcome, difference score, threshold, number of changed pixels and elapsed time.
- Images with different sizes are logged as one side-by-side image, padded to the same height.
- Screenshots are shown at most 50% wide and never upscaled, are written correctly to non-ASCII output paths, and a screenshot that can't be written is reported as a warning instead of breaking the comparison.
- Screenshot links work under pabot when it runs with `--artifacts jpg,png --artifactsinsubfolders`; 0.2.0 links could not be rewritten by pabot.
- With `show_diff`, the logged difference image is the per-pixel colour difference.
- With `take_screenshots`, a failing comparison logs the outlined side-by-side image instead of an additional plain one; side-by-side images are labelled "Expected Result (Reference)" and "Actual Result (Candidate)".
- For Python code that calls `check_for_differences`: it returns a dictionary (`similar`, `score`, `threshold`, `changed_pixels`, `summary`) instead of the score.
- New `reference_run` import argument and `Set Reference Run` keyword to switch reference runs on or off regardless of `${REFERENCE_RUN}`.
- A reference run creates missing parent directories of new references, and reports every created or replaced reference as a warning.
- A missing, empty or unreadable candidate, or an invalid mask, fails a reference run instead of being saved as the new reference.
- When both files are missing, the error names the candidate (checked first).
- `mask` accepts a JSON string, a dictionary, a list of dictionaries, or the shorthand `top:10;bottom:10`; `placeholder_file` also accepts mask data. 0.2.0 crashed on anything but a JSON string.
- A mask `page` may be a number, a numeric string (as in the README example, which crashed in 0.2.0) or `all`; masks for other pages than 1 are skipped.
- Masks are drawn on copies of the loaded images, and the masked areas are logged in pixels.
- `Compare Images` accepts `threshold` and `DPI` for a single call; they don't change later calls.
- `threshold` must be between 0.0 and 1.0, and `DPI` a positive whole number; other values fail with an error naming the argument.
- Unknown import or `Compare Images` arguments (e.g. a misspelled `placeholderfile=`) are reported as warnings instead of being ignored silently.
- Coordinates masks also accept the units `pt` and `in`.
- For Python code that uses `CompareImage` directly: it only loads images now; masks are handled by `ImageCompare.masks` and applied by the library.
- For Python code that uses the library class directly: the `DPI` class attribute is now `DEFAULT_DPI`, the instance attribute `dpi`, and `check_for_differences` takes the threshold as an argument.
- Files are read so that any path Python can open works, including paths with non-ASCII characters on Windows (`C:\Users\Müller\…`), which 0.2.0 reported as corrupt files.
- A file that exists but can't be decoded (empty, truncated, not an image) fails with `No image could be read from <path>. Is the file corrupt or not an image?`.
- The similarity analysis runs on OpenCV and NumPy only. Difference scores equal those of 0.2.0 (within 1e-9), so existing `threshold` values keep their meaning.
- Images that are pixel-identical after masking pass immediately with a score of 0 (an identical A4 page at 200 dpi: about 450 ms → 55 ms).
- Differing images smaller than 11×11 pixels fail with a message naming the minimum size instead of an internal error.
- Messages go to the Robot Framework log instead of the console; screenshot links are logged as HTML.
- Python 3.15 is supported. Runtime dependencies are now only `opencv-python-headless`, `numpy` and `robotframework`, all installed from binary wheels.
- Keyword documentation is published from CI to https://manykarim.github.io/robotframework-imagecompare/imagecompare.html.
- Removed the PDF and barcode claims from the documentation; ImageCompare compares image files only.
