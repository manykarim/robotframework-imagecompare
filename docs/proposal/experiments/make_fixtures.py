"""Creates synthetic fixtures: equal-luminance red/green pair and an A4@200dpi page pair."""
import os, sys
import cv2, numpy as np
out = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(out, exist_ok=True)
a = np.full((200, 300, 3), 255, np.uint8); b = a.copy()
cv2.rectangle(a, (50, 50), (250, 150), (0, 0, 255), -1)   # red, gray value 76
cv2.rectangle(b, (50, 50), (250, 150), (0, 130, 0), -1)   # green, gray value 76
cv2.imwrite(f"{out}/red.png", a); cv2.imwrite(f"{out}/green.png", b)
rng = np.random.default_rng(0)
page = np.full((2339, 1654, 3), 255, np.uint8)
for i in range(60):
    cv2.putText(page, f"Invoice line {i} amount {rng.integers(1000)} EUR", (100, 80 + i * 36), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2, cv2.LINE_AA)
p2 = page.copy(); cv2.putText(p2, "CHANGED", (900, 500), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2, cv2.LINE_AA)
cv2.imwrite(f"{out}/a4_ref.png", page); cv2.imwrite(f"{out}/a4_cand.png", p2)
td = os.path.join(os.path.dirname(__file__), "..", "..", "..", "atest", "testdata")
beach = cv2.imread(os.path.join(td, "Beach_left.jpg"))
cv2.imwrite(f"{out}/beach_crop.png", beach[100:300, 120:330])     # template + different-size image
