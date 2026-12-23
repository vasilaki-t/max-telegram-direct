"""Synthetic history updates: stable scroll position and new message count."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'count':50}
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
 messages=[{'id':i,'text':f'Synthetic message {i} '+('long text '*12),'out':False,'at':'2026-12-23T10:00:00Z'} for i in range(1,state['count']+1)]
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':messages,'older':False},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('#messages [data-message-id]').last.wait_for()
 pg.evaluate('()=>{const rail=document.querySelector("#timeline");rail.scrollTop=100;window.msgRef=document.querySelector("#messages [data-message-id]");window.chatRef=document.querySelector("#dialogs button");}')
 pg.locator('#jump-latest').wait_for(state='visible');assert 'К последним' in pg.locator('#jump-latest').inner_text()
 pg.locator('#jump-latest').click();assert pg.locator('#jump-latest').is_hidden()
 assert pg.evaluate('()=>nearLatest()')
 pg.evaluate('()=>el("timeline").scrollTop=100')
 pg.locator('#jump-latest').wait_for(state='visible')
 pg.evaluate('async()=>{await fetchHistory("latest");await listDialogs();}')
 assert pg.evaluate('()=>msgRef===document.querySelector("#messages [data-message-id]")&&chatRef===document.querySelector("#dialogs button")')
 assert abs(pg.locator('#timeline').evaluate('(e)=>e.scrollTop')-100)<5
 state['count']=51;pg.evaluate('()=>fetchHistory("latest")')
 pg.locator('#jump-latest').wait_for(state='visible');assert '1' in pg.locator('#jump-latest').inner_text()
 assert abs(pg.locator('#timeline').evaluate('(e)=>e.scrollTop')-100)<5
 pg.evaluate('()=>fetchHistory("latest")');assert '1' in pg.locator('#jump-latest').inner_text()
 pg.locator('#jump-latest').click();assert pg.locator('#jump-latest').is_hidden()
 assert pg.evaluate('()=>nearLatest()')
 assert not errs,errs;print(w,'unchanged refresh preserves DOM and scroll, new message counter correct and jumps to end');b.close()
