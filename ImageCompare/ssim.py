"""Structural similarity (SSIM) computed with OpenCV and NumPy only.

Numerically equivalent to
``skimage.metrics.structural_similarity(a, b, gaussian_weights=True, full=True, data_range=255)``,
which ImageCompare 0.2.0 used, so existing ``threshold`` values keep their meaning.
"""

import cv2
import numpy as np

K1 = 0.01
K2 = 0.03
SIGMA = 1.5
# scikit-image truncates the Gaussian at 3.5 sigma: radius 5, an 11x11 window.
WIN_SIZE = 2 * int(3.5 * SIGMA + 0.5) + 1


def _filter(image):
    return cv2.GaussianBlur(image, (WIN_SIZE, WIN_SIZE), SIGMA, borderType=cv2.BORDER_REFLECT)


def structural_similarity(a, b, data_range=255.0):
    """Return ``(mean_ssim, ssim_map)`` for two grayscale images of the same shape.

    The mean leaves out the border of half a window, as scikit-image does.
    Raises ``ValueError`` if the images are not 2D, the shapes differ or an image is smaller than the 11x11 window.
    """
    if a.ndim != 2 or b.ndim != 2:
        raise ValueError(f"Input images must be 2D grayscale arrays, got {a.shape} and {b.shape}")
    if a.shape != b.shape:
        raise ValueError(f"Input images must have the same shape: {a.shape} vs {b.shape}")
    if min(a.shape[:2]) < WIN_SIZE:
        raise ValueError(f"Images must be at least {WIN_SIZE}x{WIN_SIZE} pixels for SSIM, got {a.shape[:2]}")
    a = a.astype(np.float64)
    b = b.astype(np.float64)
    # Sample covariance, as scikit-image computes it.
    cov_norm = WIN_SIZE * WIN_SIZE / (WIN_SIZE * WIN_SIZE - 1.0)
    ux, uy = _filter(a), _filter(b)
    uxx, uyy, uxy = _filter(a * a), _filter(b * b), _filter(a * b)
    vx = cov_norm * (uxx - ux * ux)
    vy = cov_norm * (uyy - uy * uy)
    vxy = cov_norm * (uxy - ux * uy)
    c1 = (K1 * data_range) ** 2
    c2 = (K2 * data_range) ** 2
    ssim_map = ((2 * ux * uy + c1) * (2 * vxy + c2)) / ((ux * ux + uy * uy + c1) * (vx + vy + c2))
    pad = (WIN_SIZE - 1) // 2
    return float(ssim_map[pad:-pad, pad:-pad].mean()), ssim_map
