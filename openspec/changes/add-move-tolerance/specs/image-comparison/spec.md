# Spec Delta

## Purpose

Defines how `Compare Images` decides whether a reference image and a candidate image match, including which kinds of visual change it detects and which tolerances users can apply.

## ADDED Requirements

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
