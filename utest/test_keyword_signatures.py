"""Keyword-signature baseline.

Fails when a keyword's name, arguments, argument kinds, types or defaults
change without the snapshot being updated. Regenerate the snapshot with
``uv run invoke signature --update`` (or run this file with ``--update``)
and commit it together with the API change, so the change is visible in review.
"""

import json
import sys
from pathlib import Path

from robot.libdocpkg import LibraryDocumentation

SNAPSHOT = Path(__file__).with_name("keyword_signatures.json")


def _type_name(type_info):
    if not type_info:
        return None
    if isinstance(type_info, str):
        return type_info
    nested = [_type_name(t) for t in type_info.get("nested") or []]
    name = type_info["name"]
    return f"{name}[{', '.join(nested)}]" if nested else name


def _signature(keyword):
    return [
        {
            "name": arg["name"],
            "kind": arg["kind"],
            "type": _type_name(arg["type"]),
            "default": arg["defaultValue"],
        }
        for arg in keyword["args"]
    ]


def current_signatures():
    doc = LibraryDocumentation("ImageCompare").to_dictionary()
    signatures = {"__init__": _signature(doc["inits"][0]) if doc["inits"] else []}
    for keyword in sorted(doc["keywords"], key=lambda kw: kw["name"]):
        signatures[keyword["name"]] = _signature(keyword)
    return signatures


def write_snapshot():
    SNAPSHOT.write_text(json.dumps(current_signatures(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def test_keyword_signatures_match_snapshot():
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert current_signatures() == expected, (
        f"Keyword signatures changed. If intended, run `uv run invoke signature --update` and commit {SNAPSHOT.name}."
    )


if __name__ == "__main__":
    if "--update" in sys.argv:
        write_snapshot()
        print(f"Updated {SNAPSHOT}")
