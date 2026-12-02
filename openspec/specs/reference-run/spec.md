# reference-run Specification

## Purpose

Defines reference-run mode: how users switch it on or off, and when `Compare Images` creates or replaces a reference image from the candidate instead of failing, without false passes or needless rewrites.

## Requirements

### Requirement: Reference-run mode follows Robot Framework truth rules
Reference-run mode SHALL be on only when its controlling value is true by Robot Framework's rules. `False`, `false`, `no`, `off`, `0`, `none`, empty strings and unset variables SHALL mean off.

#### Scenario: String False does not overwrite the reference
- **WHEN** `${REFERENCE_RUN}` is the string `False` and `Compare Images` compares a copy of `Beach_left.jpg` (as reference) with `Beach_right.jpg`
- **THEN** the keyword fails with `The compared images are different.` and the reference file is unchanged

#### Scenario: Variable unset
- **WHEN** `${REFERENCE_RUN}` is not defined
- **THEN** reference-run mode is off

### Requirement: Explicit reference-run setting overrides the variable
The library SHALL accept a `reference_run` import argument, default `None`, and provide a `Set Reference Run` keyword taking a boolean. When the setting is `None`, `${REFERENCE_RUN}` decides. When it is true or false, it SHALL take precedence over `${REFERENCE_RUN}` for later comparisons in the library instance's scope.

#### Scenario: Import argument wins over the variable
- **WHEN** the library is imported with `reference_run=False` and `${REFERENCE_RUN}` is `True`
- **THEN** a differing comparison fails and the reference is not replaced

#### Scenario: Keyword switches reference-run mode on
- **WHEN** `Set Reference Run    True` is called and `${REFERENCE_RUN}` is not set
- **THEN** a following `Compare Images` with a differing candidate replaces the reference and passes

### Requirement: Missing reference is created during a reference run
When reference-run mode is on and the reference image does not exist, `Compare Images` SHALL copy the candidate to the reference path, creating missing parent directories, log a warning naming the reference, and pass.

#### Scenario: Reference created in a new directory
- **WHEN** reference-run mode is on and `Compare Images    ${TEMPDIR}/new_dir_x/ref_missing.png    Beach_left.png` is called and `new_dir_x` does not exist
- **THEN** the keyword passes and `${TEMPDIR}/new_dir_x/ref_missing.png` exists with the candidate's content

### Requirement: Missing reference fails outside a reference run
When reference-run mode is off and the reference image does not exist, `Compare Images` SHALL fail with an error that names the missing reference path and explains how to create it with a reference run. No file SHALL be written.

#### Scenario: Missing reference without reference run
- **WHEN** reference-run mode is off and the reference path does not exist
- **THEN** the keyword fails with a message containing `The reference file does not exist` and the path, and mentioning `REFERENCE_RUN`

### Requirement: Existing reference is replaced only when the images differ
When reference-run mode is on and the reference exists, `Compare Images` SHALL first compare the images with all given options (masks, threshold). It SHALL replace the reference with the candidate and pass only if the comparison would fail. If the comparison passes, the reference file SHALL NOT be written.

#### Scenario: Differing candidate replaces the reference
- **WHEN** reference-run mode is on and the candidate differs beyond the threshold
- **THEN** the reference file now has the candidate's content, a warning naming the reference says it differed and was replaced, and the keyword passes

#### Scenario: Identical candidate leaves the reference untouched
- **WHEN** reference-run mode is on and the candidate is identical to the reference
- **THEN** the keyword passes and the reference file's content and modification time are unchanged

#### Scenario: Difference within threshold does not promote
- **WHEN** reference-run mode is on, `threshold=0.05` and the difference score is 0.018
- **THEN** the keyword passes and the reference file is not written

#### Scenario: Different dimensions are promoted
- **WHEN** reference-run mode is on and the candidate has different dimensions from the reference
- **THEN** the reference is replaced with the candidate and the keyword passes

### Requirement: Reference runs never bypass input errors
A reference run SHALL NOT promote when the candidate file is missing or when the masks are invalid. These errors SHALL fail the keyword the same way as outside a reference run.

#### Scenario: Missing candidate during a reference run
- **WHEN** reference-run mode is on and the candidate file does not exist
- **THEN** the keyword fails with a message containing `The candidate file does not exist` and no reference file is written

#### Scenario: Invalid mask during a reference run
- **WHEN** reference-run mode is on and an unknown mask `type` is given
- **THEN** the keyword fails with the mask error and the reference file is unchanged
