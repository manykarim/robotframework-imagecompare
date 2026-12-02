# Spec Delta

## Purpose

Defines how ImageCompare's library import and keyword arguments are typed, validated, defaulted and scoped, so values given from Robot Framework behave exactly as written.

## ADDED Requirements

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
