# Design

## Context

- The uv migration (PR #5, merged to `main` as 58eb447) already replaced Poetry: `pyproject.toml` is PEP 621 with hatchling, still `requires-python = ">=3.8,<3.12"` with unpinned `scikit-image` and `imutils`; `pytest`, `invoke` and `coverage` are in `[dependency-groups] dev`; `uv.lock` is committed; `.github/workflows/python-publish.yml` (manual dispatch) runs the atests, `uv build` and `uv publish --trusted-publishing always` in environment `pypi`; the PyPI trusted publisher for it is registered. Its wheel and sdist match the published 0.2.0 apart from the SPDX license string and the wheel's license-file path.
- `ImageCompare/__init__.py` reads `__version__` from `importlib.metadata`, and leaves it undefined when the package is not installed. `ImageCompare/imagecompare.py` hard-codes `ROBOT_LIBRARY_VERSION = 0.2`; `CompareImage.py` has `ROBOT_LIBRARY_VERSION = 1.0`.
- `tasks.py` (invoke) has `atests`, `tests`, `libdoc` (writes `docs/imagecompare.html`) and `readme` (writes the module docstring to `docs/README.md`). The README links to `https://manykarim.github.io/robotframework-imagecompare/imagecompare.html`, served today from the committed `docs/imagecompare.html`.
- Tests: only `atest/Compare.robot` (4 tests) with photo fixtures in `atest/testdata/`. No unit tests, no CI.
- The prototype and experiments on `claude/imagecompare-doctestlibrary-sync-ig1rtj` show that the target dependency set (opencv-python-headless, numpy, robotframework) installs from wheels on 3.13, and that template matching behaves differently on OpenCV 4 and 5 (E6). That is why the CI matrix covers both.

## Goals / Non-Goals

**Goals:**
- A build that any later 0.3.0/0.4.0 change can rely on: unit tests, acceptance tests, lint and API snapshot run on every PR.
- One place to bump the version.
- Releases without stored PyPI tokens.

**Non-Goals:**
- Changing runtime dependencies (owned by `replace-scikit-image-with-opencv-ssim`) or keyword behaviour.
- Porting the experiment suite (`expected_behaviour.robot`); each behaviour change brings its own tests.
- Type checking with mypy: optional later; it is not needed to unblock 0.3.0.

## Decisions

### Tooling: uv for environments, lockfile, builds and publishing; hatchling as backend
Already in place from the uv migration and identical to DocTest's setup, so one workflow serves both repositories. Hatchling stays the build backend (small, standards-based; `pip install .` keeps working). `uv.lock` is committed and CI runs `uv sync --locked`, so every job tests the same resolution; the lock is a development artifact only and never constrains users of the published package. *Alternative:* the `uv_build` backend needs extra configuration because the import package `ImageCompare` doesn't match the distribution name, and DocTest uses hatchling.

Dependencies get lower bounds only (`opencv-python-headless>=4.8`, `numpy>=1.26`, `robotframework>=6`), no upper caps unless a known break exists (E6 shows OpenCV 5 is fine for SSIM). While this change is applied before `replace-scikit-image-with-opencv-ssim`, `scikit-image` and `imutils` stay in the list without bounds, except that Python 3.15 needs `scikit-image>=0.27.0rc1; python_version >= "3.15"` (with `scikit-image; python_version < "3.15"`): 0.26.0 has no cp315 wheels and pip only picks a pre-release when the specifier names one. DocTest uses the same pin. The marker goes away with scikit-image. As applied, the lock needed two more floors for Python 3.15: uv picks one version across the whole range when it can, so `uv.lock` kept NumPy 2.4.x and SciPy 1.17.x (the last releases with cp311 wheels) for every Python, and neither has cp315 wheels. `numpy>=2.5.2; python_version >= "3.15"` is a runtime dependency (as in DocTest, it also helps downstream uv locks). `scipy>=1.18.1; python_version >= "3.15"` is a lock-only `[tool.uv] constraint-dependencies` entry, because SciPy is only a transitive dependency of scikit-image and goes away with it. Verified: `uv sync --locked` + `invoke tests` pass on 3.11 and 3.15, and 3.12–3.14 install every compiled package from wheels. Dev tools (`pytest`, `coverage`, `ruff`, `invoke`) go into a PEP 735 `[dependency-groups] dev`, installed by `uv sync` (the `dev` group is a default group) or `pip install --group dev` (pip ≥ 25.1). Tasks run through `uv run invoke …`.

### Single-source version in `ImageCompare/version.py`
`version.py` holds `__version__ = "0.3.0"`. Hatch reads it (`[tool.hatch.version] path`), `__init__.py` re-exports it, and `ImageCompare.ROBOT_LIBRARY_VERSION = __version__`. This works from a source checkout too (`--pythonpath .` in atest), which `importlib.metadata` does not. A separate module avoids the circular import between `__init__.py` and `imagecompare.py`. The stray `ROBOT_LIBRARY_VERSION = 1.0` in `CompareImage.py` is removed (that class is not a library).

### Test layout: `utest/` (pytest) and `atest/` (Robot)
The `utest`/`atest` split follows the Robot Framework convention that DocTest also uses. `utest/conftest.py` provides fixtures that draw images with NumPy/OpenCV into `tmp_path`, so later changes can add cases (RGBA, 16-bit, unicode paths, red/green pairs) without committing binaries. The scaffold starts with a smoke test (library imports, version consistency, README equals the docstring). `tasks.py` gets `utests`, `atests`, `lint` and `signature` tasks, and coverage combines both suites. The coverage floor starts at the measured value after this change and is raised as tests are added.

### Keyword-signature baseline
`utest/test_keyword_signatures.py` builds libdoc JSON in memory (`robot.libdocpkg.LibraryDocumentation(...).to_dictionary()`), keeps only the keyword names, argument names, kinds, types and defaults, and compares the result with `utest/keyword_signatures.json`. `invoke signature --update` rewrites the snapshot. Every later change that adds or changes keyword arguments updates the snapshot in the same PR, which makes API changes visible in review. *Alternative:* comparing full libdoc HTML is noisy (docstrings, timestamps).

### Ruff
`ruff check` and `ruff format --check` run in CI with a moderate rule set (`E`, `F`, `I`, `B`, `UP`). The legacy unused and star imports in `CompareImage.py`/`imagecompare.py` (D18) get temporary `per-file-ignores`, which `replace-scikit-image-with-opencv-ssim` removes when it deletes that code. Formatting the legacy modules is done once in its own commit so later diffs stay readable.

As applied: line length 120 and `target-version = "py311"`, matching DocTest. The legacy modules needed more temporary ignores than the unused/star imports: B015 is the D10 no-op format check, so fixing it here would change behaviour that `fix-screenshot-logging` owns. E722, B006, B905, E712, F811 and E501 (docstring tables) sit in code that later changes rewrite. Only behaviour-neutral auto-fixes were applied (import order, f-strings, `object` base class, `IOError` → `OSError` alias, unused `err` names). `include` is limited to Python files, because ruff also formats Python code blocks in Markdown. That would rewrite the generated `docs/README.md` (making its JSON example invalid) and the legacy code quoted in OpenSpec documents.

### CI matrix (GitHub Actions)
All jobs use `astral-sh/setup-uv` (SHA-pinned, as in DocTest) and run commands through `uv run --locked`.
- `test` job: ubuntu-latest × Python 3.11, 3.12, 3.13, 3.14, 3.15 (`uv sync --locked --python <v>`); plus windows-latest and macos-latest on 3.13. Runs `uvx ruff`, utest, atest and the signature test.
- `opencv` job: ubuntu, Python 3.13, two legs: `uv run --locked --with "opencv-python-headless<5"` and `--with "opencv-python-headless>=5"`, both running utest and atest.
- `wheels-only` job: `uv build`, then in a fresh `uv venv` `uv pip install --only-binary :all: --no-binary imutils dist/*.whl`. The `imutils` exception is temporary: `replace-scikit-image-with-opencv-ssim` deletes it after removing imutils, and from then on the job checks the wheel-only requirement in full.
- Python 3.16 is added once it is released and OpenCV publishes cp316 wheels (none exist for the 3.16 alpha); a Python version leaves the matrix and `requires-python` when it reaches end of life. Dependabot keeps the GitHub action versions current.

### Release and docs
- The existing `python-publish.yml` gains a `v*` tag trigger next to manual dispatch and a check that the tag equals `__version__`; it keeps `uv build` + `uv publish --trusted-publishing always` (OIDC, no API token in secrets).
- A `dry-run` dispatch input adds `--dry-run` to `uv publish`. The dry run cannot be checked on a fork: `uv publish --dry-run --trusted-publishing always` still exchanges the OIDC token with PyPI, and the trusted publisher only accepts this repository. It is verified with a dry-run dispatch on this repository instead, which uploads nothing. A dispatch run skips the tag check, so that check is verified locally against matching and mismatching tags; pushing a test tag would risk a real upload if the check were broken.
- `docs.yml` runs on release and manual dispatch: generates libdoc to `site/imagecompare.html` and deploys with `actions/deploy-pages`. The URL stays the same, so README links keep working. The committed `docs/imagecompare.html` is deleted so it can't go stale again.

### Documentation cleanup (D15)
Remove the `.pdf` and `contains_barcodes` rows from the `Compare Images` docstring and the PDF example from the module docstring, then run `invoke readme`. The reference-run row ("will always return passed") and the broken mask example are left to `fix-reference-run-semantics` and `robust-mask-handling`, which change that behaviour.

## Risks / Trade-offs

- [Dropping Python 3.8/3.9/3.10] → All are EOL (3.10 since October 2026); 0.2.x stays on PyPI, and `requires-python` makes pip select it automatically.
- [scikit-image pre-release on Python 3.15] → Only 3.15 users get 0.27.0rc1, and only until `replace-scikit-image-with-opencv-ssim` removes scikit-image; the SSIM equivalence tests run on 3.15 in CI, so a behaviour change in the release candidate would show up there.
- [NumPy 2.5 dropped Python 3.11] → 3.11 resolves NumPy 2.4.x; `numpy>=1.26` allows it, and the 3.11 CI leg covers it.
- [Pages source switch breaks the docs URL temporarily] → Enable "GitHub Actions" as the Pages source and run `docs.yml` once before deleting `docs/imagecompare.html` on `main`.
- [Trusted publisher bound to the workflow file name and environment] → It is registered for `python-publish.yml` / environment `pypi`; renaming either breaks publishing, so the release changes here extend that file instead of adding a new one.
- [OpenCV 5 wheels missing for some platform] → Only the dedicated `opencv` job requires 5.x; the main matrix takes whatever pip resolves.
- [Signature snapshot creates merge conflicts between parallel changes] → It is a small, sorted JSON file; regenerate it with `invoke signature --update` after rebasing.

## Cross-review (agy, plan mode, after the merge)

This change was merged (PRs #6 and #8) before the agy review; the review ran afterwards on both diffs and the current repository. All packaging scenarios are met. Fixed in a follow-up PR:
- `python-publish.yml` is split into a `build` job (lock check, tag check, tests, build; no OIDC permission) and a `publish` job (environment `pypi`, `id-token: write`) that only uploads the built artifact. The file name and the environment stay as registered with PyPI.
- A manual run is a dry run by default; a manual upload first checks that the version is not on PyPI yet.
- `docs.yml` runs after a successful tag release of the upload workflow (`workflow_run`, which runs in the default-branch context that the `github-pages` environment allows) and builds the docs from the released commit (`head_sha`). The `release` trigger is removed: it runs on the tag ref, which that environment rejects (found in the review of the follow-up).
- The publish job still runs for dry runs, on purpose: a dry run exchanges the OIDC token with PyPI and so checks the trusted-publisher setup.
- `invoke tests` reports failing suites before a coverage error can hide them.
- `invoke libdoc` lets libdoc read `ROBOT_LIBRARY_VERSION` (a test asserts it); the fixture test decodes the images; the CI `opencv` job asserts the OpenCV major version it installed.
Not changed: pinning the `uv` binary version in `setup-uv`. Dependency versions are pinned by `uv.lock` and checked with `--locked`; pinning uv itself would need manual updates that Dependabot doesn't make.

## Migration Plan

1. Merge this change; CI runs on the PR itself.
2. The owner sets the GitHub Pages source to "GitHub Actions" (the PyPI trusted publisher is already registered).
3. The 0.3.0 tag is pushed only after the other 0.3.0 changes land; until then `main` shows version `0.3.0` as unreleased.
Rollback: revert the commit; the 0.2.0 metadata from the uv migration comes back unchanged.
