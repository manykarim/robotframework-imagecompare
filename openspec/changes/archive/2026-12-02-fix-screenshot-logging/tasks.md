# Tasks

## 1. Screenshot format validation (D10)

- [x] 1.1 Add a `_format` helper (lower-case, strip a leading dot, `jpeg` → `jpg`, accept only `jpg`/`png`, otherwise `ValueError` naming `screenshot_format` and the value) and use it in `__init__`. Verify with pytest unit tests in `utest/test_screenshot_logging.py` for `jpg`, `JPEG`, `.png` and `gif`.
- [x] 1.2 Add Robot test `Invalid screenshot format is rejected` to `atest/` (`Import Library    ImageCompare    screenshot_format=gif` expecting `*screenshot_format*`, as E17). Verify that `invoke atests` passes.

## 2. Screenshot write path (D11, D16, unicode)

- [x] 2.1 Replace `add_screenshot_to_log` with a `_log_image(image, suffix)` helper:
  - build the name once (pabot prefix + `uuid4` + suffix + extension) and use it for both the file and the link;
  - encode with `cv2.imencode` (JPEG quality 70) and write with `tofile`;
  - log through `logger.info(html=True)` with `max-width:50%; height:auto`.

  Verify with unit tests that monkeypatch `BuiltIn().get_variable_value` with and without `${PABOTQUEUEINDEX}`: the link path equals the written file's path relative to the output dir.
- [x] 2.2 Add a unit test that writes a screenshot into a `tmp_path` subdirectory named `Ergebnisse_äöü_日本` and reads it back with `cv2.imdecode(np.fromfile(...))`. Verify that it passes on Windows and Linux.
- [x] 2.3 Make `_log_image` emit the HTML link only after a successful write; on an `imencode` failure or `OSError`, log a warning naming the path. Verify with a unit test that points the writer at a path under an existing file: warning logged, no link, keyword result unchanged.
- [x] 2.4 Add a unit test asserting that the logged HTML contains `max-width:50%` and no `width:50%` without the `max-` prefix.
- [x] 2.5 Replace every `print()` in `imagecompare.py` with `robot.api.logger` calls. Verify that `grep -n "print(" ImageCompare/` returns nothing.

## 3. Difference rectangles and side-by-side images

- [x] 3.1 Add an inlined `grab_contours`, `diff_rectangles(diff, intensity_threshold=0, min_area=100)` with the small-region fallback, and `highlight`, following `docs/proposal/prototype/ImageCompare/diff.py`. Verify with unit tests: a 40×40 change gives one rectangle covering it; a lone 3×3 change still gives one rectangle; identical images give none.
- [x] 3.2 Add `concatenate_safely` (grayscale → BGR, pad the shorter image with (240, 240, 240)). Verify with unit tests for 450×450 + 300×200 (result 450×750) and for a grayscale + BGR pair.
- [x] 3.3 Rework the failure path in `check_for_differences`/`compare_images`:
  - compute the colour diff and rectangles from it;
  - log a side-by-side with rectangles and labels, and the blended image;
  - log the diff image only when `show_diff` is enabled;
  - log a side-by-side on passing comparisons only when `take_screenshots` is enabled;
  - remove the `EXTENSION` env var and the Otsu/SSIM-map rectangle code.

  Verify that `atest/Compare.robot` still passes 4/4.
- [x] 3.4 Change the dimension-mismatch path to log one padded side-by-side and keep the message `The compared images have different dimensions:`. Verify with a Robot test comparing `Beach_left.jpg` against a generated cropped image (as E12) and checking that the log contains exactly one screenshot for that keyword.

## 4. Diagnostic summary

- [x] 4.1 Have the comparison return a result dict (`similar`, `score`, `threshold`, `changed_pixels`, `summary`), and have `Compare Images` log one INFO line with the summary and the elapsed time. Verify with a unit test that captures `logger.info` for a failing Beach_left/Beach_right comparison and asserts that the score, `threshold 0.0` and a pixel count are present.
- [x] 4.2 Document the logging behaviour in the `Compare Images` keyword docstring:
  - what is logged on pass and on fail;
  - `show_diff`;
  - `take_screenshots`;
  - accepted formats;
  - the screenshot folder location;
  - pabot naming.

  Remove the `EXTENSION` mention if any. Verify that `invoke libdoc` generates `docs/imagecompare.html` without warnings and shows the new text.

## 5. Integration check

- [x] 5.1 Run `invoke atests` once normally and once under `pabot --processes 2 --artifacts jpg,png --artifactsinsubfolders` on `atest/`. Confirm that every screenshot link resolves to an existing file (script: parse `output.xml` for `src=` paths and check `os.path.exists`; `log.html` compresses long messages, so it can't be searched as text).
