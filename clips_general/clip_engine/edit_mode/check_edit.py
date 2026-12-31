"""Measures a finished edit against guides/EDIT_TEST.md part A. python check_edit.py PLAN VIDEO"""
import hashlib,json,os,re,subprocess,sys,numpy as np
from concurrent.futures import ThreadPoolExecutor as T
P=json.load(open(sys.argv[1],encoding='utf8')); V=sys.argv[2]; S=P['shots']; B=P['beat']; B0=S[0]['at']; t=lambda b:(b-B0)*B
def pic():
    r=subprocess.run(['ffmpeg','-v','error','-i',V,'-an','-vf','scale=54:96:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout; return np.frombuffer(r,np.uint8).reshape(-1,96,54,3).astype(np.int16)
def beats():  # the beat as it really sounds in the finished file: best fitting grid on the low drum hits
    y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V,'-ac','1','-ar','8000','-af','lowpass=f=150','-f','f32le','-'],capture_output=True).stdout,np.float32); n=len(y)//40
    e=np.sqrt((y[:n*40].reshape(-1,40)**2).mean(1)+1e-9); o=np.maximum(0,np.diff(e,prepend=0)); p=B*200
    best=max((sum(o[(ph+np.arange(int((n-ph-3)/p))*p).astype(int)+j].mean() for j in (0,1,2)),ph) for ph in np.arange(0,p,.5)); return (best[1]+1)/200
def loud():
    x=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',V,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',x)[-1]),float(re.findall(r'Peak:\s+(-?[\d.]+)',x)[-1])
with T(3) as ex: a,b,c=ex.submit(pic),ex.submit(beats),ex.submit(loud); a=a.result(); ph=b.result(); I,pk=c.result()
d=np.abs(np.diff(a,axis=0)).mean((1,2,3)); m=a.mean((1,2,3)); u=np.maximum(0,np.diff(m)); off=lambda x:abs((x-ph+B/2)%B-B/2)
hits=[]; cuts=[]
for s in S:
    h=t(s['at']+s['hit']); lo=max(0,int((h-.2)*60)); hi=int((h+.2)*60); k=(d+u)[lo:hi]; c0=int(round(t(s['at'])*60))-1
    if s['hit']and lo<=c0<hi: k=k.copy(); k[c0-lo]=0
    hits.append(off((lo+int(k.argmax())+1)/60))
    if s['at']>B0: cuts.append(off((c0+1)/60) if d[c0-1:c0+2].max()>6 else 9)
Y=((a/255.)**2.2)@np.array([.2126,.7152,.0722]); Y=Y.mean((1,2)); ext=[Y[0]]; flash=[]; lo=Y[0]; hi=Y[0]; up=False  # a flash: brightness up by a tenth and down again
for i,v in enumerate(Y):
    if not up:
        lo=min(lo,v)
        if v>lo+.1: up=True; hi=v; start=i
    else:
        hi=max(hi,v)
        if v<hi-.1: flash.append(start/60); up=False; lo=v
flash=np.array(flash); sec=max([int(((flash>=x)&(flash<x+1)).sum()) for x in flash] or [0])
R={'hits_on_beat':(round(float(np.mean(np.array(hits)<=.05)),2),.9),'cuts_on_beat':(round(float(np.mean(np.array(cuts)<=.05)),2),.8),'flashes_in_a_second':(sec,3),'loudness':(I,-14),'peak':(pk,-1),'dark_start_end':(round(float(min(m[0],m[-1])),1),12)}
ok={'hits_on_beat':R['hits_on_beat'][0]>=.9,'cuts_on_beat':R['cuts_on_beat'][0]>=.8,'flashes_in_a_second':sec<=3,'loudness':abs(I+14)<=1,'peak':pk<=-1,'dark_start_end':R['dark_start_end'][0]>=12}
mu=P['music']; T_=[float(s['src']) for s in S]
ok['music_licence']=mu.get('licence') in ('CC0','CC BY','own') and bool(mu.get('source')); ok['no_moment_twice']=len(set(T_))==len(T_) and all(abs(x-y)>=4 for x,y in zip(T_,T_[1:]))
ok={k:bool(v) for k,v in ok.items()}
json.dump({'video':V,'kind':'edit','sha256':hashlib.sha256(open(V,'rb').read()).hexdigest(),'passed':all(ok.values()),'checks':ok,'measured':{k:v[0] for k,v in R.items()}},open(os.path.splitext(V)[0]+'_engine_check.json','w'),indent=1)
print(V,'PASS' if all(ok.values()) else 'FAIL '+','.join(k for k in ok if not ok[k])); print('  ',{k:v[0] for k,v in R.items()},'worst hit',round(max(hits),3),'beat phase',round(ph,3),'off beat:',[s['src'] for s,x in zip(S,hits) if x>.05])
sys.exit(0 if all(ok.values()) else 1)
