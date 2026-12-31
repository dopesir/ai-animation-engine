"""python scan.py VIDEO_ID CANDIDATES.json   (candidates from find.py) -> hits.json: where the game flashes, explodes or jumps."""
import json,subprocess,sys,yt_dlp,numpy as np
from concurrent.futures import ThreadPoolExecutor as P
C=json.load(open(sys.argv[2],encoding='utf8'))
T=sorted(float(c.get('t') or c.get('peak') or c.get('start')) for c in C); print([round(t) for t in T],list(C[0])[:14])
with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True}) as y: i=y.extract_info('https://www.youtube.com/watch?v='+sys.argv[1],download=False)
f={x['format_id']:x['url'] for x in i['formats'] if x.get('url')}; json.dump(f,open('urls.json','w'))
W,H=128,72
def job(t):
    a=max(0,t-14); r=subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t','28','-i',f.get('269') or f.get('230') or f['18'],'-an','-vf',f'fps=30,scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True,timeout=60).stdout
    p=np.frombuffer(r,np.uint8); p=p[:len(p)//(W*H)*W*H].reshape(-1,H,W).astype(np.int16)[:,8:64,34:94]
    m=np.abs(np.diff(p,axis=0)).mean((1,2)); b=np.maximum(0,np.diff(p.mean((1,2)))); return a,m,b
out=[]
with P(6) as ex:
    for a,m,b in ex.map(job,T):
        s=m/ (m.mean()+1)+b/8; s=s.copy()
        for _ in range(5):
            k=int(s.argmax())
            if s[k]<=0: break
            out.append((round(a+(k+1)/30,2),round(float(m[k]),1),round(float(b[k]),1),round(float(s[k]),2))); s[max(0,k-45):k+45]=0
out.sort(key=lambda x:-x[3]); json.dump(out,open('hits.json','w')); print(len(out),out[:12])
