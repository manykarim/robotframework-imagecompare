import pathlib
import subprocess
import sys

from invoke import task

from ImageCompare import __version__ as VERSION
from ImageCompare import imagecompare

ROOT = pathlib.Path(__file__).parent.resolve().as_posix()
PYTHON = sys.executable


def _run(cmd, check=True):
    print(" ".join(cmd))
    return subprocess.run(cmd, check=check, cwd=ROOT)


@task
def utests(context):
    """Run the pytest unit tests under coverage."""
    _run([PYTHON, "-m", "coverage", "run", "-p", "-m", "pytest", f"{ROOT}/utest"])


@task
def atests(context):
    """Run the Robot Framework acceptance tests under coverage."""
    _run(
        [
            PYTHON,
            "-m",
            "coverage",
            "run",
            "-p",
            "-m",
            "robot",
            "--loglevel=TRACE:DEBUG",
            "--pythonpath",
            ROOT,
            "--outputdir",
            f"{ROOT}/results",
            f"{ROOT}/atest",
        ]
    )


@task
def lint(context):
    """Check linting and formatting with ruff."""
    _run([PYTHON, "-m", "ruff", "check", ROOT])
    _run([PYTHON, "-m", "ruff", "format", "--check", ROOT])


@task(help={"update": "Rewrite utest/keyword_signatures.json from the current keyword signatures."})
def signature(context, update=False):
    """Check (or update) the keyword-signature snapshot."""
    if update:
        _run([PYTHON, f"{ROOT}/utest/test_keyword_signatures.py", "--update"])
    else:
        _run([PYTHON, "-m", "pytest", f"{ROOT}/utest/test_keyword_signatures.py"])


@task
def tests(context):
    """Run unit and acceptance tests and print a combined coverage report."""
    _run([PYTHON, "-m", "coverage", "erase"])
    failures = []
    for suite in (utests, atests):
        try:
            suite(context)
        except subprocess.CalledProcessError:
            failures.append(suite.__name__)
    # Coverage problems must not hide failing suites, so the suites are reported first.
    combined = _run([PYTHON, "-m", "coverage", "combine"], check=False)
    _run([PYTHON, "-m", "coverage", "html"], check=False)
    report = _run([PYTHON, "-m", "coverage", "report"], check=False)
    if failures:
        sys.exit(f"Failed suites: {', '.join(failures)}")
    if combined.returncode or report.returncode:
        sys.exit("Coverage could not be combined or is below fail_under (see the report above)")


@task
def libdoc(context):
    """Generate the keyword documentation into site/ (published to GitHub Pages by CI)."""
    print(f"Generating libdoc for library version {VERSION}")
    site = pathlib.Path(ROOT) / "site"
    site.mkdir(exist_ok=True)
    _run(
        [
            PYTHON,
            "-m",
            "robot.libdoc",
            "--name",
            "ImageCompare",
            "ImageCompare",
            str(site / "imagecompare.html"),
        ]
    )
    (site / "index.html").write_text(
        '<!DOCTYPE html>\n<meta charset="utf-8">\n<title>ImageCompare</title>\n'
        '<meta http-equiv="refresh" content="0; url=imagecompare.html">\n'
        '<a href="imagecompare.html">ImageCompare keyword documentation</a>\n',
        encoding="utf-8",
    )


@task
def readme(context):
    with open(f"{ROOT}/docs/README.md", "w", encoding="utf-8") as readme:
        doc_string = imagecompare.__doc__
        readme.write(str(doc_string))
