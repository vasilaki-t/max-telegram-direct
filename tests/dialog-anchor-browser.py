"""Navigate chats by keyboard, respect filtered results/IME, restore mobile focus."""
import json,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
now=datetime.now(timezone.utc).replace(second=0,microsecond=0)
state={'ids':list(range(1,81)),'rename':{},'at':{1:now.isoformat(),2:(now-timedelta(days=2)).isoformat(),3:'broken',4:42}}
def title(i):return state['rename'].get(i) or {12:"Семён Иванов",13:"Ёлка дома",14:"Иван Семёнов"}.get(i,f"Chat {i}")
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':str(i),'title':title(i),'preview':'Смета янвАрь' if i==12 else 'Test','unread':3 if i==1 else 0,'at':state['at'].get(i)} for i in state['ids']]},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{'messages':[],'older':False})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="80"]').wait_for()
 a=pg.locator('[data-peer="1"]');stamp=a.locator('.dialog-time')
 assert stamp.inner_text()==pg.evaluate('(d)=>dialogStamp(new Date(d),new Date())',state['at'][1])
 assert a.locator('.badge').bounding_box()['y']>stamp.bounding_box()['y']
 assert pg.locator('[data-peer="2"] .dialog-time').count()==1
 assert pg.locator('[data-peer="3"] .dialog-time,[data-peer="4"] .dialog-time,[data-peer="5"] .dialog-time').count()==0
 state['at'][1]=(now-timedelta(days=12)).isoformat();pg.evaluate('()=>listDialogs()')
 assert a.locator('.dialog-time').inner_text()==pg.evaluate('(d)=>dialogStamp(new Date(d),new Date())',state['at'][1])
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 pg.evaluate('()=>el("dialogs").scrollTop=1200')
 anchor=pg.evaluate('()=>{const r=el("dialogs"),top=r.getBoundingClientRect().top,b=[...r.querySelectorAll("[data-peer]")].find(b=>b.getBoundingClientRect().bottom>top);return [b.dataset.peer,b.getBoundingClientRect().top-top]}')
 state['ids']=[81,82,83]+state['ids'];pg.evaluate('()=>listDialogs()')
 offset=pg.evaluate('(id)=>[...el("dialogs").querySelectorAll("[data-peer]")].find(b=>b.dataset.peer===id).getBoundingClientRect().top-el("dialogs").getBoundingClientRect().top',anchor[0])
 assert abs(offset-anchor[1])<3,(anchor,offset)
 # On phones the list is display:none while a chat is open. Refresh
 # reorders it without layout metrics; Back restores the actual old anchor.
 pg.locator(f'[data-peer="{int(anchor[0])+1}"]').click()
 if w<=640:assert pg.locator('#dialogs').is_hidden()
 state['ids']=[85,86]+state['ids'];pg.evaluate('()=>listDialogs()')
 if w<=640:pg.locator('#back').click()
 else:pg.evaluate('()=>back()')
 restored=pg.evaluate('(id)=>[...el("dialogs").querySelectorAll("[data-peer]")].find(b=>b.dataset.peer===id).getBoundingClientRect().top-el("dialogs").getBoundingClientRect().top',anchor[0])
 assert abs(restored-anchor[1])<3,(anchor,restored)
 pg.evaluate('()=>el("dialogs").scrollTop=0');state['ids']=[84]+state['ids'];pg.evaluate('()=>listDialogs()')
 assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='84' and pg.evaluate('()=>el("dialogs").scrollTop')==0
 pg.locator('#search').fill('иванов   семен');assert pg.locator('[data-peer]').count()==1 and pg.locator('[data-peer="12"]').is_visible()
 pg.locator('#search').fill('смета январь');assert pg.locator('[data-peer]').count()==0
 assert pg.locator('#list-option-panel').is_hidden();pg.locator('#list-options').click();pg.locator('#search-preview').check();assert pg.locator('[data-peer="12"]').is_visible() and pg.locator('#dialog-search-count').inner_text()=='Найдено чатов: 1 · имя и последнее сообщение'
 assert pg.locator('[data-peer="12"] .dialog-preview').inner_text()=='Последнее: Смета янвАрь'
 pg.locator('#search').fill('иванов смета');assert pg.locator('[data-peer="12"]').is_visible()
 pg.locator('#search-preview').uncheck();pg.locator('#list-options').click();assert pg.locator('[data-peer]').count()==0
 pg.locator('#search').fill('елка');assert pg.locator('[data-peer="13"]').is_visible()
 pg.locator('#search').fill('');assert pg.evaluate('()=>el("dialogs").scrollTop')==0
 pg.locator('[data-peer="84"]').focus();state['ids'].remove(84);pg.evaluate('()=>listDialogs()');assert pg.evaluate('()=>document.activeElement.id')=='search'
 pg.locator('[data-peer="12"]').click();pg.locator('#write').fill('saved draft')
 assert pg.locator('#room-name').inner_text()=='Семён Иванов' and pg.locator('#room-name').get_attribute('title')=='Семён Иванов'
 state['rename'][12]='Новое название группы';pg.evaluate('()=>listDialogs()')
 assert pg.locator('#room-name').inner_text()=='Новое название группы' and pg.locator('#room-name').get_attribute('title')=='Новое название группы'
 assert pg.locator('#write').input_value()=='saved draft'
 assert pg.evaluate('()=>peer')=='12'
 state['ids'].remove(12);pg.evaluate('()=>listDialogs()')
 assert pg.locator('#room-name').inner_text()=='Новое название группы' and pg.locator('#room-avatar').is_visible()
 pg.evaluate('()=>back()');assert pg.locator('#room-name').get_attribute('title') is None
 assert not errors,errors
 print(w,h,'reordered list preserves visible anchor; top stays top; flexible search and focus restoration pass');b.close()
