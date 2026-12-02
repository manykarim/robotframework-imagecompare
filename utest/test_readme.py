from pathlib import Path

from ImageCompare import imagecompare

README = Path(__file__).resolve().parents[1] / "docs" / "README.md"


def test_readme_matches_module_docstring():
    assert README.read_text(encoding="utf-8") == imagecompare.__doc__, (
        "docs/README.md is generated from the ImageCompare module docstring; run `uv run invoke readme`."
    )
