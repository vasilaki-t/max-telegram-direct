"""Synthetic local attachment downloads, bounds, and stale-file cancellation."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
payload=("<img src=x onerror=alert(1)>\nПривет! привет! [точка.]\n"+"a"*240+" LONG_END"+"\n").encode()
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
  return route.fulfill(status=200,body=payload,headers={**headers,'Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':"attachment; filename=sample.txt",'Content-Type':'application/octet-stream'})
 if path.endswith('/file/3'):return route.fulfill(status=200,body=b'x'*262145,headers={**headers,'Content-Type':'application/octet-stream'})
 if path.endswith('/file/2'):return route.fulfill(status=200,body=b"\x00binary",headers={**headers,'Content-Type':'application/octet-stream'})
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Files','preview':'Test','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Attachment','out':False,'media':{'label':'sample.txt','download':True}},{'id':2,'text':'Wrong','out':False,'media':{'label':'fake.txt','download':True}},{'id':3,'text':'Large','media':{'label':'large.txt','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script("""window.copiedText=null; Object.defineProperty(navigator,'clipboard',{value:{writeText:async(value)=>{window.copiedText=value;}}});""")
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click()
 play=pg.locator('[data-text-preview="1"]');play.wait_for();play.click();pg.locator('#text-viewer').wait_for(state='visible')
 assert pg.locator('#text-viewer-content').text_content()==payload.decode() and pg.locator('#text-viewer-content img').count()==0
 assert pg.locator('#text-file-lines').inner_text()=='Строк: 4'
 assert pg.locator('#text-wrap').get_attribute('aria-pressed')=='true'
 pg.locator('#text-wrap').click();assert pg.locator('#text-wrap').get_attribute('aria-pressed')=='false'
 assert pg.evaluate('()=>el("text-viewer-content").scrollWidth>el("text-viewer-content").clientWidth')
 pg.locator('#text-find').fill('LONG_END');assert pg.locator('#text-viewer-content mark').inner_text()=='LONG_END'
 assert pg.evaluate('()=>el("text-viewer-content").scrollLeft>0')
 pg.locator('#text-wrap').click();assert pg.locator('#text-wrap').get_attribute('aria-pressed')=='true' and pg.evaluate('()=>el("text-viewer-content").scrollLeft===0')
 assert pg.locator('#text-viewer-content').text_content()==payload.decode()
 pg.locator('#text-find').fill('ПРИВЕТ');assert pg.locator('#text-find-status').inner_text()=='1 / 2'
 pg.locator('#text-next').click();assert pg.locator('#text-viewer-content mark').inner_text()=='привет!'[:-1] and pg.locator('#text-find-status').inner_text()=='2 / 2'
 pg.locator('#text-prev').click();assert pg.locator('#text-viewer-content mark').inner_text()=='Привет'
 pg.locator('#text-find').fill('[точка.]');assert pg.locator('#text-find-status').inner_text()=='1 / 1' and pg.locator('#text-viewer-content mark').inner_text()=='[точка.]'
 pg.locator('#text-find').fill('x-no');assert pg.locator('#text-find-status').inner_text()=='Совпадений нет'
 pg.locator('#text-copy').click();pg.get_by_text('Текст скопирован.').wait_for();assert pg.evaluate('()=>window.copiedText')==payload.decode()
 pg.locator('#text-viewer-close').click();assert pg.locator('#text-find').input_value()=='';assert pg.locator('#text-viewer-content').text_content()=='' and pg.locator('#text-file-lines').inner_text()=='' and pg.locator('#text-wrap').get_attribute('aria-pressed')=='true'
 pg.locator('[data-text-preview="2"]').click();pg.get_by_text('Это не обычный текстовый файл. Можно скачать его отдельно.').wait_for()
 pg.locator('[data-text-preview="3"]').click();pg.get_by_text('Просмотр текста доступен до 256 КБ. Скачайте файл отдельно.').wait_for()
 with pg.expect_download() as dl:pg.locator('[data-file="1"]').click()
 assert dl.value.path().read_bytes()==payload
 pg.locator('#chat-media').click();pg.locator('[data-catalog-action="text-preview"][data-catalog-id="1"]').click();pg.locator('#text-viewer').wait_for(state='visible');pg.evaluate('()=>back()')
 assert pg.locator('#text-viewer').is_hidden() and pg.locator('#text-viewer-content').text_content()==''
 assert not errors,errors;print(w,'literal UTF-8 preview, binary/size rejection, download unchanged and chat cleanup pass');b.close()
