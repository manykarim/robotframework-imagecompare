"""Evaluates colour-difference metrics on noise vs real changes. Usage: python colour_guard.py <outdir>"""
import glob, os, sys
import cv2, numpy as np
out = sys.argv[1] if len(sys.argv) > 1 else "out"
TD = os.path.join(os.path.dirname(__file__), "..", "..", "..", "atest", "testdata")

def naive_colour_only(a, b, t=20):
    g = cv2.absdiff(cv2.cvtColor(a, 6), cv2.cvtColor(b, 6)); c = cv2.absdiff(a, b).max(2)
    return int(((c > t) & (g <= t)).sum())

def guarded(a, b, k=7, dc=20, t=20):
    la, lb = (cv2.cvtColor(x, cv2.COLOR_BGR2LAB).astype(np.float32) for x in (a, b))
    d = np.sqrt((cv2.blur(la[..., 1:] - lb[..., 1:], (k, k)) ** 2).sum(-1))
    gd = cv2.blur(cv2.absdiff(cv2.cvtColor(a, 6), cv2.cvtColor(b, 6)).astype(np.float32), (k, k))
    return int(((d > dc) & (gd <= t)).sum())

cases = []
ref = cv2.imread(f"{out}/ref.png")
for f in sorted(glob.glob(f"{out}/v_*.png")):
    cases.append((os.path.basename(f)[2:-4], ref, cv2.imread(f)))
for name in ("Beach_left.jpg", "Farm_left.jpg", "Beach_left.png"):
    a = cv2.imread(os.path.join(TD, name))
    for q in (95, 85, 70):
        cases.append((f"n_{name}_jpeg{q}", a, cv2.imdecode(cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, q])[1], 1)))
for x, y in (("Beach_left.jpg", "Beach_right.jpg"), ("Farm_left.jpg", "Farm_right.jpg")):
    cases.append((f"r_{x}_vs_{y}", cv2.imread(os.path.join(TD, x)), cv2.imread(os.path.join(TD, y))))
cases.append(("r_red_vs_green", cv2.imread(f"{out}/red.png"), cv2.imread(f"{out}/green.png")))
t1 = np.full((100, 300, 3), 255, np.uint8); t2 = t1.copy()   # "OK" in red vs green, gray values differ by <= 2
cv2.putText(t1, "OK", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 200), 5, cv2.LINE_AA)
cv2.putText(t2, "OK", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 100, 0), 5, cv2.LINE_AA)
cases.append(("r_text_red_vs_green", t1, t2))
print(f"{'case':36s} {'naive colour-only px':>21s} {'guarded colour-only px':>23s}")
for n, a, b in cases:
    print(f"{n:36s} {naive_colour_only(a, b):21d} {guarded(a, b):23d}")
