# Tasks

## 1. OpenCV SSIM module

- [x] 1.1 Add `ImageCompare/ssim.py` (`structural_similarity(a, b) -> (mean, map)`, float64, 11×11 Gaussian σ = 1.5, `BORDER_REFLECT`, sample covariance, border-cropped mean, `ValueError` for shape mismatch or images under 11×11); verify `pytest utest/test_ssim.py` passes the golden values 0.0183035356 (Beach L/R), 0.0140404655 (Farm L/R) and 0.0301775123 (Beach_left.png / Beach_date.png) within 1e-9
- [x] 1.2 Add an equivalence test against `skimage.metrics.structural_similarity(..., gaussian_weights=True, full=True, data_range=255)` on generated images (random noise, shifted text, a 1654×2339 page) guarded by `pytest.importorskip("skimage")`, and install scikit-image in the CI `opencv` job for that step; verify the score and the map both match within 1e-9 on OpenCV 4.x and 5.x (measured: ≤ 4.4e-14 / 1.4e-11). PR #9 CI: the opencv jobs ran all 26 unit tests with scikit-image installed, no skips, on OpenCV 4.14.0 and 5.1.0. Don't hard-code a golden score for generated `cv2.putText` pages: their pixels differ between OpenCV majors (A4: 0.0010241 on 5.1 vs 0.0011400 on 4.14)

## 2. Comparison pipeline

- [x] 2.1 Add a `utest/conftest.py` fixture that monkeypatches `BuiltIn.get_variable_value` (log dir to `tmp_path`, `${REFERENCE_RUN}` unset) so `compare_images` runs outside Robot; verify a smoke test calling `ImageCompare().compare_images(a, a)` passes
- [x] 2.2 Replace the scikit-image call in `check_for_differences` with `ssim.structural_similarity`, compute `score = 1 - mean`, keep `score > threshold` → `The compared images are different.`; verify `utest/test_compare.py` covers pass at threshold 0.02 and fail at 0 for Beach L/R, and `robot atest` passes 4/4
- [x] 2.3 Add the `np.array_equal` fast path after masking and the dimension check (score 0, no highlight/diff images, side-by-side still logged when `take_screenshots` is on); verify with unit tests that count logged images, and that an identical A4 pair takes ≤ 25% of the 0.2.0 time with the benchmark script `docs/proposal/experiments/benchmark.py` from branch `claude/imagecompare-doctestlibrary-sync-ig1rtj` (Windows 11, Python 3.11: identical A4 453.7 → 55.3 ms, 12%)
- [x] 2.4 Turn the too-small case into `AssertionError` naming the 11×11 minimum, raised after the fast path; verify unit tests for identical 8×8 (pass) and different 8×8 (clear failure) images
- [x] 2.5 Keep the dimension-mismatch message `The compared images have different dimensions:\nreference:…\ncandidate:…`; verify a unit test with `Beach_left.jpg` vs a generated 210×200 crop asserts the message prefix and both shapes

## 3. Remove imutils and dead code

- [x] 3.1 Inline `grab_contours` (handles 2- and 3-tuple `findContours` results) and drop `import imutils`; verify the highlight path still logs rectangles for Beach L/R and a unit test covers both tuple shapes
- [x] 3.2 Remove the thread pools, the page-count branch, the per-image `TemporaryDirectory`, `EAST_CONFIDENCE` and every unused import in both modules (`skimage.*`, `decimal *`, `imutils.non_max_suppression`, and whatever else ruff F401 reports, e.g. `re`, `math`); verify `ruff check .` passes after deleting the temporary `per-file-ignores` added by `modernize-packaging-and-ci`
- [x] 3.3 Replace every `print()` with `robot.api.logger` (`info` for results and timing, `debug` for object creation, `info(..., html=True)` for screenshot links) keeping the message texts; verify `grep -n "print(" ImageCompare/` finds nothing and `robot atest` log.html shows the screenshot links as images

## 4. Dependencies and CI

- [x] 4.1 Remove `scikit-image` (both entries, including the Python 3.15 pre-release marker) and `imutils` from `[project] dependencies`, run `uv lock`, and remove the `--no-binary imutils` exception from the CI `wheels-only` job; verify `uv lock --check` passes and the job passes with plain `uv pip install --only-binary :all: dist/*.whl` (PR #9 CI: wheels-only installed 4 packages and passed 4/4 atests on Linux, Windows and macOS 3.15)
- [x] 4.2 Add `utest/test_dependencies.py` asserting that `importlib.metadata.requires("robotframework-imagecompare")` lists only opencv-python-headless, numpy and robotframework; verify it passes on the installed package in CI (PR #9 CI: passed in every test job)
- [x] 4.3 Update the keyword-signature snapshot only if a signature changed (expected: none); verify `invoke signature` passes without `--update`

## 5. Integration check

- [x] 5.1 In a fresh Python 3.13 venv without scikit-image, install the package and run `robot atest` and that benchmark script (`benchmark.py legacy <repo> <fixtures>`) against it; verify 4/4 acceptance tests pass, `pip list` shows only the four expected distributions besides pip, and the timings are in line with E5 (identical A4 ≈ 74 ms, different A4 ≈ 576 ms on the reference machine) (Windows 11, Python 3.13, OpenCV 5.1: 4/4 pass from site-packages; installed distributions: numpy, opencv-python-headless, robotframework, robotframework-imagecompare; identical A4 56.3 ms, different A4 351.1 ms)
