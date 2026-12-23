"""Synthetic refresh and offline handling; no real Telegram requests."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'origin':'first','unauthorized':False,'dialogs':True,'fail_dialogs':True,'fail_history':False,'limit':False}; requests=[]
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
 if state['limit'] and path=='/api/dialogs':return route.fulfill(status=429,headers={**headers,'Retry-After':'30'},body='{"detail":"wait"}')
 if (state['fail_dialogs'] and path=='/api/dialogs') or (state['fail_history'] and path.endswith('/history')):return route.fulfill(status=503,headers=headers,body='{"detail":"unavailable"}')
 if state['unauthorized'] and path.endswith('/history'):return route.fulfill(status=401,headers=headers,body='{"detail":"expired"}')
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 context=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500)
 pg=context.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch')
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent==="Не удалось загрузить чаты"')
 assert pg.evaluate('()=>booted&&phase==="linked"')
 assert pg.locator('#workspace').is_visible()
 state['fail_dialogs']=False;pg.locator('#refresh-chats').click()
 pg.locator('[data-peer="1"]').wait_for()
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent.startsWith("Обновлено")')
 pg.locator('[data-peer="1"]').click();pg.get_by_text('Synthetic message').wait_for()
 state['fail_history']=True;pg.locator('#chat-tools').click();pg.locator('#refresh-chats').click()
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent.includes("Не удалось обновить")')
 assert pg.get_by_text('Synthetic message').is_visible()
 state['fail_history']=False;pg.locator('#refresh-chats').click()
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent.startsWith("Обновлено")')
 state['limit']=True;pg.locator('#refresh-chats').click()
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent.includes("подождать")')
 assert pg.locator('#refresh-chats').is_disabled()
 state['limit']=False;pg.evaluate('()=>{blockedUntil=0;paintSync()}')
 context.set_offline(True)
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent.includes("Нет сети")')
 assert pg.get_by_text('Synthetic message').is_visible()
 assert pg.locator('#refresh-chats').is_disabled()
 context.set_offline(False)
 pg.wait_for_function('()=>document.querySelector("#sync-label").textContent.startsWith("Обновлено")')
 assert pg.locator('#refresh-chats').is_enabled()
 assert not errs,errs;print(w,'initial list failure recoverable; cached history retained, manual refresh, rate limit and offline recovery OK');b.close()
