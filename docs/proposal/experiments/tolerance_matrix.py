import cv2,numpy as np,glob,sys
sys.path.insert(0, __import__("os").path.dirname(__file__)); __import__("os").chdir(sys.argv[1] if len(sys.argv) > 1 else "out")
from ssim_cv import ssim
def aa_real(a,b,thr=20,edge=60):
    d=cv2.absdiff(a,b)>thr; k=np.ones((3,3),np.uint8)
    lr=lambda g: cv2.subtract(cv2.dilate(g,k),cv2.erode(g,k))
    return int((d&~((lr(a)>edge)&(lr(b)>edge))).sum())
def env(a,b,tol=20,radius=1):
    k=np.ones((2*radius+1,)*2,np.uint8)
    ea,da,eb,db=[x.astype(np.int16) for x in (cv2.erode(a,k),cv2.dilate(a,k),cv2.erode(b,k),cv2.dilate(b,k))]
    A=a.astype(np.int16);B=b.astype(np.int16)
    bad=((B<ea-tol)|(B>da+tol))|((A<eb-tol)|(A>db+tol))
    return int(bad.sum())
ref=cv2.imread('ref.png')
r=cv2.cvtColor(ref,6)
rows=[]
for f in sorted(glob.glob('v_*.png')):
    name=f[2:-4]; c=cv2.imread(f); g=cv2.cvtColor(c,6)
    eq=np.array_equal(ref,c)
    rows.append((name, eq, 1-ssim(r,g), int((cv2.absdiff(r,g)>20).sum()), aa_real(r,g), env(r,g), env(r,g,radius=2)))
# jpeg recompress noise
for q in (95,85):
    ok,buf=cv2.imencode('.jpg',ref,[cv2.IMWRITE_JPEG_QUALITY,q]); c=cv2.imdecode(buf,1); g=cv2.cvtColor(c,6)
    rows.append((f"n_jpeg_q{q}",False,1-ssim(r,g),int((cv2.absdiff(r,g)>20).sum()),aa_real(r,g),env(r,g),env(r,g,radius=2)))
print(f"{'variant':16s} {'identical':9s} {'1-SSIM':>9s} {'px>20':>6s} {'AA-real':>7s} {'env r1':>6s} {'env r2':>6s}")
for row in rows: print(f"{row[0]:16s} {str(row[1]):9s} {row[2]:9.6f} {row[3]:6d} {row[4]:7d} {row[5]:6d} {row[6]:6d}")
# decision table
noise=[x for x in rows if x[0].startswith('n_') and not x[1]]; real=[x for x in rows if x[0].startswith('r_')]
def score(name,pred):
    fp=sum(pred(x) for x in real); tn=sum(pred(x) for x in noise)
    print(f"{name:42s} noise passed {tn}/{len(noise)}   REAL changes falsely passed {fp}/{len(real)}")
print()
score("SSIM threshold 0 (ImageCompare today)", lambda x: x[2]<=0)
for t in (0.001,0.01,0.02): score(f"SSIM threshold {t}", lambda x,t=t: x[2]<=t)
for bud in (0,50,100): score(f"DocTest ignore_antialiasing + max_diff_pixels={bud}", lambda x,b=bud: x[4]<=b)
for bud in (100,1000): score(f"max_diff_pixels={bud} (no AA)", lambda x,b=bud: x[3]<=b)
score("envelope r1, budget 0", lambda x: x[5]==0)
score("envelope r2, budget 0", lambda x: x[6]==0)
