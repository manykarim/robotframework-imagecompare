
# ImageCompare Library for Robot Framework®

A library for simple screenshot comparison.
Supports image files like .png and .jpg.

Image Parts can be ignored via simple coordinate masks or area masks.

See [Keyword Documentation](https://manykarim.github.io/robotframework-imagecompare/imagecompare.html) for more information.

## Install robotframework-imagecompare

Requires Python 3.11 or newer (every CPython version that has not reached end of life).
Python 3.8–3.10 users can install the 0.2.x releases.

### Installation via `pip`

* `pip install --upgrade robotframework-imagecompare`

### Installation via `uv`

* `uv add robotframework-imagecompare`

## Examples

Check the `/atest/Compare.robot` test suite for some examples.

### Testing with [Robot Framework](https://robotframework.org)
```RobotFramework
*** Settings ***
Library    ImageCompare

*** Test Cases ***
Compare two Images and highlight differences
    Compare Images    Reference.jpg    Candidate.jpg
```

### Find a template (logo, button, icon) in a larger image

```RobotFramework
*** Test Cases ***
Logo is shown
    ${match}=    Image Should Contain Template    Screenshot.png    Logo.png
    Should Be Equal As Numbers    ${match}[pt1][0]    200
```

`Image Should Contain Template` returns `pt1` (top-left corner), `pt2` (bottom-right corner) and `confidence`.
It uses grayscale template matching at the original scale; `threshold=0.0` (default) means an exact match.

### Use masks/placeholders to exclude parts from visual comparison

```RobotFramework
*** Settings ***
Library    ImageCompare

*** Test Cases ***
Compare two Images and ignore parts by using masks
    Compare Images    Reference.jpg    Candidate.jpg    placeholder_file=masks.json

Mask the top and bottom 10 percent
    Compare Images    Reference.jpg    Candidate.jpg    mask=top:10;bottom:10
```

Masks can be given in two arguments, and masks from both are applied:

* `placeholder_file`: the path of a UTF-8 JSON file with one mask or a list of masks (or the masks as a dictionary or list).
* `mask`: a JSON string, a dictionary, a list of dictionaries, or the shorthand `location:percent[;location:percent]`, e.g. `top:10;bottom:5`.

Each masked area is filled with the same colour in both images, extended by 5 px on every side, before the images are compared.
The format is the one used by [DocTest](https://github.com/manykarim/robotframework-doctestlibrary) (area and coordinates masks).

#### Mask types

```json
[
    {
    "page": "1",
    "name": "Top Border",
    "type": "area",
    "location": "top",
    "percent":  5
    },
    {
    "page": "1",
    "name": "Left Border",
    "type": "area",
    "location": "left",
    "percent":  5
    },
    {
    "page": 1,
    "name": "Top Rectangle",
    "type": "coordinates",
    "x": 0,
    "y": 0,
    "height": 10,
    "width": 210,
    "unit": "mm"
    }
]
```

* `area`: `percent` (0–100, default 10) of the image height (`location` `top` or `bottom`) or width (`left` or `right`).
* `coordinates`: a rectangle `x`, `y`, `width`, `height` in `unit` `px` (default), `mm`, `cm`, `pt` or `in`.
  Physical units are converted with the library or per-call `DPI` (default 72) and rounded to whole pixels.
* `page`: `all` (default), or a page number. Images have one page, so masks for other pages are skipped.
* `name`: optional, for your own reference.

An unknown `type`, `location` or `unit`, a `percent` outside 0–100, missing coordinates, an invalid `page`,
a missing or invalid placeholder file, or a mask string that is neither JSON nor shorthand fail the keyword
with an error naming the mask, before anything is compared.

## Choosing a tolerance

The default (`threshold=0`, no pixel budget) fails on any visible difference. `Compare Images` also accepts
DocTest's tolerances: `threshold` (difference score), `max_diff_pixels` / `max_diff_ratio` (pixel budgets),
`pixel_intensity_threshold` and `ignore_antialiasing`. Measured on browser screenshots, none of them tells a
small real change from rendering noise: a changed price digit differed in 54 pixels, a 0.5 px subpixel shift
in 6,344.

| Strategy | Noise passed (of 5) | Real changes falsely passed (of 8) |
|---|---|---|
| `threshold=0` (default) | 0 | 0 |
| `threshold=0.02` | 5 | 6 |
| `ignore_antialiasing` + `max_diff_pixels=0` | 2 | 3 |
| `ignore_antialiasing` + `max_diff_pixels=100` | 5 | 6 |
| `max_diff_pixels=100` | 2 | 6 |

Keep the strict default, mask dynamic areas, and render screenshots the same way (browser, fonts, device pixel
ratio). Use tolerances only where small text changes don't matter.

## Changing settings during a test

The import arguments `threshold`, `take_screenshots`, `show_diff`, `screenshot_format`, `embed_screenshots`,
`screenshot_dir` and `reference_run` can be changed during a test with `Set Threshold`, `Set Take Screenshots`,
`Set Show Diff`, `Set Screenshot Format`, `Set Embed Screenshots`, `Set Screenshot Dir` and `Set Reference Run`
(the names DocTest's `VisualTest` uses). The library has test scope: a value set this way lasts until the end of
the current test, and the next test starts from the import values again. A setter in `Suite Setup` only affects
the suite setup and teardown; set suite-wide values in the `Library` import instead.

```RobotFramework
*** Test Cases ***
Allow a small difference in this test only
    Set Threshold    0.05
    Compare Images    Reference.jpg    Candidate.jpg
```

## Embedded screenshots

With `embed_screenshots=True` the screenshots are embedded in `log.html` as base64 images instead of being
written to the `screenshot_dir` folder (default `screenshots` next to the log), so the log stays complete when it
is copied on its own. Each embedded screenshot grows the log by about 1.4 times its file size; keep the default
`jpg` format to limit that.

```RobotFramework
*** Settings ***
Library    ImageCompare    embed_screenshots=True
```

## Reference runs

A reference run creates and updates reference images instead of failing:

```
robot --variable REFERENCE_RUN:True tests/
```

* A missing reference is created from the candidate, including missing directories, and the keyword passes.
* An existing reference is compared first. It is replaced by the candidate only if the comparison would fail;
  identical references are not rewritten.
* Each created or replaced reference is logged as a warning.

`REFERENCE_RUN:False` (or `no`, `off`, `0`) means a normal run. The `reference_run` import argument and the
`Set Reference Run` keyword override the variable; `Set Reference Run` lasts until the end of the current test
(the library has test scope). Without a reference run, a missing reference fails the keyword.

## More info will be added soon
