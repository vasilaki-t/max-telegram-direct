"""Synthetic local attachment downloads, bounds, and stale-file cancellation."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
file_calls=[];transient=[False]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 if path.endswith('/file/1'):
  file_calls.append(path)
  if transient[0]:return route.fulfill(status=503,body='temporary',headers=headers)
  assert route.request.headers.get('authorization')=='Bearer synthetic'
  return route.fulfill(status=200,body=b'SYNTHETIC FILE',headers={**headers,'Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':"attachment; filename*=UTF-8''%D1%82%D0%B5%D1%81%D1%82.txt",'Content-Type':'application/octet-stream'})
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Files','preview':'Test','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Attachment','out':False,'media':{'label':'fallback.txt','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();f=pg.locator('[data-file="1"]');f.wait_for()
 with pg.expect_download() as dl:f.click()
 download=dl.value
 assert download.suggested_filename=='тест.txt' and download.path().read_bytes()==b'SYNTHETIC FILE'
 assert pg.locator('#download-label').inner_text()=='Файл передан браузеру.'
 details=pg.locator('#download-details');dismiss=pg.locator('#download-dismiss');assert details.inner_text()=='тест.txt · 14 байт' and dismiss.is_visible() and pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 dismiss.click();assert pg.locator('#download-progress').is_hidden() and details.text_content()=='' and len(file_calls)==1
 transient[0]=True;f.click();retry=pg.locator('#download-retry');retry.wait_for(state='visible')
 assert len(file_calls)==2 and not retry.is_disabled()
 transient[0]=False
 with pg.expect_download() as retry_dl:retry.click()
 assert retry_dl.value.path().read_bytes()==b'SYNTHETIC FILE' and len(file_calls)==3
 assert retry.is_hidden() and details.inner_text()=='тест.txt · 14 байт'
 pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click();assert details.text_content()=='' and pg.locator('#download-progress').is_hidden()
 transient[0]=True;f.click();retry.wait_for(state='visible')
 pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click()
 assert retry.is_hidden() and pg.evaluate('()=>downloadRetry===null')
 transient[0]=False
 transient[0]=True;f.click();retry.wait_for(state='visible');before=len(file_calls);dismiss.click();assert retry.is_hidden() and pg.locator('#download-progress').is_hidden() and len(file_calls)==before;transient[0]=False

 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).includes('/file/')?Promise.resolve(new Response(new Uint8Array([1]),{headers:{'Content-Length':'22020096'}})):original(url,opts);}''')
 f.click();pg.get_by_text('Вложения доступны до 20 МБ.').wait_for()
 assert f.is_enabled() and retry.is_hidden()
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).includes('/file/')?Promise.resolve(new Response(new ReadableStream({start(c){c.enqueue(new Uint8Array(21*1024*1024));c.close();}}))):original(url,opts);}''')
 f.click();pg.get_by_text('Вложения доступны до 20 МБ.').wait_for()
 assert f.is_enabled()
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).includes('/file/')?new Promise(resolve=>{window.releaseFile=()=>resolve(new Response(new Uint8Array([2]),{headers:{'Content-Length':'1'}}));}):original(url,opts);}''')
 f.click();pg.locator('#download-cancel').wait_for(state='visible');pg.locator('#download-cancel').click()
 assert pg.get_by_text('Загрузка отменена.').is_visible() and retry.is_hidden()
 pg.evaluate('()=>releaseFile()');assert f.is_enabled()
 pg.evaluate("""()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).includes('/file/')?Promise.resolve(new Response(new ReadableStream({start(c){window.streamFile=c;}}),{headers:{'Content-Length':'4096'}})):original(url,opts);}""")
 f.click();pg.wait_for_function('()=>!!window.streamFile&&!!downloadTask?.idleTimer')
 timer=pg.evaluate('()=>downloadTask.idleTimer')
 pg.evaluate('()=>streamFile.enqueue(new Uint8Array(2048))')
 pg.get_by_text('Загрузка: 50% · 2 КБ / 4 КБ').wait_for()
 assert pg.evaluate('()=>downloadTask.idleTimer')!=timer and pg.evaluate('()=>!!downloadTask.totalTimer')
 pg.locator('#download-cancel').click();assert pg.evaluate('()=>downloadTask===null')
 pg.evaluate('()=>streamFile.close()')
 pg.evaluate("""()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).includes('/file/')?new Promise(resolve=>{window.releaseFile=()=>resolve(new Response(new Uint8Array([2]),{headers:{'Content-Length':'1'}}));}):original(url,opts);}""")
 pg.evaluate('''()=>{window.clickedDownload=false;const original=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){if(this.download)window.clickedDownload=true;return original.call(this);};}''')
 f.click();pg.locator('#download-cancel').wait_for(state='visible')
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click()
 pg.evaluate('()=>releaseFile()');pg.wait_for_timeout(100)
 assert pg.locator('#download-progress').is_hidden() and pg.evaluate('()=>downloadTask===null&&!clickedDownload')
 assert not errors,errors
 print(w,'authorized synthetic download, filename, size limit, cancel and chat-switch isolation pass');b.close()
