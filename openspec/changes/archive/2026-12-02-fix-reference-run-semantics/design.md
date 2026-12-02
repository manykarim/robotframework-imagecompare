# Design

## Context

`compare_images` in `ImageCompare/imagecompare.py` starts with:

```python
reference_run = BuiltIn().get_variable_value('${REFERENCE_RUN}', False)
if reference_run and (os.path.isfile(test_image) == True):
    shutil.copyfile(test_image, reference_image)
    print('A new reference file was saved: ...')
    return
```

So any non-empty string, including `"False"`, copies the candidate unconditionally before anything is compared or validated (D4). A missing parent directory makes `copyfile` raise. Without a reference run a missing reference fails, which contradicts the docstring table (D13). The prototype (`docs/proposal/prototype/ImageCompare/imagecompare.py`) has the target flow: `_is_reference_run()` using `robot.utils.is_truthy`, a `_promote()` helper that creates directories, and promotion moved to after the comparison result. DocTest's `ReferencePromotion.py` and `switch_is_on` implement the same semantics.

## Goals / Non-Goals

**Goals:**
- No reference write unless reference-run mode is truly on and the reference is missing or the comparison would fail.
- One decision point, `_is_reference_run()`, used for both the missing and the differing case.

**Non-Goals:**
- DocTest's result sidecars and dashboard-driven promotion (`result_json`, phase 3).
- Backup or versioning of replaced references. Users keep references in version control.
- Other setter keywords (`add-setter-keywords-and-embedded-screenshots`). This change owns only `Set Reference Run`.

## Decisions

1. **`_is_reference_run()`**: `is_truthy(self.reference_run)` when `self.reference_run is not None`, otherwise `is_truthy(BuiltIn().get_variable_value('${REFERENCE_RUN}', False))`. `RobotNotRunningError` is treated as off. *Why `is_truthy`:* it is Robot's own rule set (`FALSE`, `NO`, `OFF`, `0`, `NONE`, empty), the same one used for typed `bool` arguments, so `--variable REFERENCE_RUN:False` and `reference_run=False` behave the same.

2. **Order of operations in `compare_images`:**
   1. Validate arguments (threshold, DPI) and parse masks (`masks.load_masks`), so usage errors never lead to a promotion.
   2. Candidate missing → fail (`The candidate file does not exist: ...`).
   3. Reference missing → reference run: promote ("did not exist") and return; otherwise fail with `The reference file does not exist: <path>. Run with --variable REFERENCE_RUN:True to create it from the candidate.`
   4. Load, resolve masks, compare.
   5. Similar → return (no write, even in a reference run).
   6. Not similar → reference run: promote ("differed") and return; otherwise raise the existing failure (`The compared images are different.` or the dimension message).
   *Why compare before promoting:* this both avoids churn on identical files and makes "differed" an honest log message. It costs one comparison per reference run, which the identical-image fast path (`replace-scikit-image-with-opencv-ssim`) makes cheap.

3. **`_promote(candidate, reference, why)`**: `os.makedirs(dirname(abspath(reference)), exist_ok=True)`, then `shutil.copyfile` unless both paths resolve to the same file, then `logger.warn(f"Reference run: reference '{reference}' {why} and was replaced by the candidate.")`. *Why a warning:* promotions should be visible in the console and the log's error section, so an accidental reference run can't go unnoticed. The screenshots for a "differed" promotion are still logged, so the replaced reference can be reviewed.

4. **`reference_run: Optional[bool] = None`** import argument and **`Set Reference Run    reference_run: bool`** keyword (DocTest name). The keyword sets the instance attribute. With the library's `TEST` scope, it lasts until the end of the current test, as DocTest documents for its setters.

5. **Docstring:** the misleading table row "(not existing) | Will always return passed" is replaced by rows that describe both modes. A short "Reference runs" section documents the variable, the import argument and the keyword.

6. **`ComparisonFailed(AssertionError)`** marks the failures that are not a score above the threshold: different dimensions and differing images under 11×11 pixels. Messages are unchanged; `compare_images` catches it to promote in a reference run (a new baseline may have a new size) and re-raises it otherwise.

7. **Where the reference-run docs live.** Libdoc does not show the module docstring (its intro is empty), so the reference-run rules are documented in the `Compare Images` keyword docs, referenced from the `reference_run` import argument and `Set Reference Run`, and in a "Reference runs" section of the README.

8. **Cross-review (agy, plan mode).** Confirmed notes 6 and 7. Found that a missing reference was created from a candidate that was only checked to exist, so an empty or corrupt file could become a reference: the candidate is now decoded first. Also clarified that `reference_run=none` means "the variable decides" (Robot converts `none` to `None` for `bool | None`), added tests for masked differences, tiny differing images and the created file's content, and documented the test scope of `Set Reference Run` in the README.

## Risks / Trade-offs

- [Suites that relied on `REFERENCE_RUN:False` overwriting references] → this was a silent false pass. The changelog explains the new behaviour.
- [A reference run now also runs the comparison, so it is slower than a plain copy] → the fast path keeps identical images cheap, and differing images produce screenshots that are useful for review.
- [Promotion also on dimension mismatch] → intended: a new baseline may legitimately have a new size. A warning makes it visible.
- [`Set Reference Run` lasts only for one test because of `TEST` scope] → same as DocTest; documented. Use the variable or the import argument for suite-wide control.

## Migration Plan

Part of 0.3.0. No file migration. Users who want the old "always overwrite" behaviour can delete the references and run with `REFERENCE_RUN:True`.
