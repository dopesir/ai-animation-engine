"""python fetch.py VIDEO_ID 1029.5 3193.3 ...   -> src/TIME.mp4, 5 s around each hit, 60 pictures a second.
Only videos with a permission file in storage/sources/. The middle of the picture is kept; the streamer camera stays outside."""
import subprocess,os,sys,yt_dlp
from concurrent.futures import ThreadPoolExecutor as P
S=[float(x) for x in sys.argv[2:]]
with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True}) as y: i=y.extract_info('https://www.youtube.com/watch?v='+sys.argv[1],download=False)
F=[x for x in i['formats'] if x.get('height')==1080 and x.get('vcodec','none')!='none']; print([(x['format_id'],x.get('fps'),x['protocol'],x['vcodec'][:5],x.get('tbr')) for x in F])
x=max(F,key=lambda x:((x.get('fps') or 0),x['vcodec'].startswith('avc'),x['protocol'].startswith('m3u8'))); print('using',x['format_id']); os.makedirs('src',exist_ok=True)
def g(t):
    o=f'src/{t}.mp4'
    r=subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t-2.2),'-t','5','-i',x['url'],'-an','-vf','fps=60,crop=608:1080','-c:v','libx264','-preset','veryfast','-crf','12',o],capture_output=True,text=True,timeout=85); return t,os.path.getsize(o)//1024 if os.path.exists(o) else 0,r.stderr[-120:]
with P(6) as ex: print([(t,k) if k>50 else (t,k,e) for t,k,e in ex.map(g,S)])
