"""Screenshot links resolve in a merged pabot log when pabot copies the artifacts."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pabot")

TESTDATA = (Path(__file__).resolve().parent.parent / "atest" / "testdata").as_posix()
SUITE = f"""*** Settings ***
Library    ImageCompare    take_screenshots=True

*** Test Cases ***
Failing comparison logs screenshots
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    {TESTDATA}/Beach_left.jpg    {TESTDATA}/Beach_right.jpg

Passing comparison logs a screenshot
    Compare Images    {TESTDATA}/Beach_left.jpg    {TESTDATA}/Beach_left.jpg
"""


def test_links_resolve_with_pabot_artifacts(tmp_path):
    suites = tmp_path / "suites"
    suites.mkdir()
    for name in ("first", "second"):
        (suites / f"{name}.robot").write_text(SUITE, encoding="utf-8")
    output = tmp_path / "out"
    command = [sys.executable, "-m", "pabot.pabot", "--processes", "2", "--artifacts", "jpg,png"]
    command += ["--artifactsinsubfolders", "--outputdir", str(output), str(suites)]
    subprocess.run(command, check=True, capture_output=True, cwd=tmp_path)
    xml = (output / "output.xml").read_text(encoding="utf-8")
    links = set(re.findall(r'src=(?:&quot;|")([^"&]+\.(?:jpg|png))', xml))
    assert len(links) == 2 * 3  # per suite: rectangles, blended, passing side-by-side
    assert all((output / link).is_file() for link in links), links
