# Tasks

## 1. Import arguments

- [x] 1.1 Add `embed_screenshots: bool = False` and `screenshot_dir: str = "screenshots"` to `ImageCompare.__init__`, stored as `self.embed_screenshots` and `self.screenshot_dir` (a `Path`), and document both in the library docstring. Verify with a unit test that a default instance has embedding off and `screenshot_dir == Path("screenshots")`, and with an atest importing `embed_screenshots=False` (a string) that `${lib.embed_screenshots}` is false.

## 2. Embedding and screenshot directory in the write path

- [x] 2.1 Add the embedding branch to `_log_image`: encode with the same parameters, base64, log `<img src="data:image/{jpeg|png};base64,…" style="max-width:50%; height:auto;">` with `html=True`, and write no file. Verify with unit tests that capture `logger.info` for `jpg` and `png` and assert the prefix, and that `tmp_path` contains no screenshot directory.
- [x] 2.2 Resolve `screenshot_dir`: relative against the log directory with a relative link, absolute as given with a `file:` URI link, and create missing directories. Verify with unit tests for a relative `img/compare` (file exists and link equals `img/compare/<name>`) and an absolute `tmp_path / "abs" / "shots"` (file exists and link equals `Path(file).as_uri()`), plus a pabot-prefixed name in the relative case.
- [x] 2.3 Add Robot acceptance tests in `atest/Screenshots.robot`:
  - a failing comparison with `embed_screenshots=True` imported under an alias;
  - a failing comparison with `screenshot_dir=img/compare`.

  Verify that `invoke atests` passes and that the generated `log.html` contains `data:image/jpeg;base64,` and `img/compare/` respectively. (Checked in `output.xml`: `log.html` compresses long messages, so it can't be searched as text.)

## 3. Setter keywords

- [x] 3.1 Add `Set Threshold`, `Set Take Screenshots`, `Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots` and `Set Screenshot Dir` as typed `@keyword` methods that go through `_threshold`/`_format`. Each docstring states that the value lasts until the end of the current test and names the import argument to use for suite-wide values. Verify with unit tests that each setter changes the attribute, and that `set_threshold(1.5)` and `set_screenshot_format("gif")` raise and leave the previous value unchanged.
- [x] 3.2 Add Robot acceptance tests in `atest/Setters.robot`:
  - `Set Threshold    0.05` makes Beach_left/Beach_right pass;
  - the following test, without a setter, fails on the same pair (shows TEST scope);
  - a per-call `threshold=0.0` after `Set Threshold    0.05` fails;
  - `Set Take Screenshots    False` logs no screenshot on a passing comparison.

  Verify that `invoke atests` passes.
- [x] 3.3 Update the keyword-signature snapshot (`invoke signature --update`) and the README/module docstring with a "Changing settings during a test" section that lists the setters and the TEST-scope rule, and an "Embedded screenshots" section with the log-size note. Verify that the signature test passes and that `invoke readme` and `invoke libdoc` regenerate without diffs left over.

## 4. Integration check

- [x] 4.1 Compare the new keyword and argument names with DocTest `VisualTest` (`Set Threshold`, `Set Take Screenshots`, `Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots`, `Set Screenshot Dir`; `embed_screenshots`, `screenshot_dir`). Verify by running the `atest/Setters.robot` suite unchanged with `Library    DocTest.VisualTest` in place of `ImageCompare` and recording any difference in the PR description. (DocTest 0.36.0: 4 of 6 tests pass unchanged; DocTest's `Set Threshold` accepts 1.5 without a range check, and its `show_diff` logs two difference images, `combined_with_diff` and `absolute_diff`, where ImageCompare logs one.)
