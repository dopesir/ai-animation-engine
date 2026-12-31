import sys,time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge")); n,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); g=b.new_page(viewport={'width':w,'height':h}); e=[]; g.on('pageerror',lambda x:e.append(str(x))); t=time.time()
    import os; g.goto('file:///'+os.path.abspath(n+'.html').replace('\\','/')+(sys.argv[4] if len(sys.argv)>4 else '')); g.screenshot(path=(sys.argv[5] if len(sys.argv)>5 else n)+'.png'); print(e or 'ok',round(time.time()-t,1),'s'); b.close()
