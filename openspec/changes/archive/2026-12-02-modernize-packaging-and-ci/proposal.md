# Proposal

## Why

`robotframework-imagecompare` cannot be installed on any Python released since October 2023 (D1): 0.2.0 declares `python = ">=3.8,<3.12"`, and 0.1.2 pins `scikit-image<0.20`, `numpy<2` and the sdist-only `imutils`, so `pip install` on 3.13 ends in `ResolutionImpossible` (E7). The repository also has no CI, no unit tests, and a library version (`ROBOT_LIBRARY_VERSION = 0.2`) that does not match the package version (`0.2.0`) (D20). Every other 0.3.0 change needs a test harness and a CI matrix to land safely, so this change comes first.

## What Changes

- Finish the PEP 621 metadata that the uv migration (PR #5, merged: hatchling backend, PEP 735 `dev` group, committed `uv.lock`, `uv publish` workflow) introduced: `requires-python = ">=3.11"` with no upper cap, lower bounds only on dependencies, and ruff in the `dev` group. uv manages environments, the lockfile, builds and publishing. **BREAKING**: Python 3.8, 3.9 and 3.10 (all end of life; 3.10 since October 2026) are no longer supported; 0.2.x stays on PyPI for them. Supported and tested: 3.11–3.15.
- Single-source the version: the distribution version, `ImageCompare.__version__` and `ROBOT_LIBRARY_VERSION` (shown by libdoc) are always the same string.
- Add a pytest unit-test scaffold (`utest/`) with generated image fixtures (no new binary blobs), and keep `atest/` as the Robot acceptance suite.
- Add quality gates: ruff, a keyword-signature baseline test (libdoc JSON snapshot) that fails when a keyword's name, arguments, types or defaults change without the snapshot being updated, and a coverage floor.
- Add GitHub Actions: Linux on Python 3.11–3.15, Windows and macOS on one Python version, one job on OpenCV 4.x and one on 5.x, a wheel-only install check, Dependabot, the existing `uv publish` trusted-publisher workflow extended to version tags, and libdoc published to GitHub Pages at the existing URL.
- Remove documentation claims for unsupported features (D15): `.pdf` inputs and `contains_barcodes` in the `Compare Images` docstring, and the "Compare two PDF Documents" README example. Regenerate `docs/README.md` from the module docstring as `tasks.py` already does.

Related changes: `replace-scikit-image-with-opencv-ssim` owns the runtime-dependency list (removing scikit-image and imutils). The wheel-only CI check added here allows `imutils` to build from source until that change removes it.

## Capabilities

### New Capabilities
- `packaging`: how the library is distributed: supported Python versions, installation from binary wheels, the library version reported to users, and documentation that matches what the library supports.

### Modified Capabilities
- None (no main specs exist yet).

## Impact

- Files: `pyproject.toml` (rewritten), `ImageCompare/__init__.py`, new `ImageCompare/version.py`, `ImageCompare/imagecompare.py` (version constant, docstring only), `tasks.py`, `docs/README.md`, `docs/imagecompare.html` (removed; published by CI instead), new `utest/`, `.github/workflows/*.yml`, `.github/dependabot.yml`, `.gitignore`.
- Build: Poetry is already gone after the uv migration; contributors use `uv sync` / `uv run`, CI uses `uv sync --locked`. `pip install .` keeps working with hatchling.
- Release process: PyPI publishing already uses the registered GitHub trusted publisher (`python-publish.yml`, environment `pypi`); the repository owner must still set GitHub Pages to deploy from Actions.
- No change to keyword behaviour.
