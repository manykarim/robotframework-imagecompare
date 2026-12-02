# Spec Delta

## Purpose

Defines what ImageCompare writes to the Robot Framework log for a comparison (screenshots, their files and links, highlighted difference regions and a diagnostic summary), so that a user can see why a comparison failed without re-running it.

## ADDED Requirements

### Requirement: Screenshots can be embedded in the log
When `embed_screenshots` is enabled, either at import or through `Set Embed Screenshots`, every screenshot the library logs SHALL be embedded in the log as a base64 data URI with the MIME type of the screenshot format. In that mode the library SHALL NOT write screenshot files.

#### Scenario: Embedded JPEG screenshot
- **WHEN** the library is imported with `embed_screenshots=True` and `Compare Images` fails
- **THEN** the log contains image elements whose source starts with `data:image/jpeg;base64,`
- **AND** no screenshot directory is created next to the log file

#### Scenario: Embedded PNG screenshot
- **WHEN** the library is imported with `embed_screenshots=True    screenshot_format=png` and `Compare Images` fails
- **THEN** the log contains image elements whose source starts with `data:image/png;base64,`

#### Scenario: Default writes files
- **WHEN** the library is imported without `embed_screenshots` and `Compare Images` fails
- **THEN** screenshot files are written and linked as before

### Requirement: Screenshot directory is configurable
When screenshots are not embedded, the library SHALL write screenshot files into the directory set by `screenshot_dir`, at import or through `Set Screenshot Dir`. The default is `screenshots`. A relative directory SHALL resolve against the log file's directory and be linked relatively. An absolute directory SHALL be used as given and linked with a `file:` URI. Missing directories SHALL be created.

#### Scenario: Relative directory
- **WHEN** the library is imported with `screenshot_dir=img/compare` and `Compare Images` fails
- **THEN** the screenshot files exist under `<log dir>/img/compare/`
- **AND** the log links them as `img/compare/<file name>`

#### Scenario: Absolute directory
- **WHEN** a test calls `Set Screenshot Dir` with an absolute path that does not exist yet, and `Compare Images` then fails
- **THEN** the directory is created, the screenshot files are written into it, and the log links them with `file:` URIs that resolve to those files
