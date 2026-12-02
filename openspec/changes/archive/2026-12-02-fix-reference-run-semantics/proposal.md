# Proposal

## Why

A reference run is how users create and update baseline images, and today it is a source of false passes and data loss. `${REFERENCE_RUN}` is checked with Python truthiness, so `--variable REFERENCE_RUN:False` (the string `"False"`) counts as on. It overwrites the reference with the candidate and passes (D4, E10). The documentation says a missing reference "will always return passed and save the candidate", but the keyword fails unless a reference run is active (D13, E09). When a reference run is active, the reference is overwritten even when it is identical, which creates needless file churn in version control. DocTest fixed this (`switch_is_on`, `ReferencePromotion.py`).

## What Changes

- `${REFERENCE_RUN}` is evaluated with Robot Framework truth rules: `False`, `no`, `off`, `0`, `none` and empty are off. **BREAKING** (positive): suites that set `REFERENCE_RUN:False` no longer overwrite references; mismatches now fail. Mitigation: changelog entry.
- New `reference_run` import argument (default `None` = follow `${REFERENCE_RUN}`) and a `Set Reference Run` keyword. An explicit value overrides the variable.
- Reference run + missing reference: the candidate is copied to the reference path (parent directories are created) and the keyword passes with a warning.
- No reference run + missing reference: the keyword fails with a clear message that tells the user how to create the reference. The docstring is corrected to match (D13).
- Reference run + existing reference: the images are compared first, with masks and threshold. The reference is replaced only when the comparison would fail; otherwise the file is left untouched. **BREAKING** (low risk): identical references are no longer rewritten. Mitigation: none needed; file contents were identical anyway.
- Every promotion logs a warning naming the reference and the reason ("did not exist" or "differed").

## Capabilities

### New Capabilities
- `reference-run`: when and how `Compare Images` creates or replaces reference images instead of failing, and how reference-run mode is switched on and off.

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: `ImageCompare/imagecompare.py`: the reference-run branch at the start of `compare_images` moves after the comparison; new `_is_reference_run()` and `_promote()` helpers; `reference_run` import argument; `Set Reference Run` keyword; docstring fix.
- API: new import argument `reference_run`, new keyword `Set Reference Run`. `add-setter-keywords-and-embedded-screenshots` should not define `Set Reference Run` again.
- Interacts with `robust-mask-handling` (masks are validated before any promotion) and `typed-library-arguments` (the per-call threshold applies to the "differs" decision).
- Tests: E09 and E10 become acceptance tests, plus tests for the "identical reference not rewritten" and "explicit import override" cases.
