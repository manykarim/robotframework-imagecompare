# packaging Specification

## Purpose

Defines how ImageCompare is distributed: which Python versions it supports, how it installs, which version it reports, and that its published documentation only describes features the library supports.

## Requirements

### Requirement: Supported Python versions
The package SHALL declare support for CPython 3.11 and every later version, with no upper version cap, and SHALL be installable and importable on every CPython version from 3.11 up to the newest stable release. CPython versions past their end of life SHALL NOT be supported.

#### Scenario: Install on a current Python
- **WHEN** a user runs `pip install robotframework-imagecompare` on CPython 3.13
- **THEN** the latest release is selected and installed, and `Library    ImageCompare` imports in a Robot Framework suite

#### Scenario: Install on an end-of-life Python
- **WHEN** a user runs `pip install robotframework-imagecompare` on CPython 3.10
- **THEN** pip does not select this release and falls back to the newest 0.2.x release

#### Scenario: Install on the newest stable Python
- **WHEN** a user runs `pip install robotframework-imagecompare` on CPython 3.15
- **THEN** the latest release and all its dependencies install from binary wheels, and `Library    ImageCompare` imports in a Robot Framework suite

#### Scenario: No upper cap
- **WHEN** the published package metadata is inspected
- **THEN** `Requires-Python` is `>=3.11` and has no upper bound

### Requirement: Installation from binary wheels
The package SHALL be published as a pure-Python wheel and an sdist, and SHALL be installable together with all its runtime dependencies from binary wheels only, without compiling anything, on Linux, Windows and macOS for every supported Python version.

#### Scenario: Wheel-only installation
- **WHEN** a user runs `pip install --only-binary=:all: robotframework-imagecompare` on a supported Python and platform
- **THEN** the installation succeeds without building any package from source

### Requirement: Consistent library version
The library version reported to Robot Framework (shown in libdoc output) SHALL be exactly the same string as the installed distribution version.

#### Scenario: Libdoc shows the package version
- **WHEN** keyword documentation is generated with `python -m robot.libdoc ImageCompare` for an installed release `0.3.0`
- **THEN** the documented library version is `0.3.0`

#### Scenario: Version available when running from source
- **WHEN** the library is imported from a source checkout that is not installed
- **THEN** it reports the same version as declared for the next release, not an empty or placeholder value

### Requirement: Documentation describes only supported features
The keyword documentation and the README SHALL NOT describe inputs or options the library does not support, such as PDF input files or barcode detection.

#### Scenario: No PDF or barcode claims
- **WHEN** a user reads the `Compare Images` keyword documentation or the README
- **THEN** neither mentions `.pdf` inputs, PDF document comparison or a `contains_barcodes` option

#### Scenario: README matches the library docstring
- **WHEN** the README is regenerated from the library's module documentation
- **THEN** the committed `docs/README.md` is unchanged

### Requirement: Minimal runtime dependencies
The package SHALL require only `opencv-python-headless`, `numpy` and `robotframework` at runtime, and SHALL NOT require scikit-image, scipy or imutils.

#### Scenario: Fresh installation
- **WHEN** the package is installed into an empty virtual environment
- **THEN** the only installed distributions besides the installer tools are `robotframework-imagecompare`, `opencv-python-headless`, `numpy` and `robotframework`

#### Scenario: Library works without scikit-image
- **WHEN** `Compare Images` runs in an environment where scikit-image and imutils are not installed
- **THEN** the keyword works and returns the same results as with them installed
