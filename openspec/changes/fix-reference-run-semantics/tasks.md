# Tasks

## 1. Reference-run switch

- [x] 1.1 Add `reference_run: Optional[bool] = None` to the library import and an `_is_reference_run()` helper using `robot.utils.is_truthy` on the attribute, falling back to `${REFERENCE_RUN}` (off when Robot isn't running); verify with pytest `utest/test_reference_run.py` covering `None`+`"False"`, `None`+`"True"`, `None`+unset, and `False`+`"True"` (import wins)
- [x] 1.2 Add the `Set Reference Run` keyword setting the attribute; verify an acceptance test where `Set Reference Run    True` replaces a differing reference without the variable set

## 2. Promotion flow

- [x] 2.1 Add `_promote(candidate, reference, why)` that creates parent directories, skips the copy when both paths are the same file, and logs a warning; verify with pytest using `tmp_path` that a nested missing directory is created and the warning text names the reference
- [x] 2.2 Move the reference-run branch in `compare_images` after argument/mask validation and the candidate-exists check; promote a missing reference only in a reference run, otherwise fail with `The reference file does not exist: <path>. Run with --variable REFERENCE_RUN:True ...`; verify E09 passes and a new test asserts the failure message without a reference run
- [x] 2.3 Promote an existing reference only when the comparison is not similar (including dimension mismatch); return without writing when similar; verify acceptance tests: E10 (string `False` fails, file unchanged), identical candidate leaves the reference's mtime unchanged, a within-threshold difference does not write, and a differing candidate replaces the reference and passes
- [x] 2.4 Make sure a missing candidate or an invalid mask fails before any promotion; verify acceptance tests asserting the reference file is unchanged after each failure

## 3. Documentation

- [x] 3.1 Fix the `Compare Images` docstring (replace the "will always return passed" row with rows for both modes) and add a "Reference runs" section covering the variable, `reference_run`, `Set Reference Run`, TEST scope and the promote-only-when-different rule; verify `python -m robot.libdoc ImageCompare docs/imagecompare.html` renders the section
- [x] 3.2 Add changelog entries for D4 and D13, including the no-rewrite-when-identical behaviour; verify the entries exist in `CHANGELOG.md`
