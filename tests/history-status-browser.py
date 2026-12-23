"""Synthetic refresh and offline handling; no real Telegram requests."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'origin':'first','unauthorized':False,'dialogs':True,'fail_dialogs':False,'fail_history':True,'limit':False}; requests=[]; pending=[]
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
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'test-'+url.hostname},'/api/web/session':{},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Synthetic preview','unread':1},{'id':'2','title':'Empty chat','preview':'','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Synthetic message','out':False,'at':'2026-12-23T10:00:00Z'}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False},'/api/telegram/logout':{'phase':'idle'}}
 if path=='/api/dialogs/1/history' and state['fail_history']=='hold':pending.append((route,headers));return
 if path=='/api/dialogs/2/history':return route.fulfill(status=200,headers=headers,body='{"messages":[],"older":false}')
 if state['limit'] and path=='/api/dialogs':return route.fulfill(status=429,headers={**headers,'Retry-After':'30'},body='{"detail":"wait"}')
 if (state['fail_dialogs'] and path=='/api/dialogs') or (state['fail_history'] and path.endswith('/history')):return route.fulfill(status=503,headers=headers,body='{"detail":"unavailable"}')
 if state['unauthorized'] and path.endswith('/history'):return route.fulfill(status=401,headers=headers,body='{"detail":"expired"}')
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 context=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500)
 pg=context.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch')
 pg.locator('[data-peer="1"]').click();pg.locator('#retry-history').wait_for(state='visible')
 assert pg.locator('#blank').inner_text()=='Не удалось загрузить историю.'
 pg.evaluate('()=>{Object.defineProperty(navigator,"onLine",{configurable:true,value:false});paintSync()}');pg.wait_for_function('()=>el("retry-history").disabled')
 assert 'Нет сети' in pg.locator('#blank').inner_text()
 pg.evaluate('()=>{Object.defineProperty(navigator,"onLine",{configurable:true,value:true});paintSync()}');pg.wait_for_function('()=>historyState==="error"&&!el("retry-history").disabled')
 state['fail_history']='hold'
 pg.locator('#retry-history').click();pg.wait_for_function('()=>historyState==="loading"')
 assert pg.locator('#blank').inner_text()=='Загружаем историю…' and pg.locator('#retry-history').is_hidden()
 pg.wait_for_timeout(100);assert pending
 state["fail_history"]=False;pending.pop()[0].fulfill(status=200,headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'},body='{"messages":[{"id":1,"text":"Recovered","out":false}],"older":false}')
 pg.get_by_text('Recovered').wait_for();assert pg.locator('#blank').is_hidden() and pg.locator('#retry-history').is_hidden()
 state['fail_history']=False
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click();pg.wait_for_function('()=>historyState==="ready"')
 assert pg.locator('#blank').inner_text()=='Нет сообщений' and pg.locator('#retry-history').is_hidden()
 assert not errs,errs;print(w,'history error, offline guard, retry loading and successful empty states pass');b.close()
