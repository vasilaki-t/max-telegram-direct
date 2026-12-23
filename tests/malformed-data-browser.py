"""Reject invalid API payloads before replacing loaded data; recover on refresh."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'bad_dialogs':False,'bad_history':False,'revision':1}
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Saved chat','preview':'Old','unread':1}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Saved message','out':False}], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if state['bad_dialogs'] and path=='/api/dialogs': data={'dialogs':[{'id':'2','title':'Partial invalid list','unread':0},{'id':None,'title':None}]}
 elif state['bad_history'] and path.endswith('/history'):data={'messages':[{'id':2,'text':'Partial invalid history'},{'id':None,'text':'bad'}],'older':False}
 elif state['revision']==2 and path=='/api/dialogs':data={'dialogs':[{'id':1,'title':'Saved chat','preview':'Fresh','unread':0}]}
 elif state['revision']==2 and path.endswith('/history'):data={'messages':[{'id':'2','text':'Fresh message','out':False},{'id':'1','text':'Saved message','out':False}],'older':False}
 else:data=vals.get(path,{})
 return route.fulfill(status=200,body=json.dumps(data),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.get_by_text('Saved message').wait_for()
 state['bad_dialogs']=True
 pg.evaluate('()=>refreshLinked(true)')
 assert pg.get_by_text('Saved message').is_visible() and pg.locator('[data-peer="1"]').count()==1
 assert pg.get_by_text('Partial invalid list').count()==0
 assert 'Не удалось обновить' in pg.locator('#sync-label').inner_text()
 state.update(bad_dialogs=False,bad_history=True)
 pg.evaluate('()=>refreshLinked(true)')
 assert pg.get_by_text('Saved message').is_visible() and pg.get_by_text('Partial invalid history').count()==0
 assert 'Не удалось обновить' in pg.locator('#sync-label').inner_text()
 state.update(bad_history=False,revision=2)
 pg.evaluate('()=>refreshLinked(true)')
 pg.get_by_text('Fresh message').wait_for()
 assert pg.locator('#messages [data-message-id]').evaluate_all('(xs)=>xs.map(x=>x.dataset.messageId)')==['1','2']
 assert 'Обновлено' in pg.locator('#sync-label').inner_text()
 assert not errors,errors
 print(w,'malformed records retain cached chats/history; valid response restores sync and ordering');b.close()
