"""Exact picture of each hit: biggest jump in the picture near the wanted moment (2.2 s in)."""
import cv2,json,glob,os,numpy as np
from concurrent.futures import ThreadPoolExecutor as P
def f(p):
    c=cv2.VideoCapture(p); L=[]
    while 1:
        ok,x=c.read()
        if not ok: break
        L.append(cv2.resize(x,(76,135),interpolation=cv2.INTER_AREA).astype(np.int16))
    a=np.stack(L); d=np.abs(np.diff(a,axis=0)).mean((1,2,3)); u=np.maximum(0,np.diff(a.mean((1,2,3)))); s=d+u
    lo,hi=int(1.5*60),int(2.9*60); k=lo+int(s[lo:hi].argmax())+1
    return os.path.basename(p)[:-4],k,round(float(d[k-1]),1),len(a),int((d<.15).sum()),[a[min(max(0,k+o),len(a)-1)].astype(np.uint8) for o in (-60,-20,-2,0,3,20,60,110)]
with P(6) as ex: R=sorted(ex.map(f,glob.glob('src/*.mp4')),key=lambda r:float(r[0]))
json.dump({r[0]:r[1] for r in R},open('hit.json','w')); print([r[:5] for r in R])
rows=[]
for r in R:
    im=np.hstack(r[5]).copy(); cv2.putText(im,r[0],(2,12),0,.42,(0,255,255),1); rows.append(im)
while len(rows)%3: rows.append(np.zeros_like(rows[0]))
n=len(rows)//3; cv2.imwrite('hitsheet.jpg',np.hstack([np.vstack(rows[i*n:(i+1)*n]) for i in range(3)]),[1,85])
