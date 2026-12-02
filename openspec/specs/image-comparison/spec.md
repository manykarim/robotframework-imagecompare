# image-comparison Specification

## Purpose

Defines how `Compare Images` decides whether a reference image and a candidate image are visually equal: the difference score, how it is checked against the threshold, and the messages reported when images differ.

## Requirements

### Requirement: Difference score compatible with 0.2.0
The difference score SHALL be `1 − mean structural similarity (SSIM)` of the grayscale images, and SHALL equal the score computed by ImageCompare 0.2.0 for the same pair within an absolute tolerance of 1e-9, so existing `threshold` values keep their meaning.

#### Scenario: Different beach photos
- **WHEN** `atest/testdata/Beach_left.jpg` is compared with `atest/testdata/Beach_right.jpg`
- **THEN** the difference score is 0.0183035356 (±1e-9)

#### Scenario: Different farm photos
- **WHEN** `atest/testdata/Farm_left.jpg` is compared with `atest/testdata/Farm_right.jpg`
- **THEN** the difference score is 0.0140404655 (±1e-9)

#### Scenario: Photo with a changed date
- **WHEN** `atest/testdata/Beach_left.png` is compared with `atest/testdata/Beach_date.png` without masks
- **THEN** the difference score is 0.0301775123 (±1e-9)

#### Scenario: Independent of the OpenCV major version
- **WHEN** the same pair is compared with OpenCV 4.x and with OpenCV 5.x installed
- **THEN** both runs report the same difference score within 1e-9

### Requirement: Threshold decision
`Compare Images` SHALL pass when the difference score is less than or equal to the threshold, and SHALL fail with the message `The compared images are different.` when the score is greater than the threshold.

#### Scenario: Score above the default threshold
- **WHEN** `Beach_left.jpg` is compared with `Beach_right.jpg` using the default threshold 0
- **THEN** the keyword fails with `The compared images are different.`

#### Scenario: Score within the threshold
- **WHEN** `Beach_left.jpg` is compared with `Beach_right.jpg` using threshold 0.02
- **THEN** the keyword passes

### Requirement: Identical images pass immediately
When the reference and the candidate are pixel-identical after masks are applied, `Compare Images` SHALL pass with a difference score of 0 without running the similarity analysis, and SHALL NOT log difference images.

#### Scenario: Same file compared with itself
- **WHEN** `Beach_left.jpg` is compared with itself
- **THEN** the keyword passes, the reported score is 0, and no difference or highlight screenshot is logged

#### Scenario: Identical large page is fast
- **WHEN** two identical 1654×2339 pixel images (A4 at 200 dpi) are compared
- **THEN** the comparison takes at most a quarter of the time ImageCompare 0.2.0 needs on the same machine

#### Scenario: Screenshots still taken when requested
- **WHEN** identical images are compared with `take_screenshots` enabled
- **THEN** the side-by-side screenshot of reference and candidate is still logged

### Requirement: Dimension mismatch message
When the reference and the candidate have different widths or heights, `Compare Images` SHALL fail with a message starting with `The compared images have different dimensions:` followed by the reference and candidate shapes, as in 0.2.0.

#### Scenario: Different sizes
- **WHEN** `Beach_left.jpg` is compared with a 210×200 pixel crop of it
- **THEN** the keyword fails with a message starting with `The compared images have different dimensions:` that contains both shapes

### Requirement: Images too small for the similarity analysis
When two differing images are smaller than 11 pixels in width or height, `Compare Images` SHALL fail with a message that names the minimum supported size, instead of an internal error.

#### Scenario: Tiny differing images
- **WHEN** two different 8×8 pixel images are compared
- **THEN** the keyword fails with a message stating that images must be at least 11×11 pixels

#### Scenario: Tiny identical images
- **WHEN** an 8×8 pixel image is compared with an identical copy
- **THEN** the keyword passes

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
