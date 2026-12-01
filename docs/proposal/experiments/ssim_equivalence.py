import cv2, numpy as np, time, glob, os, sys
from skimage import metrics
from ssim_cv import ssim
T=sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "..", "atest", "testdata")
pairs=[("Beach_left.jpg","Beach_right.jpg"),("Farm_left.jpg","Farm_right.jpg"),("Beach_left.png","Beach_date.png")]
rng=np.random.default_rng(0)
imgs=[]
for a,b in pairs:
    imgs.append((a+" vs "+b, cv2.cvtColor(cv2.imread(f"{T}/{a}"),6), cv2.cvtColor(cv2.imread(f"{T}/{b}"),6)))
# synthetic large page: A4@200dpi document-like
page=np.full((2339,1654),255,np.uint8)
for i in range(60): cv2.putText(page,f"Invoice line {i} amount {rng.integers(1000)} EUR",(100,80+i*36),cv2.FONT_HERSHEY_SIMPLEX,0.9,0,2,cv2.LINE_AA)
page2=page.copy(); cv2.putText(page2,"CHANGED",(900,500),cv2.FONT_HERSHEY_SIMPLEX,1,0,2,cv2.LINE_AA)
imgs.append(("synthetic A4@200dpi",page,page2))
noise=np.clip(page.astype(int)+rng.integers(-3,4,page.shape),0,255).astype(np.uint8)
imgs.append(("A4 +-3 noise",page,noise))
print(f"{'pair':34s} {'mode':9s} {'skimage 1-SSIM':>16s} {'opencv 1-SSIM':>16s} {'|Δscore|':>9s} {'max|Δmap|':>9s} {'t_sk ms':>8s} {'t_cv ms':>8s}")
for name,a,b in imgs:
    for g in (True,False):
        t=time.perf_counter(); s1,m1=metrics.structural_similarity(a,b,gaussian_weights=g,full=True,data_range=255); t1=time.perf_counter()-t
        t=time.perf_counter(); s2,m2=ssim(a,b,gaussian=g,full=True); t2=time.perf_counter()-t
        print(f"{name:34s} {'gauss11' if g else 'unif7':9s} {1-s1:16.10f} {1-s2:16.10f} {abs(s1-s2):9.1e} {np.abs(m1-m2).max():9.1e} {t1*1000:8.1f} {t2*1000:8.1f}")
