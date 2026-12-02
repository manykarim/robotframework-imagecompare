# template-search Specification

## Purpose

Lets a test verify that a smaller template image (a logo, button or icon) appears somewhere in a larger image, and returns where it was found, regardless of the rest of the image's layout.

## Requirements

### Requirement: Template is located in the image
The keyword `Image Should Contain Template` SHALL search `template` in `image` at its original scale and pass when the best match's normalised squared difference is at most `threshold` (default 0.0). Matches within 1e-6 of the threshold SHALL count as found, so exact matches pass on every supported OpenCV version.

#### Scenario: Exact crop is found with the default threshold
- **WHEN** `Image Should Contain Template` is called with `Beach_left.jpg` and a template cut out of it without changes
- **THEN** the keyword passes with threshold 0.0 on both OpenCV 4.x and OpenCV 5.x

#### Scenario: Template not present
- **WHEN** `Image Should Contain Template` is called with `Beach_left.jpg` and a template cut out of `Farm_left.jpg`
- **THEN** the keyword fails with a message starting `The Template was not found in the Image.` that includes the best match confidence

#### Scenario: Slightly different template within threshold
- **WHEN** the template is a JPEG re-encoded crop of the image, its best-match difference is 0.002 and the keyword is called with `threshold=0.01`
- **THEN** the keyword passes

### Requirement: Match location and confidence are returned
On success, the keyword SHALL return a dictionary with `pt1` (the top-left corner as x, y), `pt2` (top-left plus template width and height) and `confidence` (1 minus the normalised squared difference), all in the image's pixel coordinates.

#### Scenario: Returned coordinates
- **WHEN** the template is the 100×50 px region of the image with its top-left corner at x=200, y=120
- **THEN** the keyword returns `pt1` = (200, 120), `pt2` = (300, 170) and a `confidence` of at least 0.999999

### Requirement: Template can be cropped before searching
The keyword SHALL accept `tpl_crop_x1`, `tpl_crop_y1`, `tpl_crop_x2` and `tpl_crop_y2` and, when they are given, search only the template region from (x1, y1) inclusive to (x2, y2) exclusive. Coordinates are template pixels. The crop arguments SHALL be given all together or not at all, with x1 < x2 and y1 < y2, inside the template. Otherwise the keyword SHALL fail with an error naming the crop arguments.

#### Scenario: Cropped template is found
- **WHEN** the template is a crop of the image with a 10 px foreign border, and the keyword is called with crop coordinates that remove the border
- **THEN** the keyword passes and `pt1`/`pt2` describe the location of the cropped region in the image

#### Scenario: Incomplete crop
- **WHEN** the keyword is called with only `tpl_crop_x1` and `tpl_crop_y1`
- **THEN** the keyword fails with an error that names the crop arguments

#### Scenario: Crop outside the template
- **WHEN** the keyword is called with `tpl_crop_x2` larger than the template width
- **THEN** the keyword fails with an error that names the crop arguments

### Requirement: Invalid inputs are rejected
The keyword SHALL fail with a clear error when the image or template file does not exist or can't be read, when the template (after cropping) is larger than the image in either dimension, or when `threshold` is not a number between 0.0 and 1.0.

#### Scenario: Template larger than image
- **WHEN** the template is 500×500 px and the image is 450×450 px
- **THEN** the keyword fails with an error stating both sizes

#### Scenario: Missing template file
- **WHEN** the template path does not exist
- **THEN** the keyword fails with an error containing that path

#### Scenario: Threshold out of range
- **WHEN** the keyword is called with `threshold=2`
- **THEN** the keyword fails with an error containing `threshold`

### Requirement: Template search evidence is logged
The keyword SHALL log the image with the best match location outlined (green when found, red when not), together with the confidence, whenever the search fails or `take_screenshots` is enabled. A passing search with `take_screenshots` disabled SHALL log only the confidence and location as text.

#### Scenario: Failed search logs evidence
- **WHEN** the keyword fails with `take_screenshots=False`
- **THEN** the log contains a screenshot with the best candidate outlined in red and the best confidence

#### Scenario: Passing search with screenshots
- **WHEN** the keyword passes with `take_screenshots=True`
- **THEN** the log contains a screenshot with the match outlined in green

#### Scenario: Passing search without screenshots
- **WHEN** the keyword passes with `take_screenshots=False`
- **THEN** no screenshot is logged and an INFO message reports the location and confidence
