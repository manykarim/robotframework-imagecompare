# comparison-logging Specification

## Purpose

Defines what ImageCompare writes to the Robot Framework log for a comparison (screenshots, their files and links, highlighted difference regions and a diagnostic summary), so that a user can see why a comparison failed without re-running it.

## Requirements

### Requirement: Screenshot format validation
The library SHALL accept `jpg`, `jpeg` and `png` as `screenshot_format`, case-insensitively and with or without a leading dot, treating `jpeg` as `jpg`. Any other value SHALL make the library import fail with an error that names `screenshot_format` and the rejected value.

#### Scenario: Unsupported format is rejected
- **WHEN** the library is imported with `screenshot_format=gif`
- **THEN** the import fails with an error containing `screenshot_format` and `gif`

#### Scenario: jpeg alias is accepted
- **WHEN** the library is imported with `screenshot_format=JPEG` and a comparison logs a screenshot
- **THEN** the screenshot file has the `.jpg` extension and is a JPEG image

#### Scenario: png is honoured
- **WHEN** the library is imported with `screenshot_format=png` and a comparison logs a screenshot
- **THEN** the screenshot file has the `.png` extension and is a PNG image

### Requirement: Screenshot link matches the file on disk
Each screenshot file SHALL be written under the screenshot directory next to the log file (or the output directory when no log file is written), and the link in the log SHALL point at exactly that file. When `${PABOTQUEUEINDEX}` is set, its value followed by `-` SHALL prefix the file name both on disk and in the link. The link SHALL use double-quoted `href` and `src` attributes, because pabot's `--artifacts` option only rewrites double-quoted links to the files it copies into the merged output.

#### Scenario: Pabot run
- **WHEN** a comparison logs a screenshot while `${PABOTQUEUEINDEX}` is `3`
- **THEN** the file name on disk starts with `3-`
- **AND** the link and image source in the log reference that same relative path

#### Scenario: Pabot run with artifact copying
- **WHEN** the suite runs under `pabot --artifacts jpg,png --artifactsinsubfolders`
- **THEN** every screenshot link in the merged `output.xml` resolves, relative to the merged log, to an existing file

#### Scenario: Plain Robot run
- **WHEN** a comparison logs a screenshot and `${PABOTQUEUEINDEX}` is not set
- **THEN** the linked path resolves, relative to the log file, to an existing file

### Requirement: Screenshots are never upscaled in the log
Logged screenshots SHALL be displayed with a maximum width of 50% of the log width and their natural aspect ratio. They SHALL NOT be stretched beyond their natural size.

#### Scenario: Small screenshot
- **WHEN** a comparison of two 100×50 px images logs a screenshot
- **THEN** the image element in the log uses `max-width:50%` and does not set a fixed `width`

### Requirement: Screenshots are written to non-ASCII paths
Screenshot files SHALL be written correctly when the output directory path contains non-ASCII characters, on every supported operating system.

#### Scenario: Unicode output directory
- **WHEN** Robot Framework writes its log into a directory named `Ergebnisse_äöü_日本`
- **AND** a comparison logs a screenshot
- **THEN** the screenshot file exists in that directory's screenshot folder and is a readable image

### Requirement: Failed screenshot writes are reported
When a log screenshot cannot be written, the library SHALL log a warning naming the target path, SHALL NOT add a link to the missing file, and SHALL NOT change the comparison result.

#### Scenario: Screenshot directory not writable
- **WHEN** a failing comparison runs and the screenshot directory is read-only
- **THEN** the keyword still fails with `The compared images are different.`, a warning names the path that could not be written, and `log.html` contains no link to that path

### Requirement: Side-by-side image for different dimensions
When the reference and candidate have different dimensions, the library SHALL log one side-by-side image of both, padded with a neutral fill to the taller height, and SHALL fail with a message starting `The compared images have different dimensions:` followed by both shapes.

#### Scenario: Candidate is shorter than reference
- **WHEN** `Compare Images` compares a 450×450 reference with a 300×200 candidate
- **THEN** the keyword fails with a message starting `The compared images have different dimensions:`
- **AND** the log contains one side-by-side screenshot showing both images

### Requirement: Failure screenshots highlight difference regions
When a comparison fails on equal-size images, the library SHALL log a side-by-side image and a blended image. Each connected region of changed pixels SHALL be outlined by a rectangle on both images, and regions below a minimum area SHALL be omitted unless every region is below it.

#### Scenario: Large change is outlined
- **WHEN** `Compare Images` fails on two images that differ in one 40×40 px area
- **THEN** the side-by-side screenshot shows a rectangle around that area on both the reference and the candidate

#### Scenario: Only tiny changes
- **WHEN** `Compare Images` fails on two images whose only difference is a 3×3 px area
- **THEN** the side-by-side screenshot still shows a rectangle around that area

### Requirement: Difference image on request
When `show_diff` is enabled and a comparison of equal-size images fails, the library SHALL also log an image of the per-pixel difference between reference and candidate.

#### Scenario: show_diff enabled
- **WHEN** the library is imported with `show_diff=True` and `Compare Images` fails on equal-size images
- **THEN** the log contains a difference screenshot in addition to the side-by-side and blended screenshots

#### Scenario: show_diff disabled
- **WHEN** the library is imported with `show_diff=False` and `Compare Images` fails
- **THEN** no difference screenshot is logged

### Requirement: Screenshots of passing comparisons only on request
A passing comparison SHALL log a side-by-side screenshot only when `take_screenshots` is enabled. A failing comparison SHALL always log its screenshots.

#### Scenario: Passing comparison without take_screenshots
- **WHEN** `take_screenshots` is disabled and `Compare Images` passes
- **THEN** no screenshot is logged

#### Scenario: Passing comparison with take_screenshots
- **WHEN** `take_screenshots` is enabled and `Compare Images` passes
- **THEN** a side-by-side screenshot is logged

### Requirement: Diagnostic summary for every comparison
Every `Compare Images` call SHALL log an INFO message with the outcome, the difference score (1 − SSIM), the threshold in effect, the number of changed pixels and the elapsed time, or a statement that the images are pixel-identical or differ in dimensions. Nothing SHALL be written to standard output.

#### Scenario: Failing comparison
- **WHEN** `Compare Images` fails on `Beach_left.jpg` and `Beach_right.jpg` with threshold 0
- **THEN** the log contains an INFO message with the difference score, `threshold 0.0` and the number of changed pixels

#### Scenario: Identical images
- **WHEN** `Compare Images` compares an image with itself
- **THEN** the log contains an INFO message stating that the comparison passed, with either a difference score of 0 or a note that the images are pixel-identical
- **AND** nothing is printed to the console
