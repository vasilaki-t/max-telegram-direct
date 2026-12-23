"""No real Telegram/MAX API requests. Browser routes a fake signed-launch flow."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'origin':'first','unauthorized':False,'dialogs':True}; requests=[]
def mock(route):
 url=urlparse(route.request.url);path=url.path
 if url.netloc=='max-test.local':
  if path=='/api-origin.json':body=json.dumps({'apiOrigin':f"https://{state['origin']}.trycloudflare.com"});ctype='application/json'
  else:
   f=root/path.lstrip('/');body=f.read_bytes();ctype={'html':'text/html','js':'application/javascript','css':'text/css'}.get(f.suffix[1:],'text/plain')
  return route.fulfill(status=200,body=body,content_type=ctype)
 if url.hostname not in ['first.trycloudflare.com','second.trycloudflare.com']:return route.abort()
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, POST, OPTIONS','Access-Control-Allow-Headers':'authorization,content-type'})
 headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'}; auth=route.request.headers.get('authorization');requests.append((url.hostname,path,auth))
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'test-'+url.hostname},'/api/web/session':{},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Synthetic preview','unread':1}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Synthetic message','out':False,'at':'2026-12-23T10:00:00Z'}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False},'/api/telegram/logout':{'phase':'idle'}}
 if state['unauthorized'] and path.endswith('/history'):return route.fulfill(status=401,headers=headers,body='{"detail":"expired"}')
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.route('**/*',mock)
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.get_by_text('Synthetic message').wait_for()
 assert pg.evaluate('()=>location.hash===""&&typeof globalThis.history.pushState==="function"')
 pg.locator('#write').fill('private draft')
 state['unauthorized']=True;pg.evaluate('()=>fetchHistory("latest").catch(handle)')
 pg.locator('#retry-load').wait_for(state='visible');assert pg.locator('#workspace').is_hidden();assert pg.locator('#write').input_value()==''
 assert pg.evaluate('()=>access===""&&drafts.size===0&&rows.length===0')
 state['unauthorized']=False;pg.locator('#retry-load').click();pg.locator('[data-peer="1"]').wait_for(state='visible')
 state['origin']='second';pg.evaluate('()=>boot()');pg.locator('[data-peer="1"]').wait_for(state='visible')
 assert any(host=='second.trycloudflare.com' and path=='/api/auth' for host,path,_ in requests)
 assert all(auth!='Bearer test-first.trycloudflare.com' for host,_,auth in requests if host=='second.trycloudflare.com'),requests
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).endsWith('/api/dialogs')?new Promise(resolve=>{window.releaseOld=()=>resolve(new Response(JSON.stringify({dialogs:[{id:"old",title:"Old private chat",preview:"Old",unread:0}]}),{headers:{"Content-Type":"application/json"}}));}):original(url,opts);window.pendingOld=listDialogs().catch(handle);}''')
 pg.on('dialog',lambda d:d.accept());pg.locator('#unlink').click();pg.locator('#gate').wait_for(state='visible')
 pg.evaluate('async()=>{releaseOld();await pendingOld;}')
 assert pg.evaluate('()=>dialogs.length===0&&access===""&&rows.length===0')
 assert pg.get_by_text('Old private chat').count()==0
 assert not errors,errors
 print(w,'old delayed dialog blocked; authorization failure restores entry, clears private state; changed API never receives prior bearer');b.close()
