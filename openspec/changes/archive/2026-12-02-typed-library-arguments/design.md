# Design

## Context

`ImageCompare/imagecompare.py` builds its state from `**kwargs` in `__init__`, using `kwargs.pop('threshold', 0.0)` (no conversion), `bool(kwargs.pop(...))` for flags and `int(kwargs.pop('DPI', 200))`. `compare_images(self, reference_image, test_image, **kwargs)` pops only `placeholder_file`, `mask` and `DPI`, and assigns the per-call `DPI` to `self.DPI`, so it leaks into later calls. Any other key is dropped. The DPI never reaches `CompareImage`: its `__init__` ignores the `DPI` kwarg and `load_image_into_array` sets `self.DPI = 72`, so mask units have always used 72 DPI, whatever the class attribute (`200`) says.

The prototype (`docs/proposal/prototype/ImageCompare/imagecompare.py` on branch `claude/imagecompare-doctestlibrary-sync-ig1rtj`) shows the target shape: typed signatures, a `_threshold()` validator, `self.dpi = int(DPI) if DPI else 72`, and `logger.warn` for unknown kwargs.

## Goals / Non-Goals

**Goals:**
- Robot Framework does the type conversion, based on annotations.
- Per-call values never mutate library state.
- One validator for `threshold` and one for `DPI`, shared by import, per-call and (later) setter keywords.

**Non-Goals:**
- `screenshot_format` validation (`fix-screenshot-logging`), `reference_run` (`fix-reference-run-semantics`), `embed_screenshots`/`screenshot_dir` and setter keywords (`add-setter-keywords-and-embedded-screenshots`).
- Comparison options such as `blur` or `max_diff_pixels`. They are added to the same signature by their own changes.
- Changing the library scope. It stays `TEST`, Robot's default.

## Decisions

1. **Typed explicit parameters plus a trailing `**kwargs`.** `__init__(self, threshold: float = 0.0, take_screenshots: bool = False, show_diff: bool = False, screenshot_format: str = "jpg", DPI: Optional[int] = None, **kwargs)` and `compare_images(self, reference_image: str, test_image: str, placeholder_file=None, mask=None, threshold: Optional[float] = None, DPI: Optional[int] = None, **kwargs)`.
   *Why:* Robot converts `bool`/`float`/`int` annotations itself, including `False`/`no`/`off` and `None`, which fixes D2/D3 without hand-written parsing. Keeping `**kwargs` lets us warn instead of failing on unknown names. That matches the soft behaviour users have today and avoids breaking suites that pass leftover DocTest arguments.
   *Alternative:* dropping `**kwargs` so Robot rejects unknown arguments. Rejected for now because it would break suites that pass DocTest-only options. It can be revisited at 1.0.

2. **Unknown arguments → `robot.api.logger.warn`.** One warning per name: `"Compare Images: unknown argument 'placeholderfile' is ignored."`. Warnings show up in the console and in the log's *Test Execution Errors*, so typos get noticed. DocTest still swallows them silently (§3, D5), so this is an improvement beyond DocTest.

3. **`_threshold(value) -> float`** as a static validator: `float(value)`, then a range check `0.0 <= v <= 1.0`, raising `ValueError(f"threshold must be between 0.0 and 1.0, got {v}")`. A failed `float()` is re-raised as a `ValueError` that names `threshold`. Used in `__init__`, in `compare_images` (only when `threshold is not None`) and later by `Set Threshold`.

4. **Per-call values are locals.** `threshold = self.threshold if threshold is None else _threshold(threshold)` and `dpi = _dpi(DPI) if DPI is not None else self.dpi`. `self.DPI` is no longer assigned in `compare_images`.

5. **DPI default 72, passed explicitly.** `self.dpi = _dpi(DPI) if DPI is not None else 72`. `_dpi` requires a positive number and raises `ValueError` naming `DPI`. The effective DPI is passed to the mask resolver (`CompareImage` today, `masks.resolve(..., dpi)` after `robust-mask-handling`). The hard-coded `self.DPI = 72` in `CompareImage.load_image_into_array` is removed. *Why 72 and not 200:* 72 is what every user has actually had (D14). Changing the effective default would silently resize every `mm`/`cm` mask.

6. **Keep the instance attribute names the tests read** (`threshold`, `show_diff`, `take_screenshots`), because E01 reads `${lib.show_diff}`. Rename `DPI` to `dpi` internally, but keep the argument name `DPI` for parity with DocTest.

7. **`pt` and `in` mask units added now.** The `DPI` requirement names `mm`, `cm`, `pt` and `in`. `CompareImage` gets the two missing units (`pt`: DPI/72, `in`: DPI) so the requirement holds when this change is archived; `robust-mask-handling` later replaces the whole conversion with `masks.resolve` and rounds once instead of truncating.

8. **`check_for_differences(reference, candidate, threshold)`** takes the effective threshold as a parameter, so neither the score decision nor the highlight images read `self.threshold`.

9. **Cross-review (agy, plan mode).** Found that `_dpi` converted `True` to 1 and truncated `72.5`, that an explicit `DPI=None` would crash `CompareImage`, and gaps in the tests (take_screenshots scenarios, no screenshots after a per-call threshold pass, units at a non-72 DPI, validation before loading). All were fixed in PR #11; booleans and fractional DPI values are now rejected.

## Risks / Trade-offs

- [Suites that passed `DPI=` with `mm`/`cm` masks see different mask sizes] → changelog entry; this is the documented behaviour that never worked. Default unchanged.
- [Suites that relied on `threshold=` from import silently crashing or on `show_diff=False` actually showing diffs] → positive fix; changelog.
- [Warnings may appear in suites that pass DocTest-only options] → intended: they show options that have no effect. They don't fail tests.
- [Range check rejects `threshold=1.0000001` from float arithmetic] → the bound is inclusive; values come from users, not from arithmetic.

## Migration Plan

Ships in 0.3.0 together with the other "unbreak" changes. No data migration. Rollback: pin `robotframework-imagecompare==0.2.0` (Python < 3.12 only).
