# Changelog

## 0.3.0 (unreleased)

### Breaking changes

- Requires Python 3.11 or newer. Python 3.8–3.10 have reached end of life; their users keep getting 0.2.x from pip.
- scikit-image and imutils are no longer installed with ImageCompare. Install them yourself if your own code imported `skimage` or `imutils` only because ImageCompare pulled them in.

- Images with transparency are composited onto white before comparing. Comparisons involving transparent pixels can therefore get a different score than in 0.2.0, which compared whatever colour happened to be stored under those pixels. Check references with transparent areas once. Opaque images, including fully opaque PNGs with an alpha channel, give the same pixels and scores as before.

### Changes

- Files are read so that any path Python can open works, including paths with non-ASCII characters on Windows (`C:\Users\Müller\…`), which 0.2.0 reported as corrupt files.
- A file that exists but can't be decoded (empty, truncated, not an image) fails with `No image could be read from <path>. Is the file corrupt or not an image?`.
- The similarity analysis runs on OpenCV and NumPy only. Difference scores equal those of 0.2.0 (within 1e-9), so existing `threshold` values keep their meaning.
- Images that are pixel-identical after masking pass immediately with a score of 0 (an identical A4 page at 200 dpi: about 450 ms → 55 ms).
- Differing images smaller than 11×11 pixels fail with a message naming the minimum size instead of an internal error.
- Messages go to the Robot Framework log instead of the console; screenshot links are logged as HTML.
- Python 3.15 is supported. Runtime dependencies are now only `opencv-python-headless`, `numpy` and `robotframework`, all installed from binary wheels.
- Keyword documentation is published from CI to https://manykarim.github.io/robotframework-imagecompare/imagecompare.html.
- Removed the PDF and barcode claims from the documentation; ImageCompare compares image files only.
