# Proposal

## Why

`ImageCompare.__init__` and `Compare Images` take `**kwargs` and convert values by hand, so Robot Framework never converts the argument types. The result: `threshold=0.1` on import crashes every comparison (D2, E02), `show_diff=False` and `take_screenshots=False` are truthy because of `bool('False')` (D3, E01), and `Compare Images` has no per-call `threshold` and drops any unknown argument, including typos like `placeholderfile=`, without a warning (D5, E03). `DPI` is accepted but ignored: mask units always use 72 DPI (D14). DocTest's `VisualTest` fixed all of these with typed signatures.

## What Changes

- Replace `**kwargs` in the library import with typed arguments: `threshold: float`, `take_screenshots: bool`, `show_diff: bool`, `DPI: int | None`. Robot converts them, so `False`, `no`, `off`, `0` and `none` are false. (`screenshot_format`, `embed_screenshots`, `screenshot_dir` and `reference_run` are typed by their own changes.)
- Validate `threshold` on import and per call: it must be a number in `0.0..1.0`, otherwise a `ValueError` naming the argument.
- Add per-call `threshold` and `DPI` to `Compare Images`. They apply to that call only and no longer leak into later calls. Today a per-call `DPI` overwrites the library value.
- Log a warning for every unknown import or keyword argument instead of dropping it silently.
- Honour `DPI` when it is given. The default is 72, which is the value used today. **BREAKING** (low risk): suites that pass `DPI=` together with `mm`/`cm` masks get different mask sizes. Until now `DPI` was ignored. Mitigation: changelog entry; omit `DPI` to keep 72.
- **BREAKING** (positive): `show_diff=False`, `take_screenshots=False` and `threshold=0.1` given as strings now work as written. Mitigation: changelog entry.

## Capabilities

### New Capabilities
- `library-configuration`: how the library import and keyword arguments are typed, validated, defaulted and scoped (import-level vs. per-call values, unknown-argument warnings).

### Modified Capabilities
<!-- none: no main specs exist yet -->

## Impact

- Code: `ImageCompare/imagecompare.py` (`__init__`, `compare_images` signature, removal of `self.DPI` mutation); `ImageCompare/CompareImage.py` (stop forcing `self.DPI = 72`, receive the effective DPI).
- API: `Compare Images` gains named arguments `threshold` and `DPI`; existing positional use is unchanged. Libdoc now shows types.
- Related changes: `robust-mask-handling` consumes the effective DPI for unit conversion. `add-setter-keywords-and-embedded-screenshots` adds `Set Threshold` on top of the same validation. Later option changes (`add-pixel-tolerance-options` and others) add their named arguments to the same signature, so they no longer trigger the unknown-argument warning.
- Tests: E01, E02 and E03 from `docs/proposal/experiments/expected_behaviour.robot` become acceptance tests, plus new unit tests.
