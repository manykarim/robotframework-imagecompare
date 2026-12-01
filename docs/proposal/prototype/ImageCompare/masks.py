"""Mask (placeholder) parsing and resolution to pixel rectangles.

Accepted inputs (same as robotframework-doctestlibrary):
* ``placeholder_file``: path to a JSON file with one mask or a list of masks
* ``mask``: JSON string, dict, list of dicts, or the shorthand
  ``top:10;bottom:10`` (area masks in percent)

Unlike ImageCompare <= 0.2 every invalid definition raises a clear
``ValueError`` instead of an ``UnboundLocalError`` or being ignored silently.
"""

import json
import os
from typing import Any, Dict, List, Optional, Union

MaskInput = Union[str, dict, list, None]
LOCATIONS = ("top", "bottom", "left", "right")
UNITS = {"px": None, "mm": 25.4, "cm": 2.54, "pt": 72.0, "in": 1.0}


def load_masks(placeholder_file: MaskInput = None, mask: MaskInput = None) -> List[Dict[str, Any]]:
    masks: List[Dict[str, Any]] = []
    if placeholder_file:
        masks += _as_list(_load_file(placeholder_file))
    if mask:
        masks += _as_list(_parse(mask))
    for m in masks:
        if not isinstance(m, dict):
            raise ValueError(f"Mask definition must be a JSON object, got {m!r}")
    return masks


def _load_file(path: MaskInput):
    if isinstance(path, (dict, list)):  # doctest compatibility: file arg may hold data
        return path
    if not os.path.isfile(str(path)):
        raise ValueError(f"Placeholder file does not exist: {path}")
    with open(str(path), "r", encoding="utf-8") as handle:
        try:
            return json.load(handle)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Placeholder file {path} is not valid JSON: {exc}") from exc


def _parse(mask: MaskInput):
    if isinstance(mask, (dict, list)):
        return mask
    text = str(mask).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return _parse_shorthand(text)


def _parse_shorthand(text: str) -> List[Dict[str, Any]]:
    areas = []
    for part in filter(None, (p.strip() for p in text.split(";"))):
        location, sep, percent = part.partition(":")
        location = location.strip().lower()
        if not sep or location not in LOCATIONS:
            raise ValueError(
                f"Mask '{text}' is neither JSON nor the 'location:percent' shorthand "
                f"(e.g. 'top:10;bottom:5'); valid locations: {', '.join(LOCATIONS)}"
            )
        areas.append({"page": "all", "type": "area", "location": location, "percent": float(percent)})
    return areas


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _applies_to_first_page(page: Any) -> bool:
    if page is None or str(page).strip().lower() == "all":
        return True
    try:
        return int(page) == 1
    except (TypeError, ValueError):
        raise ValueError(f"Invalid mask page {page!r}: use a page number or 'all'")


def resolve(masks: List[Dict[str, Any]], width: int, height: int, dpi: float) -> List[Dict[str, int]]:
    """Convert abstract masks into pixel rectangles for an image of ``width`` x ``height``."""
    rects = []
    for m in masks:
        if not _applies_to_first_page(m.get("page", "all")):
            continue  # images are single-page documents
        kind = str(m.get("type", "")).lower()
        if kind in ("coordinates", "coordinate"):
            rects.append(_coordinates(m, dpi))
        elif kind == "area":
            rects.append(_area(m, width, height))
        else:
            raise ValueError(
                f"Unsupported mask type {m.get('type')!r} in {m}. "
                "Supported types: 'coordinates', 'area'"
            )
    return [r for r in rects if r["width"] > 0 and r["height"] > 0]


def _coordinates(m: Dict[str, Any], dpi: float) -> Dict[str, int]:
    unit = str(m.get("unit", "px")).lower()
    if unit not in UNITS:
        raise ValueError(f"Unsupported unit {unit!r}; use one of {', '.join(UNITS)}")
    try:
        x, y, w, h = (float(m[k]) for k in ("x", "y", "width", "height"))
    except KeyError as exc:
        raise ValueError(f"Coordinates mask {m} is missing {exc}") from None
    factor = 1.0 if UNITS[unit] is None else dpi / UNITS[unit]
    # round once at the end: 25.4 mm at 200 DPI is exactly 200 px
    return {k: int(round(v * factor)) for k, v in zip(("x", "y", "width", "height"), (x, y, w, h))}


def _area(m: Dict[str, Any], width: int, height: int) -> Dict[str, int]:
    location = str(m.get("location", "")).lower()
    if location not in LOCATIONS:
        raise ValueError(f"Area mask {m} needs 'location' in {', '.join(LOCATIONS)}")
    percent = float(m.get("percent", 10))
    if not 0 <= percent <= 100:
        raise ValueError(f"Area mask percent must be between 0 and 100, got {percent}")
    if location in ("top", "bottom"):
        h = int(height * percent / 100)
        return {"x": 0, "y": 0 if location == "top" else height - h, "width": width, "height": h}
    w = int(width * percent / 100)
    return {"x": 0 if location == "left" else width - w, "y": 0, "width": w, "height": height}
