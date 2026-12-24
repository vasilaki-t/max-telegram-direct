"""Synthetic history updates: stable scroll position and new message count."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'count':420,'fail_latest':False};calls=[]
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
 from urllib.parse import parse_qs
 before=int(parse_qs(url.query).get('before',[state['count']+1])[0]);first=max(1,before-50)
 messages=[{'id':i,'text':f'Synthetic message {i} '+('long text '*12),'out':False,'at':'2026-12-23T10:00:00Z'} for i in range(first,before)]
 if path.endswith('/history'):
  calls.append(before)
  if state['fail_latest'] and not url.query:return route.fulfill(status=503,headers=headers,body='{"detail":"try again"}')
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':messages,'older':first>1},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="420"]').wait_for()
 before=len(calls);pg.locator('#room-name').click();pg.locator('#chat-info-start').click()
 assert pg.locator('#timeline').evaluate('(n)=>n.scrollTop===0') and pg.evaluate('()=>document.activeElement.id')=='timeline'
 assert len(calls)==before
 pg.keyboard.press('Control+End');pg.wait_for_function('()=>nearLatest()')
 assert len(calls)==before
 pg.keyboard.press('Control+Home');assert pg.locator('#timeline').evaluate('(n)=>n.scrollTop===0')
 pg.locator('#write').fill('Draft unchanged');pg.locator('#write').press('Control+End')
 assert pg.locator('#write').input_value()=='Draft unchanged' and pg.evaluate('()=>document.activeElement.id')=='write'
 for first in [321,271,221,171,121,71,21,1]:
  pg.locator('#older').click();pg.locator(f'[data-message-id="{first}"]').wait_for()
  assert pg.locator('[data-message-id]').count()<=240
 assert pg.locator('#older').is_hidden() and pg.locator('#history-limit').is_visible()
 assert pg.locator('[data-message-id]').first.get_attribute('data-message-id')=='1'
 assert pg.locator('[data-message-id]').last.get_attribute('data-message-id')=='240'
 n=len(calls);pg.evaluate('()=>fetchHistory("latest")');assert len(calls)==n
 assert pg.locator('#jump-unread').is_hidden()
 assert pg.locator('#history-later').is_visible()
 pg.locator('#history-later').click();pg.locator('[data-message-id="260"]').wait_for()
 assert pg.locator('[data-message-id]').last.get_attribute('data-message-id')=='260'
 assert pg.locator('[data-message-id]').count()==240 and pg.locator('#older').is_visible()
 pg.locator('#history-later').click();pg.locator('[data-message-id="310"]').wait_for()
 assert pg.locator('[data-message-id]').last.get_attribute('data-message-id')=='310'
 assert pg.locator('[data-message-id]').count()==240
 pg.locator('#older').click();pg.locator('[data-message-id="21"]').wait_for()
 assert pg.locator('[data-message-id]').last.get_attribute('data-message-id')=='260'
 assert pg.locator('#history-later').is_visible()
 state['fail_latest']=True;pg.locator('#room-name').click();pg.locator('#chat-info-end').click();pg.wait_for_function('()=>!returningLatest')
 assert pg.locator('[data-message-id="21"]').count()==1
 assert pg.locator('#history-limit').is_visible()
 state['fail_latest']=False;pg.locator('#timeline').focus();pg.keyboard.press('Control+End');pg.locator('[data-message-id="420"]').wait_for()
 assert pg.locator('[data-message-id]').count()==50 and pg.locator('#history-limit').is_hidden() and pg.evaluate('()=>nearLatest()&&!historyWindow')
 assert pg.locator('#write').input_value()=='Draft unchanged'
 assert not errs,errs;print(w,'pages through 420 messages within 240 cap, historical window stays stable, failed jump preserves history, latest returns');b.close()
