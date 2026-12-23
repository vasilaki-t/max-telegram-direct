"""Chat opens with compact top controls; settings remain reachable."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Long chat name for mobile viewport without overflow','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':'message '+str(i)+' text '*8,'out':False} for i in range(1,50)], 'older':False},'/api/telegram/notifications':{'available':True,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="49"]').wait_for()
 pg.locator('#chat-tools').click();btn=pg.locator('#text-size')
 font=lambda:pg.locator('.message-text').first.evaluate('(n)=>getComputedStyle(n).fontSize')
 assert font()=='16px'
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 btn.click();assert font()=='18.4px'
 assert pg.locator('#write').evaluate('(n)=>getComputedStyle(n).fontSize')=='18.4px'
 pg.evaluate('()=>{const r=el("timeline");r.scrollTop=r.scrollHeight/2}')
 anchor=pg.evaluate('()=>{const r=el("timeline"),t=r.getBoundingClientRect().top,n=[...el("messages").children].find(n=>n.getBoundingClientRect().bottom>t);return [n.dataset.messageId,n.getBoundingClientRect().top-t]}')
 btn.click();assert font()=='20.8px'
 assert abs(pg.evaluate('(id)=>[...el("messages").children].find(n=>n.dataset.messageId===id).getBoundingClientRect().top-el("timeline").getBoundingClientRect().top',anchor[0])-anchor[1])<3
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch-new');pg.reload();pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="49"]').wait_for();assert font()=='20.8px'
 pg.locator('#chat-tools').click();btn.click();assert font()=='16px'
 assert pg.evaluate('()=>Object.keys(localStorage).sort()')==['max-ui-text-size']
 pg.evaluate('()=>{Object.defineProperty(window,"localStorage",{configurable:true,get(){throw Error("denied")}})}')
 btn.click();assert font()=='18.4px'
 pg.locator('#chat-tools').click();assert pg.locator('#app-toolbar').is_hidden() and pg.locator('#timeline').bounding_box()['height']>=h*.60
 assert not errors,errors
 print(w,h,'three text sizes, composer, history anchor, preference-only storage, compact toolbar pass');b.close()
