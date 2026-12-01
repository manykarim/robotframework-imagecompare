"""Structural similarity (SSIM) implemented with OpenCV only.

Numerically equivalent (|Δ| < 1e-12) to
``skimage.metrics.structural_similarity(a, b, gaussian_weights=True,
full=True, data_range=255)`` for 8-bit grayscale images, which is what
ImageCompare <= 0.2 used — so existing ``threshold`` values keep their
meaning while scikit-image/scipy are no longer needed.
"""

from typing import Tuple

import cv2
import numpy as np

_K1, _K2 = 0.01, 0.03


def structural_similarity(
    a: np.ndarray,
    b: np.ndarray,
    gaussian_weights: bool = True,
    sigma: float = 1.5,
    win_size: int = 7,
    data_range: float = 255.0,
) -> Tuple[float, np.ndarray]:
    """Return ``(mean_ssim, ssim_map)`` for two equally sized grayscale images."""
    if a.shape != b.shape:
        raise ValueError(f"Input images must have the same shape: {a.shape} vs {b.shape}")
    a = a.astype(np.float64)
    b = b.astype(np.float64)
    if gaussian_weights:
        win = 2 * int(3.5 * sigma + 0.5) + 1  # scikit-image: truncate=3.5 -> 11x11

        def filt(x):
            return cv2.GaussianBlur(x, (win, win), sigma, borderType=cv2.BORDER_REFLECT)
    else:
        win = win_size

        def filt(x):
            return cv2.blur(x, (win, win), borderType=cv2.BORDER_REFLECT)

    if min(a.shape[:2]) < win:
        raise ValueError(f"Images must be at least {win}x{win} pixels for SSIM")
    cov_norm = win * win / (win * win - 1.0)  # sample covariance, as scikit-image
    ux, uy = filt(a), filt(b)
    uxx, uyy, uxy = filt(a * a), filt(b * b), filt(a * b)
    vx = cov_norm * (uxx - ux * ux)
    vy = cov_norm * (uyy - uy * uy)
    vxy = cov_norm * (uxy - ux * uy)
    c1 = (_K1 * data_range) ** 2
    c2 = (_K2 * data_range) ** 2
    ssim_map = ((2 * ux * uy + c1) * (2 * vxy + c2)) / (
        (ux * ux + uy * uy + c1) * (vx + vy + c2)
    )
    pad = (win - 1) // 2
    return float(ssim_map[pad:-pad, pad:-pad].mean()), ssim_map
