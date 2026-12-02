# image-loading Specification

## Purpose

Defines how ImageCompare reads reference and candidate image files and normalises them into comparable 8-bit colour images, and which errors it reports when a file cannot be used.

## Requirements

### Requirement: Non-ASCII file paths
The library SHALL read reference and candidate images from any path that the operating system can open, including paths with non-ASCII characters on Windows.

#### Scenario: Umlaut in the directory name on Windows
- **WHEN** `Compare Images` is called on Windows with `C:\tmp\Bestätigung\reference.png` and an identical `C:\tmp\Bestätigung\candidate.png`
- **THEN** both files are read and the keyword passes

### Requirement: Transparent images are composited onto white
Images with an alpha channel SHALL be composited onto a white background before comparison, so the stored colour of fully transparent pixels does not affect the result.

#### Scenario: Different hidden colours under full transparency
- **WHEN** two PNG images have identical visible content, but their fully transparent pixels store black in one file and red in the other
- **THEN** `Compare Images` passes with the default threshold

#### Scenario: Opaque RGBA screenshot unchanged
- **WHEN** a PNG with an alpha channel that is fully opaque everywhere is compared with the same pixels saved without alpha
- **THEN** `Compare Images` passes, and the difference score against any other image is the same as in ImageCompare 0.2.0

#### Scenario: Semi-transparent pixels
- **WHEN** a pixel has colour (0, 0, 0) and 50% opacity
- **THEN** it is compared as mid-gray (127 or 128 per channel)

### Requirement: Grayscale and 16-bit images keep their 0.2.0 conversion
Grayscale images and images with 16 bits per channel that have no alpha channel SHALL be converted to 8-bit colour exactly as ImageCompare 0.2.0 converted them, so their difference scores do not change.

#### Scenario: 16-bit PNG
- **WHEN** a 16-bit RGB PNG is compared with another 16-bit RGB PNG
- **THEN** the difference score equals the score ImageCompare 0.2.0 reports for the same pair

#### Scenario: Grayscale PNG against its colour copy
- **WHEN** a grayscale PNG is compared with the same image saved as 8-bit RGB with equal channels
- **THEN** `Compare Images` passes

### Requirement: EXIF orientation is applied
Images without an alpha channel that carry an EXIF orientation tag SHALL be compared in their displayed orientation, as in ImageCompare 0.2.0.

#### Scenario: Rotated JPEG against a pre-rotated copy
- **WHEN** a JPEG stored landscape with EXIF orientation 6 (rotate 90°) is compared with the same photo stored portrait without an orientation tag
- **THEN** the images have the same dimensions and the comparison does not fail on a dimension mismatch

### Requirement: Missing file errors
When the reference or the candidate file does not exist, `Compare Images` SHALL fail with a message starting with `The reference file does not exist: <path>` or `The candidate file does not exist: <path>` respectively. A missing reference during a reference run is handled by the reference-run rules instead (outside a reference run, the reference-run capability adds a hint on how to create it).

#### Scenario: Missing candidate
- **WHEN** `Compare Images` is called with an existing reference and a candidate path that does not exist
- **THEN** the keyword fails with `The candidate file does not exist: <candidate path>`

#### Scenario: Missing reference outside a reference run
- **WHEN** `Compare Images` is called with a reference path that does not exist and no reference run is active
- **THEN** the keyword fails with a message starting with `The reference file does not exist: <reference path>`

### Requirement: Unreadable file errors
When a file exists but cannot be decoded as an image (empty, truncated, corrupt or another file type), `Compare Images` SHALL fail with an assertion error that names the file and says that it could not be read as an image.

#### Scenario: Empty file
- **WHEN** the candidate is a 0-byte file named `candidate.png`
- **THEN** the keyword fails with a message containing the candidate path and stating that no image could be read from it

#### Scenario: Text file with an image extension
- **WHEN** the reference is a text file named `reference.jpg`
- **THEN** the keyword fails with a message containing the reference path and stating that no image could be read from it
