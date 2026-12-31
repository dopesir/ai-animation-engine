"""python grid.py MUSIC LOW HIGH   -> exact beat between LOW and HIGH beats a minute, and how loud each beat is (find the drop and the end there)."""
import subprocess,sys,numpy as np,json
SR=8000; y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32)
H=40; n=len(y)//H; e=np.sqrt((y[:n*H].reshape(-1,H)**2).mean(1)+1e-9); o=np.maximum(0,np.diff(np.log(e+.01),prepend=0)); fps=SR/H
best=(0,)
for bpm in np.arange(float(sys.argv[2]),float(sys.argv[3]),.02):
    p=60/bpm*fps
    for ph in np.arange(0,p,1):
        i=(ph+np.arange(int((n-ph-2)/p))*p).astype(int); s=(o[i]+o[i+1]).mean()
        if s>best[0]: best=(s,bpm,ph/fps)
s,bpm,ph=best; b=60/bpm; print('bpm',round(bpm,2),'beat',round(b,4),'first',round(ph,3))
k=np.arange(int((n/fps-ph)/b)); r=[float(np.sqrt((y[int((ph+i*b)*SR):int((ph+(i+1)*b)*SR)]**2).mean())) for i in k]
for a in range(0,len(k),4): print(round(ph+a*b,2),[round(v,3) for v in r[a:a+4]],end=' | ' if a%8==0 else '\n')
json.dump({'bpm':bpm,'beat':b,'first':ph},open('grid.json','w'))
