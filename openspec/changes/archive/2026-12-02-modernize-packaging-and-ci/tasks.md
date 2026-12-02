# Tasks

## 1. PEP 621 packaging and version

- [x] 1.0 Migrate from Poetry to uv (PR #5, merged as 58eb447; PyPI trusted publisher registered): PEP 621 + hatchling `pyproject.toml`, `[dependency-groups] dev`, committed `uv.lock`, `python-publish.yml` with `uv build` / `uv publish --trusted-publishing always`; verified `uv lock --check`, `uv run robot atest` 4/4 on Python 3.11, and wheel/sdist contents and metadata equal to the published 0.2.0 except SPDX license string and license-file path
- [x] 1.1 Add `ImageCompare/version.py` with `__version__ = "0.3.0"`, re-export it from `ImageCompare/__init__.py` (drop the `importlib.metadata` lookup), set `ROBOT_LIBRARY_VERSION = __version__` in `imagecompare.py` and remove `ROBOT_LIBRARY_VERSION` from `CompareImage.py`; verify `python -c "import ImageCompare; print(ImageCompare.__version__)"` prints `0.3.0` from the source checkout
- [x] 1.2 Update the PEP 621 `pyproject.toml` (`requires-python = ">=3.11"`, SPDX `license = "Apache-2.0"` as a PEP 639 expression, dynamic version from `ImageCompare/version.py` via `[tool.hatch.version]`, runtime deps with lower bounds only plus the temporary `scikit-image>=0.27.0rc1; python_version >= "3.15"` marker, add ruff to `[dependency-groups] dev`, Python classifiers 3.11–3.15) and run `uv lock`; verify `uv lock --check` passes and `uv build` produces a wheel and sdist whose metadata shows `Requires-Python: >=3.11` and `Version: 0.3.0`
- [x] 1.3 Install the built wheel into a fresh `uv venv --python 3.13` with `uv pip install dist/*.whl` and verify `python -m robot.libdoc ImageCompare list` lists `Compare Images` and libdoc's `show` output reports version `0.3.0`
- [x] 1.4 Update `.gitignore` for `site/`, `.ruff_cache/` and `results/` (`.venv/` and `dist/` are already ignored; `uv.lock` stays committed) and verify `git status` is clean after `uv build` and a test run

## 2. Unit-test scaffold and quality gates

- [x] 2.1 Create `utest/conftest.py` with generated-image fixtures (solid, gradient, text-on-white images written to `tmp_path`) and `utest/test_package.py` asserting `ImageCompare.__version__ == ImageCompare.ImageCompare.ROBOT_LIBRARY_VERSION`; verify `uv run pytest utest` passes
- [x] 2.2 Add `utest/test_keyword_signatures.py` plus the generated `utest/keyword_signatures.json` (names, argument names/kinds/types/defaults, sorted); verify the test passes, and fails when a keyword argument is renamed locally
- [x] 2.3 Add ruff configuration (`E,F,I,B,UP`, line length matching the formatted code, temporary `per-file-ignores` for F401/F403/F405 in `CompareImage.py` and `imagecompare.py` with a comment pointing to `replace-scikit-image-with-opencv-ssim`), format the code in its own commit; set `target-version = "py311"`; verify `uv run ruff check .` and `uv run ruff format --check .` pass
- [x] 2.4 Update `tasks.py` with `utests`, `atests` (with `--pythonpath` to the repo root), `lint`, `signature [--update]` and `tests` (combined coverage with `fail_under` set to the measured value); verify `uv run invoke tests` runs both suites and prints a combined report

## 3. Documentation cleanup (D15)

- [x] 3.1 Remove the `.pdf` and `contains_barcodes` rows from the `Compare Images` docstring and the "Compare two PDF Docments" example from the module docstring, state the supported Python versions in the install section; verify `grep -ri "pdf\|barcode" ImageCompare/imagecompare.py` finds nothing
- [x] 3.2 Run `uv run invoke readme` and add `utest/test_readme.py` asserting `docs/README.md` equals the module docstring; verify the test passes

## 4. CI, release and docs workflows

- [x] 4.1 Add `.github/workflows/ci.yml` with the `test` matrix (ubuntu × 3.11–3.15, windows and macos × 3.13: ruff, utest, atest, signature), the `opencv` job (`uv run --with` `<5` and `>=5`) and the `wheels-only` job (`uv pip install --only-binary :all: --no-binary imutils dist/*.whl` in a fresh `uv venv`, the imutils exception marked as temporary), all using SHA-pinned `astral-sh/setup-uv` and `uv sync --locked`; verify all jobs are green on the PR (the PR run on 82171a2 failed the wheels-only jobs, because `ls` exits non-zero under `pipefail`; the fix d3dbbc3 got no PR run before the merge, so the check was done on `main`, where CI run 46931321663 passed all 16 jobs)
- [x] 4.2 Add `.github/dependabot.yml` for `github-actions` and `uv` (weekly); verify GitHub's Dependabot status page accepts the configuration (after the merge of PR #6, Dependabot ran update jobs for both `github-actions` and `uv` on `main`; one `uv` job failed because GitHub's updater image went missing, while the other `uv` job succeeded)
- [x] 4.3 Extend `.github/workflows/python-publish.yml` with a `v*` tag trigger and a step that fails if the tag ≠ `v` + `__version__` (keep `uv build` and `uv publish --trusted-publishing always` in environment `pypi` with `id-token: write`); verify with a `workflow_dispatch` run with `dry-run=true` on this repository (not a fork: the trusted publisher rejects other repositories, see design.md) that the lock check, tests, build and the OIDC exchange succeed without uploading, and verify the tag check locally (run 46931520391 succeeded, and PyPI still lists 0.2.0 as the latest version)
- [x] 4.4 Add `.github/workflows/docs.yml` (libdoc to `site/imagecompare.html`, plus a redirecting `index.html`, deployed with `actions/deploy-pages`), update the `libdoc` invoke task to write to `site/`, and delete `docs/imagecompare.html`; verify after a run that `https://manykarim.github.io/robotframework-imagecompare/imagecompare.html` shows version 0.3.0 (Docs run 46931418954 on `main`; the deployed page reports `"version": "0.3.0"`)

## 5. Integration check

- [x] 5.1 In fresh `uv venv --python 3.11` and `--python 3.15` environments run `uv pip install --only-binary :all: --no-binary imutils dist/*.whl` then `python -m robot atest` with that venv's Python; verify 4/4 acceptance tests pass on the installed package (not the source tree) on both versions

## Workflow follow-up

- The repository owner sets the GitHub Pages source to "GitHub Actions" before the first release tag (the PyPI trusted publisher for `python-publish.yml` / `pypi` is already registered).
- `replace-scikit-image-with-opencv-ssim` removes the `--no-binary imutils` exception and the temporary ruff `per-file-ignores`.
