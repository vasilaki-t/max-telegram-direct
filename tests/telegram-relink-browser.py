"""A revoked Telegram link clears the previous account but keeps web authorization."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'conflict':False,'linked':True,'new':False};calls=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 calls.append((path,route.request.headers.get('authorization')))
 if path=='/api/telegram/qr':state.update(linked=True,conflict=False,new=True)
 if state['conflict'] and path.endswith('/history'):
  return route.fulfill(status=409,headers=headers,content_type='application/json',body='{"detail":"Conflict"}')
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked' if state['linked'] else 'idle'},'/api/telegram/qr':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'2' if state['new'] else '1','title':'New account chat' if state['new'] else 'Old account chat','preview':'Preview','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Old private synthetic message','out':False}], 'older':False},'/api/dialogs/2/history':{'messages':[{'id':2,'text':'New private synthetic message','out':False}], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.get_by_text('Old private synthetic message').wait_for()
 pg.locator('#write').fill('old private draft')
 state['conflict']=True;pg.evaluate('()=>refreshLinked(true)')
 assert pg.locator('#workspace').is_visible() and pg.get_by_text('Old private synthetic message').is_visible()
 state['linked']=False;pg.evaluate('()=>refreshLinked(true)')
 pg.locator('#gate').wait_for(state='visible')
 assert pg.locator('#workspace').is_hidden() and pg.locator('#write').input_value()==''
 assert pg.get_by_text('Old private synthetic message').count()==0
 assert pg.evaluate('()=>access==="synthetic"&&drafts.size===0&&rows.length===0&&dialogs.length===0&&pending.size===0')
 assert pg.locator('#link').is_enabled()
 pg.locator('#link').click();pg.locator('[data-peer="2"]').click();pg.get_by_text('New private synthetic message').wait_for()
 assert pg.locator('#write').input_value()=='' and pg.get_by_text('Old account chat').count()==0
 assert [path for path,_ in calls].count('/api/auth')==1
 assert ('/api/telegram/qr','Bearer synthetic') in calls
 assert not errors,errors
 print(w,'ordinary conflict retains account; revoked link clears private data and allows QR relink');b.close()
