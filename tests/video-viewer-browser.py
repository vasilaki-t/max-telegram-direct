"""Synthetic local attachment downloads, bounds, and stale-file cancellation."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
import tempfile,subprocess
with tempfile.TemporaryDirectory() as tmp:
 path=Path(tmp)/'sample.webm'
 subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=160x90:d=1:r=10','-c:v','libvpx','-an',str(path)],check=True)
 video=path.read_bytes()
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 if path.endswith('/file/1'):
  assert route.request.headers.get('authorization')=='Bearer synthetic'
  return route.fulfill(status=200,body=video,headers={**headers,'Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':"attachment; filename=sample.webm",'Content-Type':'application/octet-stream'})
 if path.endswith('/file/2'):return route.fulfill(status=200,body=b'<html>not audio</html>',headers={**headers,'Content-Type':'application/octet-stream'})
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Files','preview':'Test','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Attachment','out':False,'media':{'label':'sample.webm','download':True}},{'id':2,'text':'Wrong','out':False,'media':{'label':'fake.mp4','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click()
 play=pg.locator('[data-video="1"]');play.wait_for();play.click();pg.locator('#audio-viewer').wait_for(state='visible')
 pg.wait_for_function('()=>el("video-player").readyState>=1')
 assert pg.evaluate('()=>el("video-player").paused&&Math.abs(el("video-player").duration-1)<.1&&el("video-player").videoWidth===160')
 pg.locator('#media-rate').select_option('2.5');assert pg.evaluate('()=>el("video-player").playbackRate===2.5&&el("video-player").paused&&mediaRates.audio===1')
 pg.locator('#media-rate').select_option('2')
 assert pg.evaluate('()=>el("video-player").playbackRate===2&&el("video-player").paused')
 pg.locator('#media-forward').click();pg.wait_for_function('()=>Math.abs(el("video-player").currentTime-el("video-player").duration)<.05')
 pg.locator('#media-back').click();pg.wait_for_function('()=>el("video-player").currentTime<.05')
 pg.locator('#media-rate').select_option('1.5')
 assert pg.evaluate('()=>el("video-player").playbackRate===1.5')
 pg.evaluate('()=>el("video-player").play()');pg.wait_for_function('()=>!el("video-player").paused')
 pg.locator('#audio-close').click();assert pg.evaluate('()=>!audioUrl&&!el("video-player").getAttribute("src")&&el("video-player").paused')
 pg.locator('[data-video="2"]').click();pg.get_by_text('Неподдерживаемый видеофайл. Попробуйте скачать вложение.').wait_for()
 assert pg.locator('#audio-viewer').is_hidden()
 with pg.expect_download() as dl:pg.locator('[data-file="1"]').click()
 assert dl.value.path().read_bytes()==video
 play.click();pg.locator('#audio-viewer').wait_for(state='visible');assert pg.locator('#media-rate').input_value()=='1.5';pg.evaluate('()=>back()')
 assert pg.locator('#audio-viewer').is_hidden() and pg.evaluate('()=>!audioUrl&&!el("video-player").getAttribute("src")')
 assert not errors,errors;print(w,'explicit WebM playback, safe format guard, download unchanged and chat cleanup pass');b.close()
