"""Synthetic local attachment downloads, bounds, and stale-file cancellation."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
payload=b"\xef\xbb\xbf"+("<img src=x onerror=alert(1)> Cafe\u0301 ёлка 👩‍💻\r\nПривет! привет! [точка.]\r\n"+"a"*240+" LONG_END"+"\r\n").encode()
file_calls=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 if '/file/' in path:file_calls.append(path)
 if path.endswith('/file/4'):return route.fulfill(status=200,body=b'',headers={**headers,'Content-Type':'application/octet-stream','Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':'attachment; filename=empty.txt'})
 if path.endswith('/file/1'):
  assert route.request.headers.get('authorization')=='Bearer synthetic'
  return route.fulfill(status=200,body=payload,headers={**headers,'Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':"attachment; filename=sample.txt",'Content-Type':'application/octet-stream'})
 if path.endswith('/file/3'):return route.fulfill(status=200,body=b'x'*262145,headers={**headers,'Content-Type':'application/octet-stream'})
 if path.endswith('/file/2'):return route.fulfill(status=200,body=b"\x00binary",headers={**headers,'Content-Type':'application/octet-stream'})
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Files','preview':'Test','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Attachment','out':False,'media':{'label':'sample.txt','download':True}},{'id':2,'text':'Wrong','out':False,'media':{'label':'fake.txt','download':True}},{'id':3,'text':'Large','media':{'label':'large.txt','download':True}},{'id':4,'text':'Empty','media':{'label':'empty.txt','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script("""window.copiedText=null; Object.defineProperty(navigator,'clipboard',{value:{writeText:async(value)=>{window.copiedText=value;}}});""")
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click()
 play=pg.locator('[data-text-preview="1"]');play.wait_for();play.click();pg.locator('#text-viewer').wait_for(state='visible')
 assert pg.locator('#text-viewer-content').text_content()==payload.decode("utf-8-sig") and pg.locator('#text-viewer-content img').count()==0
 assert pg.locator('#text-file-lines').inner_text()=='Строк: 4'
 assert pg.locator('#text-wrap').get_attribute('aria-pressed')=='true'
 pg.locator('#text-wrap').click();assert pg.locator('#text-wrap').get_attribute('aria-pressed')=='false'
 assert pg.evaluate('()=>el("text-viewer-content").scrollWidth>el("text-viewer-content").clientWidth')
 pg.locator('#text-find').fill('LONG_END');assert pg.locator('#text-viewer-content mark').inner_text()=='LONG_END'
 assert pg.evaluate('()=>el("text-viewer-content").scrollLeft>0')
 pg.locator('#text-wrap').click();assert pg.locator('#text-wrap').get_attribute('aria-pressed')=='true' and pg.evaluate('()=>el("text-viewer-content").scrollLeft===0')
 assert pg.locator('#text-viewer-content').text_content()==payload.decode("utf-8-sig")
 pg.locator('#text-find').fill('ПРИВЕТ');assert pg.locator('#text-find-status').inner_text()=='1 / 2'
 pg.locator('#text-next').click();assert pg.locator('#text-viewer-content mark').inner_text()=='привет!'[:-1] and pg.locator('#text-find-status').inner_text()=='2 / 2'
 pg.locator('#text-prev').click();assert pg.locator('#text-viewer-content mark').inner_text()=='Привет'
 pg.locator('#text-find').fill('[точка.]');assert pg.locator('#text-find-status').inner_text()=='1 / 1' and pg.locator('#text-viewer-content mark').inner_text()=='[точка.]'
 pg.locator('#text-find').fill('CAFÉ ЕЛКА');assert pg.locator('#text-viewer-content mark').text_content()=='Cafe\u0301 ёлка'
 pg.locator('#text-find').fill('👩');assert pg.locator('#text-viewer-content mark').text_content()=='👩‍💻'
 assert pg.locator('#text-viewer-content').text_content()==payload.decode("utf-8-sig")
 pg.locator('#text-find').fill('x-no');assert pg.locator('#text-find-status').inner_text()=='Совпадений нет'
 line=pg.locator('#text-line-number');line.fill('2');line.press('Enter')
 assert pg.locator('#text-viewer-content mark').text_content()=='Привет! привет! [точка.]' and pg.locator('#text-find').input_value()=='' and pg.locator('#text-find-status').inner_text()=='Строка 2 из 4'
 line.fill('99');pg.locator('#text-line-go').click();assert pg.locator('#text-find-status').inner_text()=='Укажите строку от 1 до 4.'
 line.fill('4');pg.locator('#text-line-go').click()
 assert pg.locator('#text-viewer-content mark.empty-line-mark').count()==1 and pg.locator('#text-viewer-content').text_content()==payload.decode("utf-8-sig")
 pg.locator('#text-wrap').click();assert pg.locator('#text-viewer-content mark.empty-line-mark').count()==1
 pg.locator('#text-find').fill('LONG_END');assert pg.locator('#text-viewer-content mark').text_content()=='LONG_END' and line.input_value()==''
 fragment=pg.locator('#text-copy-fragment');assert fragment.is_disabled()
 pg.evaluate('()=>{const r=document.createRange();r.selectNodeContents(el("text-viewer-name"));getSelection().removeAllRanges();getSelection().addRange(r);}')
 assert fragment.is_disabled() and pg.evaluate('()=>selectedTextFragment()')==''
 pg.evaluate('()=>{const pre=el("text-viewer-content"),r=document.createRange();r.setStart(pre.firstChild,0);r.setEnd(pre.querySelector("mark").firstChild,4);const s=getSelection();s.removeAllRanges();s.addRange(r);}')
 pg.wait_for_function('()=>!el("text-copy-fragment").disabled')
 expected_fragment=pg.evaluate('()=>selectedTextFragment()');assert expected_fragment.endswith('LONG') and expected_fragment.startswith('<img')
 fragment.click();pg.get_by_text('Фрагмент скопирован.').wait_for();assert pg.evaluate('()=>window.copiedText')==expected_fragment
 pg.evaluate('()=>getSelection().removeAllRanges()');pg.wait_for_function('()=>el("text-copy-fragment").disabled')
 pg.locator('#text-copy').click();pg.get_by_text('Текст скопирован.').wait_for();assert pg.evaluate('()=>window.copiedText')==payload.decode("utf-8-sig")
 before=len(file_calls)
 with pg.expect_download() as direct:pg.locator('#text-download').click()
 assert direct.value.suggested_filename=='sample.txt' and direct.value.path().read_bytes()==payload
 assert len(file_calls)==before and pg.locator('#text-viewer').is_visible()

 pg.locator('#text-jump-message').click();assert pg.locator('[data-message-id="1"]').evaluate('(n)=>n.classList.contains("media-jump")') and pg.locator('#text-viewer').is_hidden();assert pg.locator('#text-find').input_value()=='';assert pg.locator('#text-viewer-content').text_content()=='' and pg.locator('#text-file-lines').inner_text()=='' and pg.locator('#text-wrap').get_attribute('aria-pressed')=='true'
 assert pg.locator('#text-download').is_disabled() and fragment.is_disabled() and pg.evaluate('()=>textBlob===null&&!textFilename&&textSearchData===null')
 pg.locator('[data-text-preview="4"]').click();pg.locator('#text-viewer').wait_for(state='visible')
 assert pg.locator('#text-download').is_enabled() and pg.locator('#text-copy').is_disabled() and line.is_disabled() and pg.locator('#text-line-go').is_disabled()
 before=len(file_calls)
 with pg.expect_download() as empty:pg.locator('#text-download').click()
 assert empty.value.suggested_filename=='empty.txt' and empty.value.path().read_bytes()==b'' and len(file_calls)==before
 pg.locator('#text-viewer-close').click()
 pg.locator('[data-text-preview="2"]').click();pg.get_by_text('Это не обычный текстовый файл. Можно скачать его отдельно.').wait_for()
 pg.locator('[data-text-preview="3"]').click();pg.get_by_text('Просмотр текста доступен до 256 КБ. Скачайте файл отдельно.').wait_for()
 with pg.expect_download() as dl:pg.locator('[data-file="1"]').click()
 assert dl.value.path().read_bytes()==payload
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="file"]').click();pg.locator('#media-query').fill('sample')
 pg.locator('[data-catalog-action="text-preview"][data-catalog-id="1"]').click();pg.locator('#text-viewer').wait_for(state='visible')
 before=len(file_calls);pg.locator('#text-back-catalog').click()
 assert pg.locator('#media-browser').is_visible() and pg.locator('#media-query').input_value()=='sample' and len(file_calls)==before
 assert pg.evaluate('()=>document.activeElement.dataset.catalogId')=='1'
 pg.locator('[data-catalog-action="text-preview"][data-catalog-id="1"]').click();pg.locator('#text-viewer').wait_for(state='visible');pg.evaluate('()=>back()')
 assert pg.locator('#text-viewer').is_hidden() and pg.locator('#text-viewer-content').text_content()==''
 assert not errors,errors;print(w,'literal UTF-8 preview, binary/size rejection, download unchanged and chat cleanup pass');b.close()
