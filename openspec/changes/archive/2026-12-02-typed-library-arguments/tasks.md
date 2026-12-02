# Tasks

## 1. Validators

- [x] 1.1 Add `_threshold(value) -> float` and `_dpi(value) -> int` validators to `ImageCompare/imagecompare.py` that raise `ValueError` naming the argument; verify with pytest unit tests in `utest/test_arguments.py` covering `"0.1"`, `0`, `1`, `-0.1`, `1.5`, `"abc"` for threshold and `None`, `"200"`, `0`, `-1`, `"x"` for DPI

## 2. Typed library import

- [x] 2.1 Replace `__init__(self, **kwargs)` with typed parameters `threshold: float = 0.0`, `take_screenshots: bool = False`, `show_diff: bool = False`, `screenshot_format: str = "jpg"`, `DPI: Optional[int] = None`, `**kwargs`, and set `self.dpi` (default 72); verify E01 (`show_diff=False` stays false) and E02 (string threshold used) pass in `atest/Arguments.robot`
- [x] 2.2 Log `logger.warn` for each unknown import argument; verify with a pytest test that patches `robot.api.logger.warn` and asserts one call naming `pdf_rendering_engine`
- [x] 2.3 Add an acceptance test that `Import Library    ImageCompare    threshold=1.5` fails with a message containing `threshold`; verify it passes

## 3. Typed `Compare Images` arguments

- [x] 3.1 Change the `compare_images` signature to explicit `placeholder_file`, `mask`, `threshold: Optional[float] = None`, `DPI: Optional[int] = None`, `**kwargs`; resolve threshold and DPI as locals and stop assigning `self.DPI`; verify E03 (per-call `threshold=0.05` passes) and a new test showing the next call without `threshold` fails again
- [x] 3.2 Warn on unknown keyword arguments; verify an acceptance test with `placeholderfile=` logs a warning naming it and still compares (the acceptance test shows the warning in the log; the unit test `test_unknown_keyword_argument_warns_and_compares` asserts it, because Robot has no built-in keyword to assert a logged warning)
- [x] 3.3 Use the threshold local in `check_for_differences` (pass it as a parameter instead of reading `self.threshold`); verify `atest/Compare.robot` still passes 4/4

## 4. Honour DPI for mask units

- [x] 4.1 Pass the effective DPI into `CompareImage` (or the mask resolver once `robust-mask-handling` lands) and remove the forced `self.DPI = 72` in `CompareImage.load_image_into_array`; verify unit tests: a 25.4 mm mask is 72 px with no DPI, a 25.4 mm mask is 200 px with `DPI=200`, and a per-call `DPI=300` does not change the next call
- [x] 4.2 Remove the misleading class attribute `DPI = 200` and default `int(kwargs.pop('DPI', 200))`; verify with `grep -n "DPI" ImageCompare/` that only the new handling remains

## 5. Documentation

- [x] 5.1 Document the typed import arguments, per-call `threshold`/`DPI`, the 0.0–1.0 range, the DPI default 72 and the unknown-argument warning in the library and keyword docstrings; verify `python -m robot.libdoc ImageCompare docs/imagecompare.html` shows the typed arguments
- [x] 5.2 Add changelog entries for the D2/D3/D5/D14 fixes, including the DPI behaviour change; verify the entries are present in `CHANGELOG.md` (create the file if `modernize-packaging-and-ci` has not)
