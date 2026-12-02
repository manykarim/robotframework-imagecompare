# Tasks

## 1. Loader

- [x] 1.1 Add `ImageCompare/io.py` with `load_image(path, role)` implementing the decode rule from design.md (bytes via `np.fromfile`; JPEG/BMP → `IMREAD_COLOR`; PNG IHDR colour type + `tRNS` scan; other formats `IMREAD_UNCHANGED` with `IMREAD_COLOR` fallback; alpha path with depth conversion and white compositing; empty/`None` → "No image could be read from <path>…"); verify `pytest utest/test_io.py -k load` passes
- [x] 1.2 Add parity tests with generated fixtures (8-bit RGB, gray, 16-bit RGB and gray PNGs, fully opaque RGBA PNG, JPEG with EXIF orientation 6 via an inserted APP1 segment, palette PNG with `tRNS`) asserting `load_image` equals `cv2.imread(path)` for every opaque case; verify they pass on OpenCV 4.x and 5.x in CI (PR #10: `utest/test_io.py` 25 passed on OpenCV 4.14.0 and 5.1.0)
- [x] 1.3 Add alpha tests (different colours under α = 0 compare equal; 50% black → 127/128; opaque 16-bit RGBA equals `cv2.imread(path)` exactly, which requires `>> 8` rather than `convertTo(1/256)` (measured: 3,572 of 4,096 pixels differ with `convertTo`); a gray PNG with `tRNS` decodes via the `IMREAD_COLOR` fallback) and error tests (missing, 0-byte, text file named `.jpg`, directory path); verify `pytest utest/test_io.py` passes
- [x] 1.4 Add a unicode-path test that reads and compares images stored under `tmp_path / "Bestätigung ✓"`; verify it passes on the Windows CI leg and fails there when `load_image` is swapped for `cv2.imread` (check once locally or in a throwaway CI run) (passed on the PR #10 Windows leg; locally the test fails with `cv2.imread` swapped in)

## 2. Use the loader in the library

- [x] 2.1 Replace `cv2.imread` in `CompareImage.load_image_into_array` with `io.load_image(path, role)`, passing the role from `compare_images` so error messages say "reference" or "candidate"; keep the existing `The reference file does not exist:` / `The candidate file does not exist:` checks; verify `robot atest` passes 4/4 and the difference scores of the atest pairs are unchanged (compare with the golden values from `replace-scikit-image-with-opencv-ssim`, or with 0.2.0 output if that change has not landed yet)
- [x] 2.2 Add Robot acceptance tests in `atest/Loading.robot` for a missing candidate, an empty candidate file and a transparent-pixel pair (fixtures generated in a suite setup by a small Python keyword library under `atest/resources/`); verify the expected error messages and the pass

## 3. Documentation

- [x] 3.1 Document in the `Compare Images` keyword docs (and regenerate the README with `invoke readme`) that transparent pixels are composited on white, that gray/16-bit images are converted to 8-bit colour, and that only the first page/frame of multi-page files is compared; verify the README test from `modernize-packaging-and-ci` passes
- [x] 3.2 Add a changelog entry for the transparency behaviour change; verify it lists the affected case (references with transparent areas) and the unaffected case (opaque images)
