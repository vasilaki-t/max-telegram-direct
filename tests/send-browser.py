"""Synthetic API only: confirm cross-dialog drafts and retry request IDs."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'fail':False};sends=[]
def mock(route):
 url=urlparse(route.request.url);path=url.path
 if url.netloc=='max-test.local':
  if path=='/api-origin.json':body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'});ctype='application/json'
  else:
   f=root/path.lstrip('/');body=f.read_bytes();ctype={'html':'text/html','js':'application/javascript','css':'text/css'}.get(f.suffix[1:],'text/plain')
  return route.fulfill(status=200,body=body,content_type=ctype)
 if url.hostname!='first.trycloudflare.com':return route.abort()
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, POST, OPTIONS','Access-Control-Allow-Headers':'authorization,content-type'})
 headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'}
 if path.endswith('/send'):
  data=route.request.post_data_json;sends.append((path,data))
  return route.fulfill(status=503 if state['fail'] else 200,headers=headers,body='{"detail":"Synthetic timeout"}' if state['fail'] else '{}')
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-test-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Chat A','preview':'A','unread':0},{'id':'2','title':'Chat B','preview':'B','unread':0}]},'/api/dialogs/1/history':{'messages':[],'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
def open_chat(pg,id):
 if w<500 and pg.locator('#back').is_visible() and pg.locator('#workspace').evaluate("(e)=>e.classList.contains('show-chat')"):pg.locator('#back').click()
 pg.locator(f'[data-peer="{id}"]').click()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').wait_for();open_chat(pg,'1')
 assert pg.locator('#send').is_disabled()
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).endsWith('/api/dialogs/1/send')?new Promise(resolve=>{window.releaseSend=()=>{window.fetch=original;resolve(new Response("{}",{headers:{"Content-Type":"application/json"}}));};}):original(url,opts);}''')
 pg.locator('#write').fill('first');pg.locator('#send').click();assert pg.locator('#send-status').is_visible()
 pg.locator('#write').fill('newer draft')
 open_chat(pg,'2');pg.locator('#write').fill('second draft')
 pg.evaluate('()=>releaseSend()');pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='second draft'
 open_chat(pg,'1');assert pg.locator('#write').input_value()=='newer draft'
 pg.locator('#write').fill('retry me');state['fail']=True;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='retry me';assert pg.locator('#send-status').is_visible()
 state['fail']=False;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='' and pg.locator('#send').is_disabled()
 assert len(sends)==2 and sends[0][1]['request_id']==sends[1][1]['request_id'],sends
 assert not errors,errors;print(w,'newer drafts preserved across two chats; retry uses same request ID; empty send disabled');b.close()
