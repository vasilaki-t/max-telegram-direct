"""Navigate chats by keyboard, respect filtered results/IME, restore mobile focus."""
import json,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
now=datetime.now(timezone.utc).replace(second=0,microsecond=0)
history_calls=[];global_fixture=[False];missing_global=set();rate_global=set()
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
 if path.endswith('/history'):
  history_calls.append(path)
  if global_fixture[0]:
   id=int(path.split('/')[3]);
   if id in rate_global:return route.fulfill(status=429,body='{}',headers=headers,content_type='application/json')
   if id in missing_global:return route.fulfill(status=404,body='{}',headers=headers,content_type='application/json')
   vals[path]={'messages':[{'id':1,'text':'Найдено Ёлочка <script>' if id==85 else 'Nothing','out':False,'sender_name':'Synthetic author','at':'2026-12-23T10:15:00Z'}],'older':False}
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
 global_fixture[0]=True;before=len(history_calls)
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).endsWith("/api/dialogs/85/history")?new Promise((resolve,reject)=>{window.abortGlobalTest=()=>{window.fetch=original;reject(new Error("aborted"));};opts.signal.addEventListener("abort",window.abortGlobalTest,{once:true});}):original(url,opts);}''')
 pg.locator('#global-message-open').click();q=pg.locator('#global-message-query');q.fill('елочка');pg.locator('#global-message-run').click()
 pg.wait_for_function('()=>typeof abortGlobalTest==="function"');pg.evaluate('()=>hideScreen()')
 assert pg.locator('#global-message-search').is_hidden() and q.input_value()=='' and pg.locator('#global-message-results li').count()==0
 pg.locator('#show-screen').click();assert len(history_calls)==before
 pg.locator('#search').fill('Chat 86');pg.locator('#global-message-open').click();q.fill('Nothing')
 scope=pg.locator('#global-message-scope');scope.select_option('favorite');assert pg.locator('#global-message-run').is_disabled() and len(history_calls)==before
 scope.select_option('visible');assert pg.locator('#global-message-scope-count').inner_text()=='Будет проверено чатов: 1'
 pg.locator('#global-message-run').click();pg.wait_for_function('()=>el("global-message-status").textContent.startsWith("Проверено чатов: 1")')
 assert history_calls[before:]==['/api/dialogs/86/history'] and pg.locator('[data-global-result="86:1"]').is_visible()
 assert 'Synthetic author' in pg.locator('[data-global-result="86:1"] small').inner_text()
 q.focus();q.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.globalResult')=='86:1'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.id')=='global-message-query' and q.input_value()=='Nothing'
 assert len(history_calls)==before+1
 q.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.globalResult')=='86:1'
 pg.locator('#global-message-close').click();pg.locator('#search').fill('');before=len(history_calls)
 # A disappeared first chat must not discard the other explicitly
 # requested four conversations; no extra scans or retries.
 missing_global.add(85)
 pg.locator('#global-message-open').click();q.fill('Nothing');pg.locator('#global-message-run').click()
 pg.wait_for_function('()=>el("global-message-status").textContent.startsWith("Проверено чатов: 4")')
 assert 'недоступно: 1' in pg.locator('#global-message-status').inner_text() and pg.locator('[data-global-result="86:1"]').is_visible()
 assert len(history_calls)==before+5 and pg.locator('[data-global-result="85:1"]').count()==0
 # Narrow already retrieved matches by exact chat without another scan.
 result_chat=pg.locator('#global-result-chat');assert result_chat.is_visible()
 assert result_chat.locator('option').count()==5 and pg.locator('[data-global-result]').count()==4
 result_chat.select_option('86');assert pg.locator('[data-global-result]').count()==1 and pg.locator('[data-global-result="86:1"]').is_visible()
 assert len(history_calls)==before+5
 result_chat.select_option('all');assert pg.locator('[data-global-result]').count()==4 and len(history_calls)==before+5
 missing_global.clear();pg.locator('#global-message-close').click();before=len(history_calls)
 pg.locator('#global-message-open').click();q.fill('елочка');assert scope.input_value()=='recent'
 assert len(history_calls)==before and pg.locator('#global-message-results li').count()==0 and pg.locator('#global-result-chat-label').is_hidden()
 pg.locator('#global-message-run').click();pg.wait_for_function('()=>el("global-message-status").textContent.startsWith("Проверено чатов: 5")')
 assert len(history_calls)==before+5 and pg.locator('[data-global-result="85:1"]').is_visible()
 assert pg.locator('[data-global-result="85:1"] mark').inner_text()=='Ёлочка' and pg.locator('#global-message-results script').count()==0
 # Sync ticks must preserve the actual result node and its focus.
 pg.evaluate('()=>{window.globalResultNode=el("global-message-results").querySelector("[data-global-result]");globalResultNode.focus();paintSync()}')
 assert pg.evaluate('()=>globalResultNode===el("global-message-results").querySelector("[data-global-result]")&&document.activeElement===globalResultNode')
 pg.locator('[data-global-result="85:1"]').click();pg.wait_for_function('()=>peer==="85"&&el("messages").querySelector(".media-jump")')
 assert pg.locator('#global-message-search').is_hidden() and q.input_value()=='' and pg.locator('#global-message-results li').count()==0
 # A same-chat result from the latest page must navigate out of an old
 # loaded window instead of pretending the result is unavailable.
 pg.locator('#write').fill('keep draft')
 pg.evaluate('()=>{rows=[{id:0,text:"Old window",out:false}];historyWindow=true;renderMessages();openGlobalMessageSearch()}')
 q.fill('елочка');scope.select_option('visible');pg.locator('#global-message-run').click()
 pg.wait_for_function('()=>el("global-message-status").textContent.startsWith("Проверено чатов:")')
 before=len(history_calls)
 # Count the explicit return request separately from legitimate 4s
 # background latest polls in this already selected conversation.
 pg.evaluate('()=>{window.historyKinds=[];const original=fetchHistory;fetchHistory=(kind="latest")=>{historyKinds.push(kind);return original(kind);}}')
 pg.locator('[data-global-result="85:1"]').click()
 pg.wait_for_function('()=>!historyWindow&&el("messages").querySelector(".media-jump")')
 assert pg.evaluate('()=>historyKinds.filter(k=>k==="return").length')==1
 assert history_calls[before:] and set(history_calls[before:])=={'/api/dialogs/85/history'} and pg.locator('#write').input_value()=='keep draft'
 assert pg.evaluate('()=>document.activeElement.id')=='timeline'
 # Rate limits remain global stop conditions, unlike missing chats.
 pg.evaluate('()=>back()');rate_global.add(85);before=len(history_calls)
 pg.locator('#global-message-open').click();q.fill('Nothing');pg.locator('#global-message-run').click()
 pg.wait_for_function('()=>el("global-message-status").textContent.startsWith("Поиск прерван")')
 assert history_calls[before:]==['/api/dialogs/85/history'] and pg.locator('#global-message-run').is_disabled()
 assert not errors,errors
 print(w,h,'reordered list preserves visible anchor; top stays top; flexible search and focus restoration pass');b.close()
