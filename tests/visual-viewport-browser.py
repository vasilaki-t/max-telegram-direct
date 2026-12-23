"""Keyboard viewport shrink/restore keeps composer visible without blocking pinch zoom."""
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
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Viewport test','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':'message '+str(i)+' text '*8,'out':False} for i in range(1,50)], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="49"]').wait_for()
 pg.locator('#write').fill('Synthetic draft')
 reduced=max(300,int(h*.52))
 pg.evaluate('''(ht)=>{window.vvheight=ht;window.vvscale=1;Object.defineProperty(visualViewport,"height",{configurable:true,get:()=>vvheight});Object.defineProperty(visualViewport,"scale",{configurable:true,get:()=>vvscale});visualViewport.dispatchEvent(new Event("resize"));}''',reduced)
 app=pg.locator('#app').bounding_box();composer=pg.locator('#composer').bounding_box()
 assert abs(app['height']-reduced)<=1 and composer['y']+composer['height']<=reduced+1
 assert pg.evaluate('()=>nearLatest()')
 assert pg.locator('#write').input_value()=='Synthetic draft'
 pg.evaluate('''()=>{vvscale=1.5;visualViewport.dispatchEvent(new Event("resize"));}''')
 assert pg.evaluate('()=>document.querySelector("#app").style.getPropertyValue("--visible-height")===""')
 pg.evaluate('''(ht)=>{vvscale=1;vvheight=ht;visualViewport.dispatchEvent(new Event("resize"));}''',h)
 assert abs(pg.locator('#app').bounding_box()['height']-h)<=1
 assert pg.locator('#write').input_value()=='Synthetic draft' and not errors,errors
 print(w,h,'keyboard viewport',reduced,'composer visible; pinch zoom untouched; draft preserved');b.close()
