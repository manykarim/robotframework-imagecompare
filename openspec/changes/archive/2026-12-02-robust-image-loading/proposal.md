# Proposal

## Why

ImageCompare reads files with `cv2.imread`, which fails on Windows when a path contains non-ASCII characters (for example a user folder `C:\Users\Müller\…` or a test named `Bestätigung`) and reports the file as corrupt. `cv2.imread(..., IMREAD_COLOR)` also drops the alpha channel without saying so. The compared colour of transparent pixels is then whatever happens to be stored under them, which differs between tools that save "the same" transparent image (§5.3).

## What Changes

- Read images from bytes (`np.fromfile` + `cv2.imdecode`) so any path that Python can open works, including non-ASCII paths on Windows.
- Composite images with an alpha channel onto white before comparing. Fully opaque RGBA images give exactly the same pixels as today.
- Keep the 0.2.0 conversion for everything else: grayscale and 16-bit images become 8-bit BGR as `cv2.imread(IMREAD_COLOR)` produced them, and JPEG EXIF orientation is still applied, so scores for existing references do not change.
- Raise clear errors for missing files (`The reference file does not exist: …`, `The candidate file does not exist: …`) and for files that exist but can't be decoded (empty, corrupt, not an image), always naming the path.

## Capabilities

### New Capabilities
- `image-loading`: how reference and candidate files are read and normalised before comparison (paths, formats, transparency, bit depth, orientation, errors).

### Modified Capabilities
- None (no main specs exist yet).

## Impact

- Code: `ImageCompare/CompareImage.py` (`load_image_into_array`), `ImageCompare/imagecompare.py` (file-existence checks). A small loader module may be added.
- Behaviour: comparisons that involve transparent pixels may get a different score than in 0.2.0 (now deterministic). Opaque images, including opaque RGBA screenshots, are unaffected.
- Depends on `modernize-packaging-and-ci` (`utest/`, Windows CI leg). Writing log screenshots (unicode-safe writes, warning on failed writes) is owned by `fix-screenshot-logging`.
