# comparison-masks Specification

## Purpose

Defines how users exclude regions of an image from comparison: the accepted mask inputs, the mask format shared with DocTest, unit conversion, validation, and how masks are applied to both images.

## Requirements

### Requirement: Mask argument accepts JSON, Robot data structures and shorthand
`Compare Images` SHALL accept the `mask` argument as a JSON string (one object or a list), a dictionary, a list of dictionaries, or the shorthand `location:percent[;location:percent...]`. Each shorthand part becomes an area mask on all pages. Empty or `None` means no mask.

#### Scenario: Masks given as Robot dictionaries
- **WHEN** `mask` is a list of two dictionaries created with `Create Dictionary`, one for the top 10% and one for the bottom 10%
- **THEN** both areas are masked and `Beach_left.png` compared with `Beach_date.png` passes

#### Scenario: Masks given as shorthand
- **WHEN** `Compare Images    Beach_left.png    Beach_date.png    mask=top:10;bottom:10` is called
- **THEN** the top and bottom 10% are masked and the keyword passes

#### Scenario: Mask given as a single JSON object
- **WHEN** `mask={"type": "area", "location": "top", "percent": 10}` is given
- **THEN** the top 10% of both images is masked

### Requirement: Placeholder file accepts a path or mask data
`Compare Images` SHALL accept `placeholder_file` as the path of a UTF-8 JSON file holding one mask object or a list of them, or directly as a dictionary or list. When both `placeholder_file` and `mask` are given, the masks from both SHALL be applied.

#### Scenario: Placeholder file from the existing suite
- **WHEN** `placeholder_file=atest/testdata/area_mask.json` (top and bottom 10%, `"page": "all"`) is given for `Beach_left.png` vs `Beach_date.png`
- **THEN** the keyword passes, as it does in ImageCompare 0.2.0

#### Scenario: File and inline mask combined
- **WHEN** `placeholder_file` masks the top 10% and `mask=bottom:10` is also given
- **THEN** both the top and bottom areas are masked

### Requirement: Mask page selection for single-page images
A mask's `page` SHALL be an integer, a numeric string or `"all"` (case-insensitive). If `page` is omitted, it means `"all"`. Masks for `"all"` or page 1 SHALL be applied. Masks for any other page number SHALL be skipped without error, because images have exactly one page.

#### Scenario: Page given as string, as in the README
- **WHEN** a mask list contains `{"page": "1", "type": "area", "location": "top", "percent": 10}` and `{"page": "all", "type": "area", "location": "bottom", "percent": 10}`
- **THEN** both masks are applied and no `TypeError` is raised

#### Scenario: Mask for another page is skipped
- **WHEN** a coordinates mask has `"page": 2`
- **THEN** it is not applied to the image and the comparison runs as if the mask were absent

### Requirement: Area masks cover a percentage of one image edge
An area mask (`"type": "area"`) SHALL cover `percent` (0–100, default 10) of the image height for `location` `top` or `bottom`, or of the image width for `left` or `right`, across the full other dimension. The size is computed from the reference image's dimensions.

#### Scenario: Top area of a 450 px high image
- **WHEN** an area mask with `"location": "top", "percent": 10` is applied to a 450 px high image
- **THEN** rows 0 to 44 are covered, plus the mask margin

### Requirement: Coordinates masks support physical units
A coordinates mask (`"type": "coordinates"`) SHALL define a rectangle with `x`, `y`, `width` and `height` in `unit` `px` (default), `mm`, `cm`, `pt` or `in`. Physical units SHALL be converted with the effective DPI and rounded to whole pixels once, after conversion.

#### Scenario: Exact millimetre conversion
- **WHEN** a coordinates mask has `"x": 25.4, "y": 0, "width": 25.4, "height": 10, "unit": "mm"` and the effective DPI is 200
- **THEN** the rectangle starts at x = 200 px and is 200 px wide

#### Scenario: Points at the default DPI
- **WHEN** a coordinates mask uses `"unit": "pt"` and no DPI is configured
- **THEN** one point equals one pixel

### Requirement: Invalid mask definitions fail with a clear error
The keyword SHALL fail with an error that names the offending mask or file, and SHALL NOT compare, when: the mask `type` is not `area` or `coordinates`; an area `location` is not top/bottom/left/right; `percent` is outside 0–100; `unit` is unsupported; `page` is not an integer or `"all"`; a coordinates key is missing; a mask entry is not an object; the mask string is neither JSON nor valid shorthand; the placeholder file is missing or not valid JSON.

#### Scenario: Missing placeholder file
- **WHEN** `placeholder_file=/nonexistent.json` is given
- **THEN** the keyword fails with an error containing `Placeholder file does not exist` and the path

#### Scenario: Unknown mask type
- **WHEN** `mask={"type": "areaa", "location": "top", "percent": 10}` is given
- **THEN** the keyword fails with an error containing `Unsupported mask type` and `areaa`

#### Scenario: Unknown location
- **WHEN** an area mask has `"location": "middle"`
- **THEN** the keyword fails with an error naming the mask and listing the valid locations

#### Scenario: Percent out of range
- **WHEN** an area mask has `"percent": 150`
- **THEN** the keyword fails with an error stating that percent must be between 0 and 100

#### Scenario: Placeholder file with invalid JSON
- **WHEN** the placeholder file contains `[{"type": "area",`
- **THEN** the keyword fails with an error that names the file and says it is not valid JSON

### Requirement: Masks are applied identically to both images
Each mask rectangle SHALL be filled with the same solid colour on both the reference and the candidate image, extended by a 5 px margin on every side, before comparison. Masks SHALL be drawn on copies, so the loaded images are never modified.

#### Scenario: Difference inside a masked area is ignored
- **WHEN** the only difference between two images lies inside a masked rectangle
- **THEN** the comparison passes

#### Scenario: Difference just outside the margin is detected
- **WHEN** a difference lies 6 px or more outside a mask rectangle
- **THEN** the comparison fails with `The compared images are different.`

#### Scenario: Loaded images stay unmasked
- **WHEN** a masked comparison has finished
- **THEN** the image data loaded for that comparison still holds the original pixels in the masked area
