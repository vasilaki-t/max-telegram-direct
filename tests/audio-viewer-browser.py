"""Synthetic local attachment downloads, bounds, and stale-file cancellation."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
import io,wave
f=io.BytesIO()
with wave.open(f,'wb') as a:a.setnchannels(1);a.setsampwidth(2);a.setframerate(8000);a.writeframes(bytes(16000))
wav=f.getvalue()
# Silence-only test fixtures exercise the existing media decoder, not generated content.
def silent_wav(seconds):
 f=io.BytesIO()
 with wave.open(f,'wb') as a:a.setnchannels(1);a.setsampwidth(2);a.setframerate(8000);a.writeframes(bytes(16000*seconds))
 return f.getvalue()
long_wavs=[silent_wav(45),silent_wav(46)]
revision=[0];file_calls=[];transient=[False]

def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 if '/file/' in path:file_calls.append(path)
 if path.endswith('/file/3'):
  if transient[0]:return route.fulfill(status=503,body='temporary',headers=headers)
  return route.fulfill(status=200,body=long_wavs[revision[0]],headers={**headers,'Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':'attachment; filename=long.wav','Content-Type':'application/octet-stream'})
 if path.endswith('/file/1'):
  assert route.request.headers.get('authorization')=='Bearer synthetic'
  return route.fulfill(status=200,body=wav,headers={**headers,'Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':"attachment; filename=sample.wav",'Content-Type':'application/octet-stream'})
 if path.endswith('/file/5'):return route.fulfill(status=200,body=wav,headers={**headers,'Content-Type':'application/octet-stream','Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':'attachment; filename=next.wav'})
 if path.endswith('/file/2'):return route.fulfill(status=200,body=b'<html>not audio</html>',headers={**headers,'Content-Type':'application/octet-stream'})
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Files','preview':'Test','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Attachment','out':False,'media':{'label':'sample.wav','download':True}},{'id':2,'text':'Wrong','out':False,'media':{'label':'fake.mp3','download':True}},{'id':3,'text':'Long','out':False,'media':{'label':'long.wav','download':True}},{'id':4,'text':'Video','out':False,'media':{'label':'movie.webm','download':True}},{'id':5,'text':'Next','out':False,'media':{'label':'next.wav','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[{'id':3,'text':'Other long','out':False,'media':{'label':'long.wav','download':True}}],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click()
 play=pg.locator('[data-audio="1"]');play.wait_for();play.click();pg.locator('#audio-viewer').wait_for(state='visible')
 pg.wait_for_function('()=>el("audio-player").readyState>=1')
 assert pg.evaluate('()=>el("audio-player").paused&&el("audio-player").duration===1')
 assert pg.locator('#media-prev-item').is_disabled() and not pg.locator('#media-next-item').is_disabled()
 assert pg.locator('#media-item-count').inner_text().startswith('1 из 4')
 before=len(file_calls)
 with pg.expect_download() as original:pg.locator('#media-download-original').click()
 assert original.value.suggested_filename=='sample.wav' and original.value.path().read_bytes()==wav
 assert len(file_calls)==before and pg.evaluate('()=>el("audio-player").paused')
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 pg.locator('#media-rate').focus();pg.keyboard.press('ArrowRight');assert pg.evaluate('()=>el("audio-player").currentTime<.05')
 pg.locator('#media-rate').select_option('0.5');assert pg.evaluate('()=>el("audio-player").playbackRate===0.5&&el("audio-player").paused')
 pg.locator('#media-rate').select_option('2')
 assert pg.evaluate('()=>el("audio-player").playbackRate===2&&el("audio-player").paused')
 pg.locator('#audio-close').focus();pg.keyboard.press('ArrowRight');pg.wait_for_function('()=>Math.abs(el("audio-player").currentTime-el("audio-player").duration)<.05')
 pg.keyboard.press('ArrowLeft');pg.wait_for_function('()=>el("audio-player").currentTime<.05')
 pg.locator('#media-rate').select_option('1.5')
 assert pg.evaluate('()=>el("audio-player").playbackRate===1.5')
 pg.evaluate('()=>el("audio-player").play()');pg.wait_for_function('()=>!el("audio-player").paused')
 pg.locator('#audio-jump-message').click();assert pg.locator('[data-message-id="1"]').evaluate('(n)=>n.classList.contains("media-jump")');assert pg.evaluate('()=>!audioUrl&&!mediaOriginal&&!mediaFilename&&el("media-download-original").disabled&&!el("audio-player").getAttribute("src")&&el("audio-player").paused')
 pg.locator('[data-audio="2"]').click();pg.get_by_text('Неподдерживаемый аудиофайл. Попробуйте скачать вложение.').wait_for()
 assert pg.locator('#audio-viewer').is_hidden()
 with pg.expect_download() as dl:pg.locator('[data-file="1"]').click()
 assert dl.value.path().read_bytes()==wav
 play.click();pg.locator('#audio-viewer').wait_for(state='visible');assert pg.locator('#media-rate').input_value()=='1.5';pg.evaluate('()=>back()')
 assert pg.locator('#audio-viewer').is_hidden() and pg.evaluate('()=>!audioUrl&&!el("audio-player").getAttribute("src")')
 pg.locator('[data-peer="1"]').click();long=pg.locator('[data-audio="3"]');long.wait_for()
 def open_long():
  long.click();pg.locator('#audio-viewer').wait_for(state='visible')
  pg.wait_for_function('()=>el("audio-player").readyState>=1')
  assert pg.evaluate('()=>el("audio-player").paused')
 before=len(file_calls);open_long();assert pg.evaluate('()=>el("audio-player").duration===45')
 pg.evaluate('()=>el("audio-player").currentTime=12');pg.locator('#audio-close').click()
 open_long();pg.wait_for_function('()=>Math.abs(el("audio-player").currentTime-12)<.05')
 assert pg.evaluate('()=>el("audio-player").paused') and 'Позиция сохранена' in pg.locator('#audio-status').inner_text()
 pg.locator('#audio-close').click();assert len(file_calls)==before+2
 pg.evaluate('()=>select("2")');long.wait_for();open_long();assert pg.evaluate('()=>el("audio-player").currentTime<.05')
 pg.locator('#audio-close').click();pg.evaluate('()=>select("1")');long.wait_for();open_long()
 pg.wait_for_function('()=>Math.abs(el("audio-player").currentTime-12)<.05');pg.locator('#audio-close').click()
 revision[0]=1;open_long();assert pg.evaluate('()=>el("audio-player").duration===46&&el("audio-player").currentTime<.05')
 pg.evaluate('()=>el("audio-player").currentTime=10');pg.locator('#audio-close').click()
 open_long();pg.wait_for_function('()=>Math.abs(el("audio-player").currentTime-10)<.05')
 pg.evaluate('()=>el("audio-player").currentTime=46');pg.locator('#audio-close').click()
 open_long();assert pg.evaluate('()=>el("audio-player").currentTime<.05')
 pg.evaluate('()=>el("audio-player").currentTime=15')
 before=len(file_calls);pg.locator('#audio-close').focus();pg.keyboard.press('Alt+ArrowDown');pg.wait_for_function('()=>audioMid==="5"&&el("audio-player").readyState>=1')
 assert pg.evaluate('()=>el("audio-player").paused&&el("audio-player").playbackRate===1.5&&mediaRates.video===1') and file_calls[-1].endswith('/file/5') and len(file_calls)==before+1
 assert pg.locator('#media-next-item').is_disabled() and pg.locator('#media-item-count').inner_text().startswith('4 из 4')
 pg.locator('#audio-close').focus();pg.keyboard.press('Alt+ArrowUp');pg.wait_for_function('()=>audioMid==="3"&&Math.abs(el("audio-player").currentTime-15)<.05')
 assert pg.evaluate('()=>el("audio-player").paused')
 assert len(file_calls)==before+2 and file_calls[-1].endswith('/file/3')
 assert not any(x.endswith('/file/4') for x in file_calls)
 pg.locator('#audio-close').click()
 assert pg.evaluate('()=>playbackPositions.size===1')
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="audio"]').click()
 pg.locator('#media-query').fill('long.wav')
 # A temporary file failure from the filtered catalog does not discard
 # its scope. Retrying explicitly fetches just that file and returns to
 # the same filtered gallery; no unrelated neighbor is made available.
 transient[0]=True;before=len(file_calls)
 pg.locator('[data-catalog-action="audio"][data-catalog-id="3"]').click()
 retry=pg.locator('#download-retry');retry.wait_for(state='visible')
 assert len(file_calls)==before+1 and pg.evaluate('()=>downloadRetry.catalog.query')=='long.wav'
 transient[0]=False;retry.click();pg.wait_for_function('()=>audioMid==="3"&&el("audio-player").readyState>=1')
 assert len(file_calls)==before+2 and file_calls[-2:]==['/api/dialogs/1/file/3','/api/dialogs/1/file/3'] and pg.locator('#audio-back-catalog').is_visible()
 before=len(file_calls);assert pg.locator('#media-neighbors').is_hidden()
 pg.locator('#audio-close').focus();pg.keyboard.press('Alt+ArrowDown');pg.keyboard.press('Alt+ArrowUp')
 assert len(file_calls)==before and pg.evaluate('()=>audioMid')=='3'
 pg.locator('#audio-back-catalog').click()
 assert pg.locator('#media-browser').is_visible() and pg.locator('[data-media-filter="audio"]').get_attribute('aria-pressed')=='true' and len(file_calls)==before
 assert pg.evaluate('()=>document.activeElement.dataset.catalogId')=='3'
 assert pg.locator('#media-query').input_value()=='long.wav'
 pg.locator('#media-query').fill('')
 pg.locator('[data-catalog-action="audio"][data-catalog-id="3"]').click();pg.wait_for_function('()=>audioMid==="3"&&el("audio-player").readyState>=1')
 # Newest-first catalog order is 5,3,2,1; unlike the chronological
 # timeline, Previous from 3 must open 5 (never the unrelated video).
 assert pg.locator('#media-item-count').inner_text()=='2 из 4 в подборке'
 before=len(file_calls);pg.locator('#media-prev-item').click();pg.wait_for_function('()=>audioMid==="5"&&el("audio-player").readyState>=1')
 assert len(file_calls)==before+1 and file_calls[-1].endswith('/file/5') and pg.locator('#media-prev-item').is_disabled()
 pg.locator('#media-next-item').click();pg.wait_for_function('()=>audioMid==="3"&&el("audio-player").readyState>=1')
 assert len(file_calls)==before+2 and file_calls[-1].endswith('/file/3')
 pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click();assert pg.locator('#audio-back-catalog').is_hidden() and pg.evaluate('()=>audioCatalogReturn===null')
 pg.evaluate('()=>reset()');assert pg.evaluate('()=>playbackPositions.size===0&&mediaRates.audio===1&&mediaRates.video===1')
 assert not errors,errors;print(w,'explicit WAV playback, safe format guard, download unchanged and chat cleanup pass');b.close()
