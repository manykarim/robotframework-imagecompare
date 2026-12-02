# Design

## Context

- `CompareImage.load_image_into_array` checks `os.path.isfile`, then calls `cv2.imread(path)` (default `IMREAD_COLOR`), and raises `No OpenCV Image could be created for file … Maybe the file is corrupt?` when it returns `None`. `IMREAD_COLOR` drops alpha, converts gray to BGR, scales 16-bit to 8-bit and applies EXIF orientation.
- `ImageCompare.compare_images` raises `The reference file does not exist: …` / `The candidate file does not exist: …` before loading. The reference-run branch runs before those checks (and is reworked by `fix-reference-run-semantics`).
- The prototype's `load_image` (branch `claude/imagecompare-doctestlibrary-sync-ig1rtj`, `prototype/ImageCompare/imagecompare.py`) decodes with `IMREAD_UNCHANGED` for every format. That drops EXIF orientation for JPEGs and rounds 16-bit values slightly differently from `imread`, so this design deviates from it on those two points.
- `cv2.imread` uses the C runtime's narrow-character file API on Windows, so non-ASCII paths fail. `np.fromfile` uses Python's file API.

## Goals / Non-Goals

**Goals:**
- Identical pixels to 0.2.0 for every opaque image, so no score changes except where transparency was involved.
- One loader used everywhere an image file is read.

**Non-Goals:**
- Writing log screenshots (unicode-safe writes, failed-write warnings, pabot link names, format, `max-width`, embedding): `fix-screenshot-logging` / `add-setter-keywords-and-embedded-screenshots`.
- Reference-run handling of missing references: `fix-reference-run-semantics`.
- URL inputs and multi-page TIFF (only the first page is compared, as today).

## Decisions

### Decode from bytes, choose the mode by content
1. If the path is not a file → `AssertionError` with the role-specific "does not exist" message (the existing checks in `compare_images` stay and pass the role to the loader).
2. `buf = np.fromfile(path, np.uint8)`; an empty buffer → "no image could be read" error (an empty buffer makes `cv2.imdecode` raise an internal `cv2.error`, not return `None`).
The rule: every image without alpha is decoded with `IMREAD_COLOR`, which gives exactly the 0.2.0 pixels (gray → BGR, 16-bit scaling, EXIF orientation). Only images with alpha take the `IMREAD_UNCHANGED` path. Each file is decoded once, except for rare formats.

3. JPEG (`FF D8`) and BMP (`BM`) → `cv2.imdecode(buf, IMREAD_COLOR)`. JPEG can't carry alpha; 32-bit BMP alpha is ignored, as before.
4. PNG (`89 50 4E 47`) → read the colour type from the IHDR chunk (byte 25) and scan the chunk headers up to the first `IDAT` for `tRNS`. Colour type 4 or 6, or a `tRNS` chunk → alpha path (step 6); otherwise `IMREAD_COLOR`. This is a few dozen bytes of header parsing, with no extra decode.
5. Any other format (WebP, TIFF, JPEG 2000, …) → `IMREAD_UNCHANGED`; 4 channels → alpha path; otherwise decode again with `IMREAD_COLOR`. These formats are rare in screenshot testing, so the second decode is acceptable.
6. Alpha path: `IMREAD_UNCHANGED` (if not already decoded). If the decoded image has fewer than 4 channels, there is no alpha to composite: decode again with `IMREAD_COLOR` (this happens for gray PNGs with a `tRNS` chunk, see the measurements below). Otherwise convert depth to 8-bit (16-bit → `>> 8`, which is the truncation `IMREAD_COLOR` applies, so opaque 16-bit RGBA stays pixel-identical to 0.2.0; float → clip to [0, 1] × 255), and composite on white `out = rgb·α + 255·(1−α)`, rounded half up, in float32.
7. `None` from `imdecode` → `AssertionError("No image could be read from <path>. Is the file corrupt or not an image?")`.

*Measured* in a spike (scratchpad `ic-spikes/` (Windows 11, Python 3.13, OpenCV 5.1.0 and 4.14.0, 2026-12-02), `loading_spike.py`, `loading_spike2.py`); results are identical on both OpenCV versions:
- Non-ASCII directory (`Bestätigung ✓ Müller`): `cv2.imread` returns `None` and `cv2.imwrite` returns `False` without raising or creating the file; `np.fromfile` + `cv2.imdecode` reads the image pixel-identically.
- JPEG stored 300×450 with EXIF orientation 6: `imread`/`imdecode` with `IMREAD_COLOR` both return 450×300 (rotated) and are identical; `IMREAD_UNCHANGED` returns the unrotated 300×450. So `imdecode(IMREAD_COLOR)` keeps the 0.2.0 orientation behaviour.
- 16-bit RGB and gray PNGs: `IMREAD_COLOR` equals `value >> 8` (truncation, e.g. 255 → 0, 32767 → 127), not `round(value / 256)`, which differs on 87% (RGB) and 50% (gray) of random pixels. Opaque 16-bit RGBA: `>> 8` on the `IMREAD_UNCHANGED` data equals `IMREAD_COLOR` exactly, while `convertTo(1/256)` differs on 3,572 of 4,096 pixels. This is why step 6 uses `>> 8`.
- Header detection: RGB → no alpha (3 ch); RGBA, gray+alpha and palette+`tRNS` → alpha, and `IMREAD_UNCHANGED` gives 4 channels; palette without `tRNS` → no alpha (3 ch); RGB+`tRNS` → alpha (4 ch); **gray+`tRNS` → header says alpha, but `IMREAD_UNCHANGED` gives 1 channel**, which is handled by the fallback in step 6.

*Alternatives:* `IMREAD_UNCHANGED` for every format (the prototype) loses EXIF orientation and changes 16-bit rounding, which would change scores for existing references. Always decoding twice (`IMREAD_COLOR` plus `IMREAD_UNCHANGED` to look for alpha) doubles PNG decode time (A4 PNG ~50 ms), which matters next to the 74 ms identical-image path from `replace-scikit-image-with-opencv-ssim`.

### Composite onto white
White is what browsers and image viewers show behind transparent screenshots and logos, and it is what DocTest uses. Compositing is applied identically to both images, so it can't create differences between them. *Alternative:* comparing alpha as a fourth channel would flag differences users can't see.

### Where the code lives
A new `ImageCompare/io.py` holds `load_image(path, role)`, called by `CompareImage.load_image_into_array`. The template keyword reuses it, and `fix-screenshot-logging` may put its writer in the same module.

### Tests (generated fixtures, `utest/test_io.py`)
- Unicode: read images stored under `tmp_path / "Bestätigung ✓"` (fixtures written with `imencode().tofile()`) on every OS; the Windows CI leg is the one that proves the fix (it fails with `cv2.imread`).
- Alpha: BGRA images with different colours under α = 0 compare equal; opaque BGRA equals BGR; 50% black → 127/128.
- Parity: for generated gray, 16-bit RGB, 16-bit gray and 8-bit RGB PNGs, and a JPEG with EXIF orientation 6 (built by inserting a minimal APP1 segment), `load_image` equals `cv2.imread(path)` pixel for pixel (ASCII path).
- Errors: missing, 0-byte, text-as-`.jpg`, directory path.
- Palette and gray PNGs with `tRNS` are written by a small PNG writer in the test (OpenCV can't write them, and Pillow is not a dependency). Extra cases beyond the plan: BMP and lossless WebP parity, a float32 TIFF with alpha, and a truncated PNG.

## Risks / Trade-offs

- [Scores change for images with transparency] → Intended (improvement from §5.3). Changelog entry: references with transparent areas should be checked once; opaque images are unaffected.
- [Images with alpha that also carry an EXIF orientation are no longer rotated] → Very rare (screenshots and logos don't carry orientation). Both images go through the same path, so the comparison stays consistent; documented as a limitation.
- [A PNG with an alpha channel that is fully opaque everywhere takes the alpha path] → Compositing with α = 255 returns the stored RGB unchanged and 16-bit depth is reduced with the same `>> 8` truncation as `IMREAD_COLOR`, so the pixels equal the 0.2.0 result (measured for 8-bit and 16-bit RGBA); covered by the parity test.
- [Gray PNGs with a `tRNS` colour key are compared without their transparency] → As in 0.2.0; OpenCV doesn't expose that alpha. Documented as a limitation.
- [Header parsing misreads an unusual PNG] → A parse failure falls back to the generic path of step 5, which is always correct, only slower.
- [Extra decode for rare formats without alpha] → Only WebP/TIFF/etc.; one more decode of a usually small file.
- [Reading the whole file into memory before decoding] → `imread` does the same internally; no change in peak memory.

## Cross-review (agy, plan mode, after the merge)

This change was merged (PR #10) before the agy review; the review ran afterwards on the merged diff and the current code. No spec scenario of this change was unmet. Fixed in a follow-up PR: an `OSError` while reading becomes an `AssertionError` naming the file; the PNG header scan uses a `memoryview` instead of copying the file; the generic decode path reuses `_decode_with_alpha`; tests for partial alpha on a non-black colour (they fail without the `* alpha` factor), gray+alpha PNG, RGB with a `tRNS` colour key and WebP with alpha; parity tests read their expected pixels with `imdecode`, so they also work on non-ASCII temp paths; the main image-loading spec says the missing-file messages *start with* the given text, since the reference-run change adds a hint. Not changed: tasks.md 2.2 mentions a suite setup where the suite creates its fixtures per test (equivalent).

## Migration Plan

Ships in 0.3.0. No user action except for suites whose references rely on the hidden colour of transparent pixels (changelog note). Rollback: revert the commit.
