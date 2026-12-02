"""The runtime dependencies stay minimal: OpenCV, NumPy and Robot Framework only."""

import re
from importlib.metadata import requires


def test_only_opencv_numpy_and_robotframework():
    # Requirements behind an extra ("; extra == ...") are not installed by default and are not runtime dependencies.
    names = {
        re.match(r"[A-Za-z0-9_.-]+", requirement).group(0).lower()
        for requirement in requires("robotframework-imagecompare")
        if "extra ==" not in requirement
    }
    assert names == {"opencv-python-headless", "numpy", "robotframework"}
