"""Copy only the explicitly selected synthetic message; no clipboard reads or network."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
calls=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 calls.append(path)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Copy test','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Текст <script>\nsynthetic line','out':False},{'id':2,'text':'Second text','out':True},{'id':3,'text':'','media':{'label':'File','download':False}}], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script('''(()=>{window.copied=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>copied.push(t)}});})()''')
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-copy="1"]').wait_for()
 assert pg.evaluate('()=>copied.length===0') and pg.locator('[data-copy="3"]').count()==0
 pg.locator('[data-copy="1"]').click()
 assert pg.evaluate('()=>copied')==['Текст <script>\nsynthetic line']
 assert pg.locator('[data-copy="1"]').inner_text()=='✓'
 assert pg.locator('#copy-status').inner_text()=='Текст скопирован.'
 pg.evaluate('''()=>{Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async()=>{throw Error("denied")}}});document.execCommand=(name)=>{if(name!=="copy")throw Error("unexpected");copied.push(document.activeElement.value);return true;};}''')
 pg.locator('[data-copy="2"]').click()
 assert pg.evaluate('()=>copied.at(-1)')=='Second text' and pg.locator('.clipboard-helper').count()==0
 pg.evaluate('()=>{document.execCommand=()=>false;}')
 pg.locator('[data-copy="1"]').click();pg.get_by_text('Буфер обмена недоступен.',exact=False).wait_for()
 assert pg.locator('.clipboard-helper').count()==0
 assert '/api/dialogs/1/send' not in calls and not errors, errors
 print(w,'explicit message copy, exact plain text, fallback, no network/send pass');b.close()
