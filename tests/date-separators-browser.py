"""Local calendar labels, invalid timestamp, and paging with same-day boundary."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
older_calls=[];fail_page=[True];long_history=[False]
def msg(i,at):return {'id':i,'text':f'Message {i}','out':False,'at':at}
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test','preview':'Text','unread':2}]},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path.endswith('/history'):
  if long_history[0]:
   # Match the gateway's paged history contract; later poll responses
   # must describe this same fixture rather than replacing injected rows.
   before=int(u.query.split('=',1)[1]) if u.query else 91
   start=max(1,before-30)
   data={'messages':[{'id':i,'text':"Длинное сообщение "+str(i-1)+" lorem ipsum "*10,'out':False,'sender':"2",'sender_name':"",'at':f"2026-12-{20+(i-1)//30}T10:00:00Z"} for i in range(start,before)],'older':start>1}
   if u.query:older_calls.append(u.query)
   return route.fulfill(status=200,body=json.dumps(data),headers=headers,content_type='application/json')
  if u.query:
   older_calls.append(u.query)
   if fail_page[0]:return route.fulfill(status=503,body='{"detail":"temporary"}',headers=headers,content_type='application/json')
  data={'messages':[msg(1,'2026-12-20T10:00:00Z'),msg(2,'2026-12-21T20:00:00Z')],'older':False} if u.query else {'messages':[msg(3,'2026-12-22T10:00:00Z'),msg(4,'2026-12-22T20:00:00Z'),msg(5,'2026-12-23T10:00:00Z'),msg(6,'invalid')],'older':True}
 else:data=values.get(path,{})
 return route.fulfill(status=200,body=json.dumps(data),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,timezone_id='Asia/Yekaterinburg').new_page()
 pg.clock.set_fixed_time(__import__('datetime').datetime(2026,12,23,12,tzinfo=__import__('datetime').timezone.utc))
 pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="6"]').wait_for()
 assert pg.locator('.day-divider').all_inner_texts()==['Вчера','Сегодня']
 assert pg.locator('#messages .day-divider time').evaluate_all('(xs)=>xs.map(x=>x.dateTime)')==['2026-12-22','2026-12-23']
 pg.locator('[data-day-jump="2026-12-23"]').click()
 assert pg.locator('#day-picker').is_visible()
 assert pg.locator('[data-pick-day]').evaluate_all('(xs)=>xs.map(x=>x.dataset.pickDay)')==['2026-12-23','2026-12-22']
 assert pg.evaluate('()=>document.activeElement.dataset.pickDay')=='2026-12-23'
 pg.locator('[data-pick-day="2026-12-22"]').click();assert pg.locator('#day-picker').is_hidden()
 assert pg.evaluate('()=>document.activeElement.dataset.dayJump')=='2026-12-22'
 pg.locator('#room-name').click();pg.locator('#chat-info-date').click();assert pg.locator('#day-picker').is_visible()
 assert pg.locator('#day-load-older').is_visible() and not older_calls
 pg.locator('#day-load-older').click();pg.get_by_text('Не удалось загрузить более ранние даты. Повторите попытку.').wait_for()
 assert pg.locator('#day-picker').is_visible() and not pg.locator('#day-load-older').is_disabled()
 fail_page[0]=False;pg.locator('#day-load-older').click();pg.locator('[data-pick-day="2026-12-20"]').wait_for()
 assert pg.locator('#day-picker').is_visible() and pg.locator('#day-load-older').is_hidden()
 assert older_calls==['before=3','before=3'] and pg.locator('#day-load-status').inner_text()==''
 pg.locator('[data-pick-day="2026-12-20"]').click();assert pg.locator('#day-picker').is_hidden()
 assert pg.evaluate('()=>document.activeElement.dataset.dayJump')=='2026-12-20'
 assert pg.locator('.day-divider').all_inner_texts()==['20 декабря 2026 г.','Вчера','Сегодня']
 assert pg.locator('[data-message-id]').count()==6
 pg.clock.set_fixed_time(__import__('datetime').datetime(2026,12,24,12,tzinfo=__import__('datetime').timezone.utc))
 pg.evaluate('()=>fetchHistory("latest")')
 assert pg.locator('.day-divider').all_inner_texts()==['20 декабря 2026 г.','22 декабря 2026 г.','Вчера']
 pg.locator('[data-day-jump="2026-12-22"]').click();assert pg.locator('[data-pick-day]').count()==3
 pg.evaluate('()=>hideScreen()');assert pg.locator('#day-picker').is_hidden() and pg.locator('#day-picker-list').inner_text()==''
 pg.locator('#show-screen').click()
 pg.locator('[data-day-jump="2026-12-22"]').click();pg.evaluate('()=>back()');assert pg.locator('#day-picker').is_hidden()
 # A long real rendered history displays the date of the first visible message.
 long_history[0]=True
 pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="90"]').wait_for()
 pg.evaluate('async()=>{await fetchHistory("older");await fetchHistory("older")}')
 assert older_calls[-2:]==['before=61','before=31'] and pg.locator('[data-message-id]').count()==90
 for mid,day in [(10,'2026-12-20'),(40,'2026-12-21'),(70,'2026-12-22')]:
  pg.evaluate('(mid)=>{const rail=document.querySelector("#timeline"),n=document.querySelector("[data-message-id=\\""+mid+"\\"]");rail.scrollTop+=n.getBoundingClientRect().top-rail.getBoundingClientRect().top+10;}',mid)
  pg.wait_for_function('(day)=>!document.querySelector("#scroll-date").hidden&&document.querySelector("#scroll-date-button").dataset.dateKey===day',arg=day)
  assert pg.locator('#scroll-date-button').is_visible()
  assert pg.locator('#scroll-date-button').bounding_box()['y']>=pg.locator('#timeline').bounding_box()['y']
  assert pg.locator('#scroll-date-button').get_attribute('data-date-key')==day
  before=pg.locator('#timeline').evaluate('(n)=>n.scrollHeight')
  pg.locator('#scroll-date-button').click();assert pg.locator('#day-picker').is_visible()
  assert pg.evaluate('()=>document.activeElement.dataset.pickDay')==day
  pg.keyboard.press('Escape');assert pg.locator('#day-picker').is_hidden()
  pg.evaluate('()=>fetchHistory("latest")')
  assert pg.locator('#timeline').evaluate('(n)=>n.scrollHeight')==before and pg.locator('[data-message-id]').count()==90
 pg.evaluate('()=>back()');assert pg.locator('#scroll-date').get_attribute('hidden') is not None
 assert not errors,errors
 print(w,'local date grouping, older pages, invalid date and midnight update pass');b.close()
