# packaging Specification

## Purpose

Defines how ImageCompare is distributed: which Python versions it supports, how it installs, which version it reports, and that its published documentation only describes features the library supports.

## Requirements

### Requirement: Minimal runtime dependencies
The package SHALL require only `opencv-python-headless`, `numpy` and `robotframework` at runtime, and SHALL NOT require scikit-image, scipy or imutils.

#### Scenario: Fresh installation
- **WHEN** the package is installed into an empty virtual environment
- **THEN** the only installed distributions besides the installer tools are `robotframework-imagecompare`, `opencv-python-headless`, `numpy` and `robotframework`

#### Scenario: Library works without scikit-image
- **WHEN** `Compare Images` runs in an environment where scikit-image and imutils are not installed
- **THEN** the keyword works and returns the same results as with them installed
