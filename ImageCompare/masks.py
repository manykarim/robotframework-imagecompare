"""Masks: parse user input and resolve it to pixel rectangles.

Accepted inputs, as in robotframework-doctestlibrary:

- ``placeholder_file``: path to a UTF-8 JSON file holding one mask or a list of masks,
  or the mask data itself (dict or list).
- ``mask``: JSON string, dict, list of dicts, or the shorthand ``top:10;bottom:10``
  (area masks in percent).

Every invalid definition raises a ``ValueError`` that names the offending mask or file.
"""

import json
import math
import os

LOCATIONS = ("top", "bottom", "left", "right")
# Physical units per inch; px needs no conversion.
UNITS = {"px": None, "mm": 25.4, "cm": 2.54, "pt": 72.0, "in": 1.0}
COORDINATE_KEYS = ("x", "y", "width", "height")


def load_masks(placeholder_file=None, mask=None):
    """Return the masks from both sources as one list of dicts, validated."""
    masks = []
    if placeholder_file:
        masks += _as_list(_load_file(placeholder_file))
    if mask:
        masks += _as_list(_parse(mask))
    for entry in masks:
        if not isinstance(entry, dict):
            raise ValueError(f"Mask definition must be a JSON object, got {entry!r}")
    validate(masks)
    return masks


def validate(masks):
    """Raise ``ValueError`` for the first invalid mask, before any image is compared."""
    _resolve(masks, 1, 1, 72)


def resolve(masks, width, height, dpi):
    """Return the pixel rectangles (``x``, ``y``, ``width``, ``height``) of ``masks`` for a single-page image.

    Area masks are computed from ``width`` and ``height``; physical units use ``dpi``.
    Masks for pages other than 1 and empty rectangles are left out.
    """
    return _resolve(masks, width, height, dpi)


def _resolve(masks, width, height, dpi):
    rects = []
    for entry in masks:
        # Every mask is validated, also those for other pages, which are then left out.
        applies = _applies_to_first_page(entry)
        kind = str(entry.get("type", "")).lower()
        if kind == "coordinates":
            rect = _coordinates(entry, dpi)
        elif kind == "area":
            rect = _area(entry, width, height)
        else:
            raise ValueError(
                f"Unsupported mask type {entry.get('type')!r} in {entry}. Supported types: 'area', 'coordinates'."
            )
        if applies:
            rects.append(rect)
    return [rect for rect in rects if rect["width"] > 0 and rect["height"] > 0]


def _load_file(path):
    if isinstance(path, (dict, list)):
        # DocTest compatibility: the file argument may hold the mask data itself.
        return path
    if not os.path.isfile(str(path)):
        raise ValueError(f"Placeholder file does not exist: {path}")
    try:
        with open(str(path), encoding="utf-8") as handle:
            return json.load(handle)
    except json.JSONDecodeError as error:
        raise ValueError(f"Placeholder file {path} is not valid JSON: {error}") from None
    except UnicodeDecodeError as error:
        raise ValueError(f"Placeholder file {path} is not UTF-8 text: {error}") from None
    except OSError as error:
        raise ValueError(f"Placeholder file {path} can't be read: {error}") from None


def _parse(mask):
    if isinstance(mask, (dict, list)):
        return mask
    text = str(mask).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return _parse_shorthand(text)


def _parse_shorthand(text):
    areas = []
    for part in filter(None, (part.strip() for part in text.split(";"))):
        location, separator, percent = part.partition(":")
        location = location.strip().lower()
        if not separator or location not in LOCATIONS:
            raise ValueError(
                f"Mask {text!r} is neither JSON nor the 'location:percent' shorthand "
                f"(e.g. 'top:10;bottom:5'). Valid locations: {', '.join(LOCATIONS)}."
            )
        areas.append({"page": "all", "type": "area", "location": location, "percent": percent.strip()})
    if not areas:
        raise ValueError(
            f"Mask {text!r} is neither JSON nor the 'location:percent' shorthand (e.g. 'top:10;bottom:5')."
        )
    return areas


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _applies_to_first_page(entry):
    page = entry.get("page", "all")
    if page is None or str(page).strip().lower() == "all":
        return True
    try:
        if isinstance(page, bool):
            raise ValueError
        number = float(page)
        if number != int(number):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Invalid page {page!r} in mask {entry}: use a page number or 'all'.") from None
    return int(number) == 1


def _number(entry, key, value):
    try:
        if isinstance(value, bool):
            raise ValueError
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Mask {entry} has a non-numeric {key!r}: {value!r}.") from None
    if not math.isfinite(number):
        raise ValueError(f"Mask {entry} has a non-finite {key!r}: {value!r}.")
    return number


def _coordinates(entry, dpi):
    unit = str(entry.get("unit", "px")).lower()
    if unit not in UNITS:
        raise ValueError(f"Unsupported unit {unit!r} in mask {entry}. Supported units: {', '.join(UNITS)}.")
    missing = [key for key in COORDINATE_KEYS if key not in entry]
    if missing:
        raise ValueError(f"Coordinates mask {entry} is missing {', '.join(missing)}.")
    factor = 1.0 if UNITS[unit] is None else dpi / UNITS[unit]
    values = {key: _number(entry, key, entry[key]) for key in COORDINATE_KEYS}
    if values["width"] < 0 or values["height"] < 0:
        raise ValueError(f"Coordinates mask {entry} has a negative width or height.")
    # Round once, after conversion: 25.4 mm at 200 DPI is exactly 200 px.
    return {key: int(round(value * factor)) for key, value in values.items()}


def _area(entry, width, height):
    location = str(entry.get("location", "")).lower()
    if location not in LOCATIONS:
        raise ValueError(f"Area mask {entry} needs a 'location' out of {', '.join(LOCATIONS)}.")
    percent = _number(entry, "percent", entry.get("percent", 10))
    if not 0 <= percent <= 100:
        raise ValueError(f"Area mask percent must be between 0 and 100, got {percent:g} in {entry}.")
    if location in ("top", "bottom"):
        size = int(height * percent / 100)
        return {"x": 0, "y": 0 if location == "top" else height - size, "width": width, "height": size}
    size = int(width * percent / 100)
    return {"x": 0 if location == "left" else width - size, "y": 0, "width": size, "height": height}
