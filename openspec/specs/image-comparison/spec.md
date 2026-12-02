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

### Requirement: Candidate resizing
With `resize_candidate=True`, when the candidate's dimensions differ from the reference's, `Compare Images` SHALL scale the candidate to the reference's dimensions before applying masks and comparing, and SHALL log both original sizes. Without it, the dimension-mismatch failure SHALL be unchanged.

#### Scenario: Downscaled screenshot passes after resize
- **WHEN** the reference is a 900×600 screenshot and the candidate is the same content captured at 450×300, compared with `resize_candidate=True` and a `threshold` that tolerates the scaling blur
- **THEN** the candidate is compared at 900×600, and the log names both original sizes

#### Scenario: Default keeps the dimension failure
- **WHEN** images of different dimensions are compared without `resize_candidate`
- **THEN** `Compare Images` fails with the message starting `The compared images have different dimensions`

#### Scenario: Equal sizes are not resized
- **WHEN** images of equal dimensions are compared with `resize_candidate=True`
- **THEN** the candidate is compared unscaled, and no resize is logged

### Requirement: Blur before scoring
With `blur=True`, `Compare Images` SHALL smooth both grayscale images with the same Gaussian blur before computing the SSIM score, so fine-grained noise contributes less to the score.

#### Scenario: Sensor noise is reduced by blur
- **WHEN** a photo is compared with a copy that has ±3 levels of random noise, using a `threshold` between the blurred and unblurred scores
- **THEN** the comparison passes with `blur=True` and fails without it

### Requirement: Block-based SSIM check
With `block_based_ssim=True`, `Compare Images` SHALL split the SSIM map into square blocks of `block_size` pixels (default 32; edge blocks may be smaller) and fail when any block's score (1 − mean SSIM over the block) exceeds `threshold`, even if the global score is within it.

#### Scenario: Local change hidden in the global score is caught
- **WHEN** an A4 page at 200 dpi differs only by one added word, compared with `threshold=0.002`
- **THEN** `Compare Images` passes without `block_based_ssim` and fails with `block_based_ssim=True`

#### Scenario: Block size is configurable
- **WHEN** `block_based_ssim=True` and `block_size=64` are given
- **THEN** blocks of 64×64 pixels are evaluated, and the worst block score and block size are logged

#### Scenario: Invalid block size is rejected
- **WHEN** `block_based_ssim=True` and `block_size=0` are given
- **THEN** `Compare Images` fails with an error naming `block_size`

### Requirement: Anti-correlated blocks fail
Block scores SHALL keep the sign of SSIM: a block whose mean SSIM is negative SHALL score above 1 and fail for any valid `threshold`.

#### Scenario: Inverted block fails
- **WHEN** the candidate equals the reference except that one 32×32 block of fine detail is colour-inverted, compared with `block_based_ssim=True` and `threshold=0.5`
- **THEN** `Compare Images` fails with `The compared images are different.`

### Requirement: Movement tolerance
`Compare Images` SHALL accept `move_tolerance` (non-negative integer pixels, default none = disabled). When the other checks fail, the comparison SHALL pass only if every differing region is found in the candidate at a Euclidean distance of at most `move_tolerance` px from its reference position.

#### Scenario: Shift within tolerance passes
- **WHEN** a rendered page is compared with the same page shifted by 2 px, with `move_tolerance=3`
- **THEN** `Compare Images` passes

#### Scenario: Shift beyond tolerance fails
- **WHEN** the same pair is compared with `move_tolerance=1`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Disabled by default
- **WHEN** the 2 px shifted pair is compared without `move_tolerance`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Invalid tolerance is rejected
- **WHEN** `move_tolerance=-2` is given
- **THEN** `Compare Images` fails with an error naming `move_tolerance`

### Requirement: Moved content must match at the found offset
A region SHALL count as moved only if it is found at a non-zero offset and, at that offset, at most 1% of its pixels differ in any colour channel by more than 20. Content that changed in place SHALL NOT pass as movement.

#### Scenario: Fill colour change is not movement
- **WHEN** a button image is compared with the same button with a different fill colour, with `move_tolerance=5`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Border change is not movement
- **WHEN** a button image is compared with the same button with a darker, thicker border, with `move_tolerance=5`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: Subtle in-place recolour is not movement
- **WHEN** a rendered page is compared with a version whose button or icon colour changed by at most 20 levels per channel (best match at the original position), with `move_tolerance=3`
- **THEN** `Compare Images` fails with `The compared images are different.`

#### Scenario: True shift leaves a small residual
- **WHEN** a region moved by 2 px and only content entering the region's border differs at the found offset
- **THEN** the residual stays within 1%, and the region counts as moved

### Requirement: Unlocatable regions fail
When a differing region cannot be located in the candidate, because no sufficiently close match exists within the search range, the region has no contrast, or it is too small to search, movement tolerance SHALL NOT pass the comparison.

#### Scenario: New content is not movement
- **WHEN** the candidate contains a text block that is absent from the reference, with `move_tolerance=5`
- **THEN** `Compare Images` fails with `The compared images are different.`

### Requirement: Movement result is independent of OpenCV major version
The movement decision SHALL be the same with OpenCV 4.x and 5.x for the same inputs, including exact matches.

#### Scenario: Exact match on OpenCV 5
- **WHEN** a 2 px shifted pair is compared with `move_tolerance=3` on OpenCV 5.x
- **THEN** `Compare Images` passes, as it does on OpenCV 4.x

### Requirement: Movement analysis is logged
When movement tolerance is evaluated, `Compare Images` SHALL log, for each differing region, its position and size and either the measured distance and tolerance, or the reason it was rejected.

#### Scenario: Log names distance per region
- **WHEN** a 2 px shifted pair passes with `move_tolerance=3`
- **THEN** the log contains each region's rectangle and its measured distance, stated as within the 3 px tolerance

#### Scenario: Log names rejected region
- **WHEN** a fill colour change fails with `move_tolerance=5`
- **THEN** the log names the rejected region and states that it could not be matched as moved content
