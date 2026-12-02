# Spec Delta

## Purpose

Defines how `Compare Images` decides whether a reference image and a candidate image match, including which kinds of visual change it detects and which tolerances users can apply.

## ADDED Requirements

### Requirement: Differing pixel definition
Without `ignore_antialiasing`, a pixel SHALL count as differing for pixel budgets when its value changes by more than `pixel_intensity_threshold` (default `20`, range 0–255) in at least one colour channel. With `ignore_antialiasing`, it SHALL count when its brightness changes by more than that threshold. Values outside 0–255 SHALL raise an error that names the argument.

#### Scenario: Change below intensity threshold is not counted
- **WHEN** a candidate differs from the reference only by pixels that changed by 10 levels in each channel, and `max_diff_pixels=0` and `pixel_intensity_threshold=20` are given
- **THEN** `Compare Images` passes

#### Scenario: Invalid intensity threshold is rejected
- **WHEN** `pixel_intensity_threshold=300` is given
- **THEN** `Compare Images` fails with an error naming `pixel_intensity_threshold` and the allowed range

### Requirement: Absolute pixel budget
`Compare Images` SHALL accept `max_diff_pixels` (non-negative integer, default none). When the SSIM-based checks fail and the number of differing pixels is at most `max_diff_pixels`, the comparison SHALL pass. A budget SHALL never fail a comparison that the other checks pass.

#### Scenario: Small change within budget passes
- **WHEN** a rendered order page is compared with a version whose price digit changed (54 differing pixels), with `max_diff_pixels=60`
- **THEN** `Compare Images` passes

#### Scenario: Change above budget fails
- **WHEN** the same pair is compared with `max_diff_pixels=10`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Negative budget is rejected
- **WHEN** `max_diff_pixels=-1` is given
- **THEN** `Compare Images` fails with an error naming `max_diff_pixels`

### Requirement: Relative pixel budget
`Compare Images` SHALL accept `max_diff_ratio` (float 0–1, default none): the largest allowed ratio of differing pixels to all pixels. When both budgets are given, both SHALL hold for the comparison to pass.

#### Scenario: Ratio within budget passes
- **WHEN** 0.5% of the pixels differ and `max_diff_ratio=0.01` is given
- **THEN** `Compare Images` passes

#### Scenario: Both budgets must hold
- **WHEN** 0.5% of the pixels differ, which is 500 pixels, with `max_diff_ratio=0.01` and `max_diff_pixels=100`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Ratio outside range is rejected
- **WHEN** `max_diff_ratio=1.5` is given
- **THEN** `Compare Images` fails with an error naming `max_diff_ratio`

### Requirement: Anti-aliasing tolerance
With `ignore_antialiasing=True`, differing pixels on a high-contrast edge in both images SHALL NOT count against the pixel budget. If no budget is given, the budget for the remaining pixels SHALL be zero. Pixel budgets SHALL NOT pass a comparison that failed the colour check.

#### Scenario: Edge-only differences pass
- **WHEN** a screenshot is compared with a re-render that differs only by font hinting on glyph edges, with `ignore_antialiasing=True` and `max_diff_pixels=100`
- **THEN** `Compare Images` passes

#### Scenario: Off-edge difference fails without budget
- **WHEN** a filled area away from any edge changes brightness, and only `ignore_antialiasing=True` is given
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Colour-only change is not treated as anti-aliasing
- **WHEN** an equal-brightness red/green pair is compared with `ignore_antialiasing=True`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Recoloured thin text is not absorbed by a budget
- **WHEN** a 1 px-stroke text label drawn in red is compared with the same label in green of equal brightness, with `ignore_antialiasing=True` and `max_diff_pixels=100`
- **THEN** `Compare Images` fails with `The compared images are different.`

### Requirement: Pixel budget result is logged
Whenever a pixel budget or anti-aliasing tolerance is evaluated, `Compare Images` SHALL log the number of differing pixels, the number classed as anti-aliasing, the total pixel count and the intensity threshold used.

#### Scenario: Budget evaluation is visible in the log
- **WHEN** a comparison with `max_diff_pixels=60` is evaluated
- **THEN** the log states how many of the total pixels differ by more than the intensity threshold, and how many were classed as anti-aliasing

### Requirement: Tolerance defaults stay strict
Without pixel budget arguments, `Compare Images` SHALL decide exactly as it does without this feature. The keyword documentation SHALL state that pixel budgets and anti-aliasing tolerance can let small real changes, such as a single changed digit, pass.

#### Scenario: Default comparison unchanged
- **WHEN** two images that differ by a single changed digit are compared with no tolerance arguments
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Documentation states the trade-off
- **WHEN** a user reads the `Compare Images` keyword documentation
- **THEN** it explains that tolerances trade away detection of small text changes, and recommends masks for dynamic regions
