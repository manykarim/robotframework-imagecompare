# Tasks

## 1. Colour-only pixel detection

- [x] 1.1 Add a `color_only_pixels(reference, candidate, delta_c=20.0, gray_tolerance=20.0, kernel=7)` helper next to the comparison helpers (Lab a\*/b\* difference, 7×7 box blur on the signed difference, ΔC norm, blurred gray difference). Port it from the prototype `diff.py`; verify the module imports and the function returns an `int`.
- [x] 1.2 Add unit tests in `utest/test_color_guard.py` with generated fixtures: a red vs. green (gray 76) 200×100 rectangle gives > 20,000 px, red vs. green "OK" text gives > 0 px, identical images give 0 px. Verify with `pytest utest/test_color_guard.py`.
- [x] 1.3 Add noise tests to the same file: `atest/testdata/Beach_left.jpg`, `Farm_left.jpg` and `Beach_left.png`, each re-encoded with `cv2.imencode` at JPEG quality 95/85/70, give 0 colour-only px. Verify with `pytest`.

## 2. Wire the check into `Compare Images`

- [x] 2.1 Add `check_color: bool = True` to `compare_images`, typed so Robot converts `False`/`True` strings. Verify a unit test that calls the keyword with the string `"False"` skips the check. (The string conversion is Robot's, so it is verified by the acceptance test `Colour Check Can Be Disabled`, which passes `check_color=False` as a string; the unit test passes `False`.)
- [x] 2.2 Run the check after SSIM (and block SSIM) when they pass; fail when `colour_only / total > threshold`; append `"<n> pixels changed colour without changing brightness"` to the logged summary. Verify with unit tests: red/green fails at `threshold=0`, passes with `check_color=False`, and a JPEG q70 re-encode passes at `threshold=0.05`.
- [x] 2.3 Confirm the identical-image fast path skips the colour check, and masked areas never count (both masked images are filled the same way). Verify with a unit test: a red/green pair with the rectangle fully masked passes.

## 3. Acceptance tests and docs

- [x] 3.1 Add Robot acceptance tests in `atest/` (fixtures generated in suite setup, or committed as small PNGs): `Colour Only Change Is Detected` expects `The compared images are different.`, and `Colour Check Can Be Disabled` passes with `check_color=False`. Verify with `robot atest/`, and confirm the existing `atest/Compare.robot` still passes.
- [x] 3.2 Document `check_color` in the `Compare Images` docstring: what it detects, the 7×7 dilution limit, its interaction with `threshold`, and how to opt out. Regenerate the README/libdoc via `tasks.py`; verify the generated keyword docs show the argument.
- [x] 3.3 Add a changelog entry marking the default-on colour check as a behaviour change, with `check_color=False` as the mitigation. Verify the entry is present in the 0.4.0 section.
