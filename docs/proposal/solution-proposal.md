# ImageCompare: improvement proposal, aligned with DocTest

*Analysis date: 2026-12-01. Compared: `robotframework-imagecompare` `main` @ `635e53b` (last change 2023-03-28, version 0.2.0) against `robotframework-doctestlibrary` `main` @ `02a2380` (version 0.36.0).*

ImageCompare was split from DocTest as the slim, image-only library. DocTest's `VisualTest` has kept improving since then: typed arguments, mask handling, reference runs, pixel budgets, anti-aliasing tolerance, movement tolerance, template search, screenshot handling and dependency cleanup. ImageCompare got none of these changes.

This document:

1. lists the defects in ImageCompare today, each one reproduced;
2. maps every DocTest improvement that fits an image-only library, and the ones that don't;
3. proposes changes beyond DocTest, backed by experiments;
4. defines a target API, a compatibility plan and a release roadmap;
5. lists findings that also apply to DocTest.

A working prototype (`docs/proposal/prototype/`, ~690 lines, runtime dependencies are OpenCV, NumPy and Robot Framework only) and every experiment (`docs/proposal/experiments/`, `./run_all.sh`) are in this branch. All numbers below come from those scripts.

---

## 1. Summary

| | Today (0.2.0) | Proposed (prototype) |
|---|---|---|
| Installs on Python 3.12+ | **No**: no published version resolves from wheels | Yes (tested on 3.13) |
| Runtime dependency packages | 12 (incl. scikit-image, scipy, networkx, pillow, imageio, tifffile, imutils) | **3** (opencv-python-headless, numpy, robotframework) |
| site-packages size (fresh venv) | 424 MB | 242 MB |
| Expected-behaviour suite (19 tests) | 4 pass | **19 pass** |
| Original acceptance suite (4 tests) | 4 pass | 4 pass (no behaviour change) |
| SSIM score vs today | n/a | identical (max abs. diff 1.3e-13) |
| Identical images, 450 px / A4@200 dpi | 39.5 ms / 868 ms | **4.5 ms / 74 ms** |
| Differing images, A4@200 dpi | 905 ms | 576 ms |
| Colour-only change (red to green, same brightness) | **passes** (false pass) | fails |

Top recommendations:

1. **Release 0.3.0 now** with the defect fixes (§3), the scikit-image/imutils removal (§5.1) and modern packaging. Without it the library can't be installed on any Python released since October 2023.
2. **Port the DocTest features that fit** (§4): per-call `threshold`, dict/list/shorthand masks, reference-run semantics, `resize_candidate`, `blur`, `block_based_ssim`, pixel budgets, `ignore_antialiasing`, `move_tolerance` (template only), `Image Should Contain Template` (template only), embedded screenshots and setter keywords.
3. **Fix the issues found here that DocTest also has** (§8): colour blind spot, broken screenshot links under pabot, the `<5` OpenCV pin only hiding a template-matching float issue, coordinate masks ignoring `page`, and missing mask files being ignored silently.
4. **Document tolerances honestly** (§6.3): no global tolerance tells a changed price digit apart from anti-aliasing noise. Masks plus a strict default remain the reliable approach.

---

## 2. Method

* Read all of ImageCompare (`imagecompare.py`, `CompareImage.py`, tests, packaging) and the image-relevant parts of DocTest: `VisualTest.py` (4,343 lines), `DocumentRepresentation.py`, `IgnoreAreaManager.py`, `ReferencePromotion.py`, `ResultWriter.py`, `config.py`. Also its unit tests (`test_pixel_tolerance.py`, `test_masks.py`, …), OpenSpec specs (`comparison-correctness`, `comparison-performance`, `template-detection-config`, …) and the git history (103 commits, including *eliminate silent false-PASS paths*, *fix #140/#127/#98*, *dependency hygiene*, *web visual testing*).
* Reproduced every suspected defect with a Robot suite against the real library, not by reading code alone.
* Built a prototype and checked it against the original acceptance tests, a 19-test expected-behaviour suite, a 14-variant browser-rendering matrix (headless Chromium via Playwright) and benchmarks. OpenCV-dependent results were checked on both OpenCV 4.14 and 5.1.

Environment: Linux, Python 3.13.18, NumPy 2.5.5, scikit-image 0.26.0, OpenCV 5.1.0 / 4.14.0, Robot Framework 7.5.1.

---

## 3. Defects in ImageCompare today (all reproduced)

Repro: `experiments/expected_behaviour.robot` (E-ids), plus the snippets noted.

| # | Severity | Defect | Evidence | Fixed in DocTest? |
|---|---|---|---|---|
| D1 | **Critical** | **Not installable on Python ≥ 3.12.** 0.2.0 declares `python = ">=3.8,<3.12"`. 0.1.2 pins `scikit-image <0.20`, `numpy <2` and `imutils` (sdist only), none of which have wheels for current Python. | `pip install robotframework-imagecompare` on 3.13 → `ResolutionImpossible` / `requires a different Python` | Yes (`>=3.11`, no upper cap) |
| D2 | High | **`threshold` import argument crashes.** Robot passes `'0.1'` as a string; `score > '0.1'` raises `UFuncTypeError`. It has never worked from a `Library` import. | E02 | Yes (typed `threshold: float`) |
| D3 | High | **Boolean import arguments use `bool()`**, so `show_diff=False` and `take_screenshots=False` are truthy. | E01 | Yes (typed args, `is_truthy`) |
| D4 | High | **`${REFERENCE_RUN}` uses Python truthiness**, so `REFERENCE_RUN:False` overwrites the reference with the candidate and passes: a false pass that also loses data. | E10 | Yes (`switch_is_on`) |
| D5 | High | **No per-call `threshold`; unknown keyword arguments are dropped silently.** `threshold=0.5` or a typo such as `placeholderfile=` has no effect and gives no warning. | E03 | Per-call threshold yes; unknown kwargs are still swallowed |
| D6 | High | **`mask` only accepts JSON strings.** Dict or list (e.g. `Create Dictionary`) and the `top:10;bottom:10` shorthand raise `UnboundLocalError`. | E05, E06 | Yes (`IgnoreAreaManager`) |
| D7 | High | **The README mask example crashes.** `"page": "1"` (a string) raises `TypeError: unsupported operand type(s) for -: 'str' and 'int'`. | E04 | Yes for area masks (page coerced) |
| D8 | Medium | **Missing or invalid placeholder file** raises `UnboundLocalError` instead of a useful error. | E07 | No: DocTest logs and continues without masks (§8) |
| D9 | Medium | **Unknown mask `type` is ignored silently**, so the comparison runs unmasked. Unknown `location` raises `UnboundLocalError`. | E08 | No: still ignored silently |
| D10 | Medium | **Screenshot format validation does nothing** (`self.screenshot_format == 'jpg'` compares instead of assigning). `gif` etc. are written as given. | E17 | Yes |
| D11 | Medium | **Broken screenshot links under pabot.** The link has a `{PABOTQUEUEINDEX}-` prefix, the file on disk doesn't. | pabot run: link `screenshots/3-<uuid>…`, file `<uuid>…` | **No** (§8) |
| D12 | Medium | **Colour-only changes pass.** SSIM runs on grayscale only, so red to green of equal brightness passes. | E11 | **No** (§8) |
| D13 | Medium | **Reference handling contradicts the docs.** The docstring says a missing reference "will always return passed and save the candidate"; in fact it fails unless `REFERENCE_RUN` is set. With `REFERENCE_RUN` the reference is overwritten even when identical (pointless file churn in git). | E09 | Yes (create if missing, promote only when different) |
| D14 | Low | **`DPI` is accepted but ignored.** `mm`/`cm` masks on images always use 72 DPI, undocumented. | code: `load_image_into_array` sets `self.DPI = 72` | Same 72 DPI for images, but documented |
| D15 | Low | **Docstring advertises unsupported features** (`.pdf` inputs, `contains_barcodes`). | `compare_images` docstring | n/a |
| D16 | Low | **Small screenshots are upscaled** to 50% of the log width. | `style='width:50%'` | Yes (#140, `max-width`) |
| D17 | Low | **No fast path for identical images; a thread pool for one image.** Identical A4 images take 868 ms. | benchmark | Yes (`np.array_equal` short-circuit) |
| D18 | Low | **Dead code and weight:** unused imports (`skimage.io/measure/util/draw`, `imutils.non_max_suppression`, `decimal *`); a `TemporaryDirectory` created per image and never used; `print()` instead of `robot.api.logger`; undocumented `EXTENSION` env var. | code | Yes (imutils inlined, logger) |
| D19 | Low | **Masks mutate the loaded image in place** (`images_with_placeholders = self.opencv_images`). Harmless today, a trap for any refactor. | code | Yes (copies) |
| D20 | Info | **No CI, no unit tests, last commit 2023-03-28**; the repo version (0.2.0) doesn't match `ROBOT_LIBRARY_VERSION = 0.2`. | repo | DocTest has CI, 830+ tests, ruff, mypy, signature gate |

---

## 4. DocTest improvements: what to port, adapt or skip

### 4.1 Port, mostly as is

| DocTest feature | Where in DocTest | Why it fits ImageCompare |
|---|---|---|
| Typed `__init__`/keyword arguments (Robot converts types), `is_truthy` for switches | `VisualTest.__init__`, `ResultWriter.switch_is_on` | Fixes D2–D4 |
| Per-call `threshold` (and `DPI`) | `compare_images` | Fixes D5; the most-requested knob |
| Mask inputs: file, JSON, dict, list, `top:10;bottom:10` shorthand; `pt` unit; round once after unit conversion (25.4 mm @ 200 dpi = 200 px exactly) | `IgnoreAreaManager`, `Page._convert_to_pixels` | Fixes D6/D7, same mask files work in both libraries |
| Reference run: create missing reference (with parent dirs); promote only when different; `Set Reference Run` keyword | `ReferencePromotion.py`, `compare_images` | Fixes D4/D13 |
| `np.array_equal` fast path | `Page.compare_with` | 8.8× to 11.8× faster on identical images (§6.5) |
| `resize_candidate` | `compare_images` | Screenshot size drift (DPR, window size) |
| `blur` | `Page.compare_with` | Noise reduction for photos/scans |
| `block_based_ssim` + `block_size` with the anti-correlation fix (no `abs()`) | `block_based_ssim_comparison` | Catches small local changes when `threshold > 0` |
| `max_diff_pixels`, `max_diff_ratio`, `pixel_intensity_threshold` | `compare_images` | Playwright-style pixel budgets |
| `ignore_antialiasing` (edge classifier) | `count_real_difference_pixels` | Parity with DocTest, but see the caveats in §6.3 |
| `embed_screenshots`, `screenshot_dir`; setter keywords `Set Threshold`, `Set Take Screenshots`, `Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots`, `Set Screenshot Dir`, `Set Reference Run` | `VisualTest` | Self-contained logs (CI artifacts), parity |
| Screenshots with `max-width:50%` (never upscale) | #140 | D16 |
| Safe side-by-side for different sizes | `concatenate_images_safely` | Visual evidence for a dimension mismatch |
| Difference rectangles from `absdiff` + min-area filter; fallback for tiny changes | `get_diff_rectangles`, `_small_difference_regions` | Better highlights than Otsu on the SSIM map |
| Inline `grab_contours`, drop `imutils` | `_grab_contours` | Dependency removal |
| `robot.api.logger` instead of `print`; score and threshold in the log | throughout | Diagnosability |

### 4.2 Port in reduced form

| DocTest feature | Reduced form for ImageCompare |
|---|---|
| `move_tolerance` with template/ORB/SIFT/text fallback chain (~1,300 lines) | Template matching only (prototype: ~20 lines in `diff.find_moved_distance`). Verified: a 2 px layout shift passes with `move_tolerance=3` and fails with `1` (E14/E15). **Plus a residual check DocTest lacks:** after finding the best offset, the reference patch must match the candidate patch there (≤ 1% of pixels with colour difference > 20). Without it, a UI element whose fill or border changes in place matches at offset 0 and passes as "moved 0.00 px". This happens in DocTest 0.36.0 (#49, §8) and happened in the first prototype. Measured residuals: a true 2 px shift leaves 0.2%, style changes leave 13–87% (E19). |
| `Image Should Contain Template` (template/SIFT/ORB, crop args) | Template matching only, returning `{pt1, pt2, confidence}`. Keep the `tpl_crop_*` arguments for parity. |
| `result_json` sidecars (`DOCTEST_RESULT:` + JSON in `doctest_results/`) | **Optional, phase 3.** Writing the same schema-v1 sidecar (stdlib `json` only) would let ImageCompare users use the DocTest review dashboard. |
| `watermark_file` | Optional, low priority; masks cover most cases. |
| URL inputs (`Downloader`, with redirect-scheme validation and size limits) | Optional, low priority; must include DocTest's hardening if added. |

### 4.3 Don't port (would break the "slim" promise)

PDF/PCL/PostScript rendering (PyMuPDF, Ghostscript, GhostPCL), OCR (Tesseract, EAST) and therefore `check_text_content`, `pattern` masks, text-based movement detection, barcodes (`pyzbar`, `pylibdmtx`), LLM assistance (`pydantic-ai`), the dashboard server, SIFT/ORB movement fallbacks, PdfTest/PrintJob keywords, WebVisualTest capture adapters. Users who need these should move to DocTest. A shared mask format and keyword names make that a drop-in switch (§7).

---

## 5. Improvements beyond DocTest

### 5.1 Drop scikit-image: OpenCV-only SSIM (experiment E1)

ImageCompare uses scikit-image for one function, `structural_similarity(gray_a, gray_b, gaussian_weights=True, full=True)`. `prototype/ImageCompare/ssim.py` reimplements it in 25 lines (Gaussian σ = 1.5, 11×11 window, `BORDER_REFLECT`, sample covariance, edge-cropped mean, the same as scikit-image).

| Pair | scikit-image 1−SSIM | OpenCV 1−SSIM | max abs. Δ score | max abs. Δ map | t scikit-image | t OpenCV |
|---|---|---|---|---|---|---|
| Beach L/R (450²) | 0.0183035356 | 0.0183035356 | 2.2e-16 | 1.1e-12 | 20 ms¹ | 10 ms |
| Farm L/R | 0.0140404655 | 0.0140404655 | 3.8e-15 | 1.4e-12 | 20 ms | 8 ms |
| Beach / Beach_date | 0.0301775123 | 0.0301775123 | 0 | 1.1e-12 | 20 ms | 8 ms |
| synthetic A4 @ 200 dpi | 0.0010241444 | 0.0010241444 | 0 | 7.4e-13 | 646–990 ms | 155–188 ms |
| A4 + ±3 noise | 0.0176303411 | 0.0176303411 | 1.3e-13 | 1.6e-12 | 520–610 ms | 147 ms |

¹ The first call costs 280 ms (lazy scipy import), excluded. Equally exact on OpenCV 4.14 and 5.1, and for DocTest's uniform 7×7 window (`gaussian_weights=False`).

**Effect:** `threshold` keeps its exact meaning, and 9 packages go away: scikit-image, scipy, networkx, pillow, imageio, tifffile, lazy-loader, packaging, imutils. That is ~175 MB of site-packages (including bundled native libraries). Import time drops from 384 to 254 ms. Builds no longer depend on scikit-image publishing wheels for new Pythons (DocTest had to pin `scikit-image>=0.27.0rc1` for 3.15).

### 5.2 Colour-aware guard (experiment E4)

Grayscale SSIM can't see a change that keeps brightness the same: an equal-brightness red/green swap, or "OK" printed in red vs. green (gray values differ by 2). The obvious fix, counting pixels whose colour changed but whose gray value didn't, **fails**: JPEG chroma subsampling makes 6–14% of a photo's pixels "colour-only" on a q95–q70 re-encode, which would break every user with `threshold > 0`.

The prototype instead compares Lab a\*/b\* (chroma) after a 7×7 box blur and counts pixels with ΔC > 20 whose blurred gray difference is ≤ 20:

| Case | Naive colour-only px | Guarded colour-only px |
|---|---|---|
| Browser noise (hinting, subpixel shifts, GPU raster) | 0–17 | **0** |
| JPEG re-encode q95/q85/q70 of three photos | up to 27,634 | **0** |
| Real photo differences (Beach L/R, Farm L/R) | 249 / 2,970 | 31 / 49 |
| Red vs. green rectangle | 20,301 | **21,513** |
| Red vs. green "OK" text | 1,805 | **2,488** |

Decision rule: fail if the colour-only pixel ratio exceeds `threshold`. With `threshold=0` any colour-only change fails; JPEG re-encodes still pass at `threshold=0.05` (verified). It can be switched off with `check_color=False`.

### 5.3 Other improvements found during this work

| Item | Why |
|---|---|
| Read images via `np.fromfile` + `cv2.imdecode`; write via `cv2.imencode().tofile()` | `cv2.imread`/`imwrite` fail on non-ASCII paths on Windows |
| Composite RGBA onto white; convert 16-bit and gray to 8-bit BGR | The colour of fully transparent pixels is undefined; `IMREAD_COLOR` drops alpha without saying so |
| `block_based_ssim` from the existing SSIM map | DocTest recomputes SSIM per block; reusing the full map makes it practically free |
| Template match tolerance: `min_val <= threshold + 1e-6` | **OpenCV 5 returns 1.8e-7 for an exact match (OpenCV 4: 0.0)**, so `threshold=0.0` "exact" searches fail. DocTest is protected only by its `<5` pin |
| Strict mask validation: unknown `type`, `location`, `unit`, bad `page`, `percent` outside 0–100 → `ValueError` naming the mask | D8/D9: wrong masks silently produce unmasked comparisons |
| Warn on unknown import or keyword arguments | D5: typos currently do nothing |
| `jpeg` accepted as an alias of `jpg`; anything else rejected | D10 |
| Pabot: one file name for link and file | D11 |
| Score, threshold, pixel counts and movement distances in the log on every comparison | Diagnose a failure without re-running |
| Keep the original dimension-mismatch message (`The compared images have different dimensions: …`) | Existing `Run Keyword And Expect Error` patterns keep working |

---

## 6. Experiments

All scripts are in `docs/proposal/experiments/` (`./run_all.sh` regenerates every table; needs Node + Playwright for the browser renders).

### 6.1 E1: SSIM equivalence
See §5.1.

### 6.2 E2: Behaviour suite (`expected_behaviour.robot`, 19 tests)

Current release: **4 passed / 15 failed** (failures: D2, D3, D4, D5, D6, D7, D8, D9, D10, D12, plus missing features: pixel budget, move tolerance, template search). Prototype: **19 / 19 passed**. (E19, a style change under `move_tolerance`, passes on the current release only because it has no movement tolerance at all.) The original `atest/Compare.robot` passes unchanged on the prototype (4/4).

### 6.3 E3: Can tolerances separate rendering noise from real changes?

`page.html` (an order summary) rendered in headless Chromium: 6 noise variants (font hinting ×2, subpixel positioning, GPU raster, 0.25/0.5 px subpixel shifts) plus 2 JPEG re-encodes (q95, q85), and 8 real changes (one price digit, one order-number digit, a missing period, a 1 px border radius, a button colour, a circle colour, a 2 px shift, a missing table row). Three of the noise variants rendered pixel-identical to the reference and are left out, leaving 5 non-identical noise cases.

| Strategy | Noise passed | Real changes **falsely passed** |
|---|---|---|
| SSIM `threshold=0` (today) | 0 / 5 | 0 / 8 |
| SSIM `threshold=0.001` | 1 / 5 | 6 / 8 |
| SSIM `threshold=0.02` | 5 / 5 | 6 / 8 |
| DocTest `ignore_antialiasing` + `max_diff_pixels=0` | 2 / 5 | 3 / 8 |
| DocTest `ignore_antialiasing` + `max_diff_pixels=100` (DocTest's own x-browser example) | 5 / 5 | **6 / 8** |
| `max_diff_pixels=100` | 2 / 5 | 6 / 8 |
| Neighbourhood envelope (r = 1), budget 0 | 2 / 5 | 3 / 8 |

What this shows:

* A changed price digit (19.99 → 19.98) gives 1−SSIM = 0.000125 and 54 changed pixels, while a 0.5 px subpixel shift gives 0.0123 and 6,344. **No global scalar can pass the noise and fail the digit.** DocTest's AA classifier puts 52 of the digit's 54 pixels on glyph edges ("anti-aliasing"), so with any budget ≥ 2 the digit change passes.
* The real-change cases that pass under every zero-budget strategy are sub-threshold: a 1-level colour change and a 1 px radius change.
* The neighbourhood envelope (each pixel must lie within the 3×3 min/max of the other image ± 20) absorbs hinting differences completely (3,428 → 0 px), where DocTest's classifier leaves 79. It doesn't absorb subpixel shifts. Promising, but not better overall: keep it experimental.

**Recommendation:** port `ignore_antialiasing` and the pixel budgets for parity, keep `threshold=0` as the default, and document in the keyword docs (with these numbers) that tolerances trade away detection of small text changes. Recommend masks for dynamic regions and stable rendering (same browser, fonts and DPR) for screenshots.

### 6.4 E4: Colour blind spot and guard
See §5.2. Reproduced against both libraries: `Compare Images red.png green.png` **passes** in ImageCompare 0.2.0 and in DocTest 0.36.0.

### 6.5 E5: Performance (median of 5 runs after warm-up; failing runs include writing the log screenshots)

| Case | ImageCompare 0.2.0 | Prototype | DocTest 0.36.0 |
|---|---|---|---|
| 450 px photo, identical | 39.5 ms | **4.5 ms** | 4.0 ms |
| 450 px photo, different | 67.1 ms | 46.9 ms | 35.4 ms |
| 800×480 screenshot, different | 91.9 ms | 67.6 ms | 72.3 ms |
| A4 @ 200 dpi, identical | 868 ms | **73.6 ms** | 92.2 ms |
| A4 @ 200 dpi, different | 905 ms | **576 ms** | 906 ms |

Most of the remaining time on a failing A4 comparison is JPEG-encoding the 3,308 × 2,339 side-by-side and the blended image.

### 6.6 E6: OpenCV major-version sensitivity

| | OpenCV 4.14 | OpenCV 5.1 |
|---|---|---|
| SSIM (`GaussianBlur`/`blur`) equivalence to scikit-image | exact | exact |
| `matchTemplate(TM_SQDIFF_NORMED)` exact-crop minimum | **0.0** | **1.84e-7** |

ImageCompare has no OpenCV cap, so users already get OpenCV 5. Exact-match template checks need an epsilon (done in the prototype); SSIM is unaffected.

### 6.7 E7: Installability
Python 3.13: `pip install robotframework-imagecompare` → 0.2.0 rejected (`Requires-Python <3.12`), 0.1.2 needs `imutils` (sdist only) and `scikit-image<0.20` (no cp313 wheels) → `ResolutionImpossible` with binary wheels. Prototype dependencies (`opencv-python-headless`, `numpy`, `robotframework`) install from wheels.

---

## 7. Target API (0.4.0)

### 7.1 Import

```robotframework
Library    ImageCompare
...    threshold=0.0            # float, 0..1; validated
...    take_screenshots=False   # bool (Robot truth rules)
...    show_diff=False
...    screenshot_format=jpg    # jpg | jpeg | png
...    embed_screenshots=False  # base64 into log.html
...    screenshot_dir=screenshots
...    reference_run=${None}    # None: follow ${REFERENCE_RUN}
...    DPI=${None}              # unit conversion for mm/cm/pt/in masks; default 72
```

### 7.2 `Compare Images    reference_image    test_image    [options]`

| Argument | Default | Origin |
|---|---|---|
| `placeholder_file` | `None` | existing (now also accepts dict/list) |
| `mask` | `None` | existing (now JSON, dict, list, `top:10;bottom:10`) |
| `threshold` | import value | DocTest |
| `resize_candidate` | `False` | DocTest |
| `blur` | `False` | DocTest |
| `block_based_ssim`, `block_size` | `False`, `32` | DocTest |
| `check_color` | `True` | new (§5.2) |
| `max_diff_pixels`, `max_diff_ratio`, `pixel_intensity_threshold` | `None`, `None`, `20` | DocTest |
| `ignore_antialiasing` | `False` | DocTest |
| `move_tolerance` | `None` | DocTest (template matching only) |
| `DPI` | import value | existing |
| unknown keyword arguments | warning | new |

Failure message unchanged: `The compared images are different.` (or the dimension message).

### 7.3 Other keywords
`Image Should Contain Template    image    template    threshold=0.0    take_screenshots=False    tpl_crop_x1…y2` → `{pt1, pt2, confidence}`, plus the setters listed in §4.1. Keyword names and argument names match DocTest `VisualTest`, so switching libraries is a one-line `Library` change.

### 7.4 Mask format (shared with DocTest)
```json
[
  {"page": "all", "type": "area", "location": "top", "percent": 10},
  {"page": 1, "type": "coordinates", "x": 10, "y": 20, "width": 100, "height": 50, "unit": "px"}
]
```
`page` may be an int, a numeric string or `"all"` (pages other than 1 are skipped for images). Units: `px`, `mm`, `cm`, `pt`, `in`. A 5 px margin and blue fill are kept from 0.2.0 so existing masks behave identically.

---

## 8. Findings that also apply to DocTest

| Finding | DocTest location | Suggested fix |
|---|---|---|
| **Colour-only changes pass** (red/green verified) | `Page.compare_with` (grayscale SSIM + grayscale `absdiff`) | §5.2 guard |
| **Pabot screenshot links broken** (verified: link `screenshots/3-<uuid>_combined.jpg`, file `<uuid>_combined.jpg`) | `VisualTest.add_screenshot_to_log` | Build the file name once, with the prefix |
| **Coordinate masks ignore `page`** (verified: a `page: 2` mask is applied to page 1 of `sample.pdf`) | `Page._process_coordinates_ignore_area` | Check `page` like `_process_area_ignore_area` |
| **Missing mask file is ignored silently** (verified: logs an error, compares unmasked) | `IgnoreAreaManager._load_ignore_area_file` | Raise |
| **Unknown mask `type` is ignored silently** | `Page._process_ignore_area` | Raise |
| **scikit-image is used only for SSIM** | `DocumentRepresentation.py:9` | §5.1: drops scipy/networkx/pillow/imageio/tifffile and the `scikit-image>=0.27.0rc1` workaround for 3.15 |
| **`opencv<5` pin hides an exact-match float issue** | `image_should_contain_template` (`min_val <= threshold`) | Add an epsilon; the cap can then be re-evaluated |
| **`ignore_antialiasing` + budget lets one-digit text changes pass** (6/8 real changes in E3 with the documented `max_diff_pixels=100`) | docs / `count_real_difference_pixels` | Document the trade-off; consider the envelope test |
| **`move_tolerance` accepts in-place style changes as "moved 0.00 px"** (verified on 0.36.0: fill gray→blue/red/dark, darker border; strict comparison catches all of them) | `_check_movement_with_images` / `find_partial_image_distance_with_matchtemplate` (`effective_threshold = max(threshold, 0.5)`) | Residual check at the found offset (§4.2) |
| Block SSIM recomputed per block | `block_based_ssim_comparison` | Reuse the full SSIM map (note: DocTest uses a 7×7 window per block, so scores would change slightly) |

---

## 9. Backwards compatibility

| Change | Who is affected | Risk | Mitigation |
|---|---|---|---|
| String booleans/thresholds converted correctly | Anyone passing `False`/`0.1` as import args (currently broken or crashing) | Positive | Changelog |
| `REFERENCE_RUN:False` no longer overwrites | Anyone using it that way (currently a false pass) | Positive | Changelog |
| Colour guard on by default | Tests that pass today despite a colour-only change | Low; those are real regressions | `check_color=False`; changelog |
| Invalid masks raise instead of running unmasked or crashing | Suites with typos in mask files | Low; those comparisons were unmasked anyway | Clear error names the mask |
| Missing reference + reference run creates parent directories | n/a | None | |
| `DPI` honoured when explicitly given | Suites passing `DPI=` with `mm` masks (ignored until now) | Low | Default stays 72 |
| scikit-image removed | People importing `skimage` through this package | None | |
| Library scope stays `TEST` | n/a | None | Setters documented as per-test, like DocTest |
| Minimum Python 3.10 | Python 3.8/3.9 users (both EOL) | Low | Keep 0.2.x on PyPI for them |

---

## 10. Packaging, tooling, CI

* **`pyproject.toml` (PEP 621, hatchling or uv build):** `requires-python = ">=3.10"`, no upper cap. Dependencies: `opencv-python-headless>=4.8`, `numpy>=1.26` (2.x on ≥3.13), `robotframework>=6`. No upper caps unless a known break exists (E6 shows OpenCV 5 is fine after the epsilon fix).
* **Tests:** pytest unit tests (masks, SSIM equivalence golden values, budgets, colour guard, reference run, pabot naming, unicode paths, RGBA, 16-bit), adapted from DocTest's `test_pixel_tolerance.py`, `test_masks.py`, `test_reference_run.py`, `test_screenshot_log_style.py`; the Robot acceptance suites from `experiments/expected_behaviour.robot`; generated fixtures (no binary blobs except the existing photos).
* **Quality gates (copy DocTest's setup):** ruff, a keyword-signature baseline test (libdoc JSON snapshot) to protect the API, coverage floor.
* **CI:** GitHub Actions on Linux for Python 3.10–3.14 (3.15 when wheels exist), Windows and macOS on one version (unicode paths, OpenCV wheels), one job on OpenCV 4.x and one on 5.x. Dependabot. Trusted-publisher release workflow. Libdoc published to GitHub Pages (the existing `docs/imagecompare.html` is stale).
* **Docs:** regenerate the README from the module docstring (as `tasks.py` already does), remove the PDF/barcode claims, add the tolerance guidance from §6.3 and a "migrating to/from DocTest" section.

---

## 11. Roadmap

| Release | Content | Size |
|---|---|---|
| **0.3.0: unbreak** | D1–D11, D13–D19; OpenCV SSIM (drop scikit-image, imutils); fast path; typed args; mask parsing/validation; reference-run semantics; pabot fix; `max-width`; PEP 621 packaging; CI; unit tests | ~2–3 days; the prototype covers most of it |
| **0.4.0: parity** | Per-call options from §7.2: `resize_candidate`, `blur`, `block_based_ssim`, pixel budgets, `ignore_antialiasing`, colour guard, `move_tolerance`, `Image Should Contain Template`, setter keywords, `embed_screenshots`; keyword docs with tolerance guidance | ~2 days |
| **0.5.0: optional** | `result_json` sidecars compatible with the DocTest dashboard; URL inputs (with DocTest's hardening); `watermark_file`; experimental `rendering_noise_tolerance` (envelope) | as needed |
| **DocTest follow-ups** | §8 items, each small | ~1 day |

---

## Appendix A: Reproducing

```bash
cd docs/proposal/experiments
python -m venv .venv && . .venv/bin/activate
pip install opencv-python-headless numpy scikit-image imutils robotframework
npm i -g playwright   # Chromium for the rendering matrix
./run_all.sh          # writes everything to ./out
```

## Appendix B: Prototype layout

```
docs/proposal/prototype/ImageCompare/
  imagecompare.py   keywords, reference run, logging (353 lines)
  masks.py          mask parsing/validation/resolution (127 lines)
  ssim.py           OpenCV SSIM, scikit-image equivalent (56 lines)
  diff.py           diff map, rectangles, AA classifier, colour guard, block SSIM, movement (~160 lines)
```
The prototype is a reference for the 0.3.0/0.4.0 implementation, not a release. It has no unit tests yet, and the keyword docstrings are abbreviated.
