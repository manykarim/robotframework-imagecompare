# library-configuration Specification

## Purpose

Defines how ImageCompare's library import and keyword arguments are typed, validated, defaulted and scoped, so values given from Robot Framework behave exactly as written.

## Requirements

### Requirement: Boolean import arguments follow Robot Framework truth rules
The library SHALL interpret the `take_screenshots` and `show_diff` import arguments with Robot Framework's boolean conversion, so `False`, `false`, `no`, `off`, `0`, `none` and an empty string are false, case-insensitively. Both default to false.

#### Scenario: String false keeps screenshots off
- **WHEN** the library is imported with `show_diff=False` and `take_screenshots=False`
- **THEN** `show_diff` and `take_screenshots` are both false and no comparison screenshots are logged for passing comparisons

#### Scenario: String true enables screenshots
- **WHEN** the library is imported with `take_screenshots=true`
- **THEN** passing comparisons log their screenshots

### Requirement: Import threshold is numeric and validated
The library SHALL accept the `threshold` import argument as a number or numeric string, convert it to a float and use it as the default threshold for every comparison. The default is `0.0`. A value outside `0.0..1.0` or a non-numeric value SHALL make the import fail with an error that names `threshold`.

#### Scenario: String threshold from import is used
- **WHEN** the library is imported with `threshold=0.05` and `Compare Images` compares `Beach_left.jpg` with `Beach_right.jpg` (difference score about 0.018)
- **THEN** the keyword passes instead of raising a type error

#### Scenario: Out-of-range import threshold is rejected
- **WHEN** the library is imported with `threshold=1.5`
- **THEN** the import fails with an error that mentions `threshold` and the range 0.0 to 1.0

### Requirement: Per-call threshold overrides the import threshold for one call
`Compare Images` SHALL accept an optional `threshold` argument. When given, it is validated like the import threshold and used for that call only. When omitted, the current library threshold applies.

#### Scenario: Per-call threshold lets a small difference pass
- **WHEN** the library uses the default threshold `0.0` and `Compare Images    Beach_left.jpg    Beach_right.jpg    threshold=0.05` is called
- **THEN** the keyword passes

#### Scenario: Per-call threshold does not persist
- **WHEN** a call with `threshold=0.05` is followed by `Compare Images    Beach_left.jpg    Beach_right.jpg` without `threshold`
- **THEN** the second call uses threshold `0.0` and fails with `The compared images are different.`

#### Scenario: Invalid per-call threshold is rejected
- **WHEN** `Compare Images` is called with `threshold=-0.1` or `threshold=abc`
- **THEN** the keyword fails with an error that names `threshold`, without comparing

### Requirement: DPI is honoured for physical mask units
The library SHALL accept an optional `DPI` import argument and an optional per-call `DPI` argument on `Compare Images`. The effective DPI is the per-call value if given, otherwise the import value, otherwise 72. Mask units `mm`, `cm`, `pt` and `in` SHALL be converted with the effective DPI. A per-call `DPI` SHALL NOT change the DPI used by later calls. A non-positive or non-numeric DPI SHALL fail with an error naming `DPI`.

#### Scenario: Default DPI stays 72
- **WHEN** no `DPI` is given and a coordinates mask uses `"unit": "mm"` with `"width": 25.4`
- **THEN** the mask is 72 pixels wide, plus the usual mask margin

#### Scenario: Explicit DPI changes the mask size
- **WHEN** the library is imported with `DPI=200` and a coordinates mask uses `"unit": "mm"` with `"width": 25.4`
- **THEN** the mask is 200 pixels wide, plus the usual mask margin

#### Scenario: Per-call DPI applies to one call only
- **WHEN** `Compare Images` is called once with `DPI=300` and then again without `DPI`
- **THEN** the second call converts mask units with the import DPI, or 72 if none was given

### Requirement: Unknown arguments produce a warning
The library SHALL log a Robot Framework warning naming each unknown import argument or unknown `Compare Images` argument, and otherwise ignore it. The warning SHALL NOT fail the keyword.

#### Scenario: Misspelled keyword argument is reported
- **WHEN** `Compare Images` is called with `placeholderfile=masks.json`
- **THEN** a warning that names `placeholderfile` appears in the log, and the comparison runs without masks

#### Scenario: Unknown import argument is reported
- **WHEN** the library is imported with `pdf_rendering_engine=ghostscript`
- **THEN** a warning that names `pdf_rendering_engine` appears in the log and the import succeeds

### Requirement: Setter keywords change library settings
The library SHALL provide the keywords `Set Threshold`, `Set Take Screenshots`, `Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots` and `Set Screenshot Dir`. Each takes one argument and sets the matching import setting for later comparisons.

#### Scenario: Set Threshold loosens later comparisons
- **WHEN** a test calls `Set Threshold    0.05` and then `Compare Images    Beach_left.jpg    Beach_right.jpg` without a `threshold` argument
- **THEN** the comparison passes

#### Scenario: Set Show Diff enables the difference image
- **WHEN** the library is imported with `show_diff=False`, a test calls `Set Show Diff    True` and a following `Compare Images` fails on equal-size images
- **THEN** a difference screenshot is logged

### Requirement: Setter values are validated like import arguments
Setter keywords SHALL convert their argument using the same rules as the matching import argument: Robot Framework truth rules for booleans, a 0.0–1.0 range for the threshold, and `jpg`/`jpeg`/`png` for the format. An invalid value SHALL fail the keyword with an error naming the setting, and the previous value SHALL stay in effect.

#### Scenario: String false is false
- **WHEN** a test calls `Set Take Screenshots    False` and then a passing `Compare Images`
- **THEN** no screenshot is logged

#### Scenario: Threshold out of range
- **WHEN** a test calls `Set Threshold    1.5`
- **THEN** the keyword fails with an error containing `threshold`
- **AND** the threshold in effect is unchanged

#### Scenario: Unsupported format
- **WHEN** a test calls `Set Screenshot Format    gif`
- **THEN** the keyword fails with an error containing `screenshot_format`

### Requirement: Setter values last for the current test only
The library SHALL keep test-case scope, so a value set by a setter keyword applies until the end of the current test. The next test SHALL start from the import values. A per-call argument such as `threshold=` SHALL take precedence over a setter value for that call.

#### Scenario: Next test uses import values
- **WHEN** test A calls `Set Threshold    0.05` and test B, which runs after A, calls `Compare Images    Beach_left.jpg    Beach_right.jpg`
- **THEN** the comparison in test B fails with `The compared images are different.`

#### Scenario: Per-call argument wins over setter
- **WHEN** a test calls `Set Threshold    0.05` and then `Compare Images    Beach_left.jpg    Beach_right.jpg    threshold=0.0`
- **THEN** the comparison fails with `The compared images are different.`
