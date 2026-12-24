"""Linkify explicit HTTP(S) text, without preview traffic or unsafe URL schemes."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
message='Open https://safe.example/path?x=1, (https://safe.example/page(a)).\nhttp://example.test/ ok; https://safe.example/path?x=1.  javascript:alert(1) data:text/html,<x> https://user:password@bad.test/ foohttps://bad.test/ https://bad.test\\fake.'
external=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname=='safe.example':
  external.append((route.request.url,route.request.headers.get('referer')))
  return route.fulfill(status=200,body='Synthetic external page',content_type='text/html')
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Links test','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':message,'out':False}], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500);ctx.route('**/*',mock);pg=ctx.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script('window.copied=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async v=>copied.push(v)}});')
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('.message-link').first.wait_for()
 assert pg.locator('.message-text').text_content()==message
 links=pg.locator('.message-link')
 assert links.count()==4,links.all_text_contents()
 assert links.all_text_contents()==['https://safe.example/path?x=1','https://safe.example/page(a)','http://example.test/','https://safe.example/path?x=1']
 assert not external
 pg.locator('[data-message-menu="1"]').click()
 copy=pg.locator('[data-message-action="copy-urls"]');assert '3' in copy.inner_text() and pg.evaluate('()=>!copied.length')
 copy.click();pg.wait_for_function('()=>copied.length===1')
 assert pg.evaluate('()=>copied[0]')=='https://safe.example/path?x=1\nhttps://safe.example/page(a)\nhttp://example.test/' and not external
 assert pg.locator('#message-actions').is_hidden()
 pg.evaluate('''()=>{window.fallbackCalls=0;document.execCommand=()=>{fallbackCalls++;return true;};navigator.clipboard.writeText=()=>new Promise((resolve,reject)=>window.rejectCopy=reject);}''')
 pg.locator('[data-message-menu="1"]').click();copy.click();pg.wait_for_function('()=>typeof rejectCopy==="function"')
 pg.evaluate('()=>{hideScreen();rejectCopy(new Error("denied"));}');pg.wait_for_timeout(50)
 assert pg.evaluate('()=>fallbackCalls===0') and not external
 pg.locator('#show-screen').click()
 assert links.first.get_attribute('rel')=='noopener noreferrer' and links.first.get_attribute('target')=='_blank'
 with ctx.expect_page() as popup:links.first.click()
 pop=popup.value;pop.wait_for_load_state();assert pop.locator('body').inner_text()=='Synthetic external page'
 assert external==[('https://safe.example/path?x=1',None)],external
 assert pop.evaluate('()=>window.opener===null')
 assert not errors,errors
 print(w,'HTTP(S) links preserve text, reject credentials/schemes, and open only on click without referrer');b.close()
