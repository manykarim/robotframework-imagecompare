import cv2, numpy as np

def ssim(a, b, gaussian=True, win_size=7, sigma=1.5, data_range=255.0, full=False):
    """OpenCV re-implementation of skimage.metrics.structural_similarity
    (grayscale, use_sample_covariance=True, K1=0.01, K2=0.03)."""
    a = a.astype(np.float64); b = b.astype(np.float64)
    if gaussian:
        win = 2 * int(3.5 * sigma + 0.5) + 1          # 11 for sigma 1.5 (skimage truncate=3.5)
        f = lambda x: cv2.GaussianBlur(x, (win, win), sigma, borderType=cv2.BORDER_REFLECT)
    else:
        win = win_size
        f = lambda x: cv2.blur(x, (win, win), borderType=cv2.BORDER_REFLECT)
    NP = win * win
    cov_norm = NP / (NP - 1)
    ux, uy = f(a), f(b)
    uxx, uyy, uxy = f(a * a), f(b * b), f(a * b)
    vx = cov_norm * (uxx - ux * ux); vy = cov_norm * (uyy - uy * uy); vxy = cov_norm * (uxy - ux * uy)
    C1 = (0.01 * data_range) ** 2; C2 = (0.03 * data_range) ** 2
    S = ((2 * ux * uy + C1) * (2 * vxy + C2)) / ((ux * ux + uy * uy + C1) * (vx + vy + C2))
    pad = (win - 1) // 2
    mssim = S[pad:-pad, pad:-pad].mean()
    return (mssim, S) if full else mssim
