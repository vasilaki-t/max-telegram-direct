"""Synthetic history updates: stable scroll position and new message count."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'count':420,'fail_latest':False,'hold':False};calls=[];pending=[]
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
 messages=[{'id':i,'text':('Ёлочка искомая ' if i in (280,240) else 'Synthetic message ')+str(i)+' '+('long text '*12),'out':False,'sender':'100','sender_name':'Known author','at':'2026-12-23T10:00:00Z',**({'media':{'label':'older.pdf','download':True}} if i==280 else {})} for i in range(first,before)]
 if path.endswith('/history'):
  calls.append(before)
  if state['fail_latest'] and not url.query:return route.fulfill(status=503,headers=headers,body='{"detail":"try again"}')
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':messages,'older':first>1},'/api/telegram/notifications':{'enabled':False,'available':False}}
 if state['hold'] and path.endswith('/history') and url.query:
  pending.append((route,headers,json.dumps(values.get(path,{}))));return
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="420"]').wait_for()
 pg.locator('#find-message').click();pg.locator('#message-query').fill('елочка')
 if w<=400:pg.locator('#message-filter-toggle').click()
 assert pg.locator('.message-match').count()==0
 state['hold']=True;pg.locator('#search-older').click();pg.wait_for_function('()=>!!searchScan')
 pg.wait_for_timeout(100);assert pending
 pg.locator('#message-author').select_option('id:100');assert pg.evaluate('()=>!searchScan')
 state['hold']=False;route,headers,body=pending.pop();route.fulfill(status=200,headers=headers,body=body)
 pg.locator('[data-message-id="321"]').wait_for();assert [i for i in calls if i<421]==[371]
 pg.locator('#message-author').select_option('all');pg.locator('#message-kind').select_option('file');pg.locator('#message-query').fill('');assert pg.locator('.message-match').count()==0
 pg.locator('#search-older').click();pg.wait_for_function('()=>!searchScan&&messageMatch==="280"')
 pg.locator('#message-kind').select_option('all');pg.locator('#message-query').fill('елочка');assert pg.locator('.message-match-current').get_attribute('data-message-id')=='280'
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='280'
 assert [i for i in calls if i<421]==[371,321]
 pg.locator('#message-results-open').click();assert pg.locator('[data-search-result="280"]').is_visible()
 pg.locator('#message-results-earlier').click();pg.wait_for_function('()=>!searchScan&&messageMatches.includes("240")')
 assert pg.locator('#message-results').is_visible() and pg.locator('[data-search-result="240"]').is_visible()
 assert pg.locator('#message-results-progress').inner_text()=='Найдено раньше.'
 assert [i for i in calls if i<421]==[371,321,271]
 state['hold']=True;pg.locator('#message-results-earlier').click();pg.wait_for_function('()=>!!searchScan')
 pg.wait_for_timeout(100);assert pending
 pg.locator('#message-results-close').click();assert pg.evaluate('()=>!searchScan') and pg.locator('#message-results-progress').inner_text()==''
 state['hold']=False;route,headers,body=pending.pop();route.fulfill(status=200,headers=headers,body=body)
 pg.locator('[data-message-id="171"]').wait_for()
 pg.evaluate('()=>fetchHistory("return")');pg.locator('#message-query').fill('absent completely');n=len([i for i in calls if i<421]);pg.locator('#search-older').click()
 pg.wait_for_function('()=>!searchScan&&searchScanResult.includes("5 страниц")')
 assert len([i for i in calls if i<421])-n==5 and pg.locator('[data-message-id]').count()<=240
 pg.locator('#search-older').click();pg.wait_for_function('()=>!searchScan&&!older')
 assert 'начало истории' in pg.locator('#message-search-count').inner_text()
 assert pg.locator('#search-older').is_hidden()
 pg.locator('#message-close').click();assert pg.evaluate('()=>!searchScan&&searchScanResult===""')
 assert not errs,errs;print(w,'explicit older search, normalized query, five-page cap, end of history and cancellation state pass');b.close()
