# Design

## Context

After `typed-library-arguments` and `fix-screenshot-logging`, `ImageCompare.__init__` takes typed arguments and validates them with `_threshold` and `_format`, and every screenshot goes through one `_log_image(image, suffix)` helper that writes to `<log dir>/screenshots/` and logs an HTML link. The class uses `@library`, whose default scope is `TEST`: a new instance per test, with suite setup/teardown sharing one instance. The prototype (`docs/proposal/prototype/ImageCompare/imagecompare.py`: `__init__`, `set_*`, `_log_image`) implements this change. Requirements: `specs/library-configuration/spec.md` and `specs/comparison-logging/spec.md`.

## Goals / Non-Goals

**Goals:**
- Keyword and argument names identical to DocTest `VisualTest`, so suites can switch libraries.
- Setters reuse the import validators, so there is one rule per setting.

**Non-Goals:**
- `Set Reference Run` and the `reference_run` import argument (`fix-reference-run-semantics`).
- A suite-wide or global scope for setters. A different scope would change the behaviour of every existing import and break parity with DocTest.
- Setters for per-call-only options (masks, tolerances). These stay keyword arguments.
- `Set DPI`. DocTest has no such setter, and DPI is rarely changed during a test.

## Decisions

1. **Setters are thin `@keyword` methods that assign through the import validators.** Example: `set_threshold(self, threshold: float)` → `self.threshold = self._threshold(threshold)`. Type hints let Robot convert `False`/`no`/`0` and numeric strings. The validator raises before assignment, so a rejected value leaves the old one in effect. *Alternative:* a generic `Set ImageCompare Option    name    value` keyword, rejected because DocTest uses individual setters and libdoc can't document typed values on a generic keyword.
2. **Keep `TEST` scope and document it.** Each setter's docstring says that the value lasts until the end of the current test. A setter called in `Suite Setup` affects only the suite setup/teardown instance, so a suite-wide value belongs in the `Library` import. This matches DocTest.
3. **Embedding goes in `_log_image`.** When `self.embed_screenshots` is on: `cv2.imencode` with the same parameters as the file path (JPEG quality 70), then `base64.b64encode`, then `logger.info('<img alt=… src="data:image/{jpeg|png};base64,…" style="max-width:50%; height:auto;">', html=True)`, and return before any directory is created. The format's MIME type maps `jpg` to `jpeg`. No `<a>` wrapper is used, because many browsers block opening data URIs in a new tab.
4. **Resolving `screenshot_dir`.** Store it as a `Path`.
   - **Relative:** `abs_path = output_dir / screenshot_dir / name`, link `(screenshot_dir / name).as_posix()`. This keeps the 0.2.0 layout by default.
   - **Absolute:** write to `screenshot_dir / name` and link `Path(...).as_uri()`. A bare `C:\…` in `href` is read as a URL scheme by browsers, so a `file:` URI is needed.
   - Directories are created with `mkdir(parents=True, exist_ok=True)`.
   - *Alternative:* `os.path.relpath` from the log dir to an absolute directory. Rejected because it fails across Windows drives and breaks when the log is moved.
5. **The pabot prefix applies to file names in both modes.** Embedding has no file name, so pabot is irrelevant there.

6. **Cross-review (agy, plan mode).** All spec scenarios met; the task notes on `output.xml` and the DocTest parity run are sound. Fixed: the embedding branch now catches `cv2.error` like the file branch; the acceptance tests toggle `Set Take Screenshots` from on to off, clear their output folders first, check that embedding writes no files, and cover `Set Embed Screenshots`; the unit test decodes the embedded image; the changelog notes the `SCREENSHOT_DIRECTORY` rename.

## Risks / Trade-offs

- [Large logs with embedding: a failing A4 @ 200 dpi comparison logs ~3 images of several MB each] → The keyword doc says so and recommends `jpg` with embedding. The default stays off.
- [Users expect `Set Threshold` in `Suite Setup` to apply to all tests] → Documented in the setter docstrings and in the README's configuration section, with the import alternative. Same behaviour as DocTest.
- [`file:` URIs to absolute directories don't work when `log.html` is opened on another machine] → Documented. The default relative directory keeps logs portable.

## Migration Plan

Additive. Ships in 0.4.0 (parity release). No migration is needed and the defaults are unchanged.
