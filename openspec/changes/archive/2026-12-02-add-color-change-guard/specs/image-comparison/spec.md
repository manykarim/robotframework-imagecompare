# Spec Delta

## Purpose

Defines how `Compare Images` decides whether a reference image and a candidate image match, including which kinds of visual change it detects and which tolerances users can apply.

## ADDED Requirements

### Requirement: Colour-only change detection
`Compare Images` SHALL fail when pixels change colour without a matching change in brightness, and the ratio of such colour-only pixels to all compared pixels exceeds the effective `threshold`. With `threshold=0`, any colour-only pixel fails the comparison.

#### Scenario: Equal-brightness colour swap fails
- **WHEN** the reference has a red filled rectangle and the candidate has the same rectangle in a green of equal gray value, compared with the default `threshold=0`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Text colour change fails
- **WHEN** the reference shows the text "OK" in red, the candidate shows the same text in green (gray values differ by at most 2), and the comparison uses `threshold=0`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Colour-only ratio within threshold passes
- **WHEN** the colour-only pixel ratio is at or below the effective `threshold`, and every other enabled check passes
- **THEN** `Compare Images` passes

### Requirement: Colour check tolerates compression and rendering noise
Colour-only change detection SHALL ignore chroma noise from lossy compression and anti-aliasing. It SHALL count a pixel only when its chroma difference stays large once averaged over the pixel's neighbourhood, and its averaged brightness difference stays small.

#### Scenario: JPEG re-encode passes with a small threshold
- **WHEN** a photo is compared with a JPEG re-encode of itself at quality 95, 85 or 70, using `threshold=0.05`
- **THEN** the colour check reports zero colour-only pixels and does not fail the comparison

#### Scenario: Browser rendering noise is not reported as a colour change
- **WHEN** a web page screenshot is compared with a re-render that differs only by font hinting, subpixel positioning or GPU rasterisation
- **THEN** the colour check reports zero colour-only pixels

### Requirement: Colour check can be disabled
`Compare Images` SHALL accept a boolean argument `check_color`, default `True`. When it is false, the comparison result SHALL depend only on the remaining checks. Robot Framework string values such as `False` SHALL be treated as false.

#### Scenario: Disabled colour check passes an equal-brightness swap
- **WHEN** the red/green equal-brightness pair is compared with `check_color=False` and `threshold=0`
- **THEN** `Compare Images` passes

#### Scenario: String false disables the check
- **WHEN** a Robot test passes `check_color=False` as a plain argument
- **THEN** the colour check is not run

### Requirement: Colour check result is logged
When the colour check fails a comparison, `Compare Images` SHALL write the number of colour-only pixels to the Robot log, and SHALL keep the failure message `The compared images are different.`

#### Scenario: Failure log names the colour-only pixel count
- **WHEN** the red/green pair fails because of the colour check
- **THEN** the log contains a message stating how many pixels changed colour without changing brightness
