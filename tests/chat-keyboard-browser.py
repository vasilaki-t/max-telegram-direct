"""Navigate chats by keyboard, respect filtered results/IME, restore mobile focus."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
history_calls=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':str(i),'title':t,'preview':'Test','unread':2 if i in (1,3) else 0} for i,t in enumerate(['Alpha','Beta','Gamma','Delta'],1)]},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path.endswith('/history'):history_calls.append(path)
 if path=='/api/dialogs/4/history':vals[path]={'messages':[{'id':1,'text':'First'},{'id':2,'text':'','media':{'label':'No preview','download':False}},{'id':3,'text':'Third'},{'id':4,'text':'Fourth'}],'older':False}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{'messages':[],'older':False})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').wait_for()
 search=pg.locator('#search');search.focus();search.press('ArrowDown')
 assert pg.evaluate('()=>document.activeElement.dataset.peer')=='1'
 pg.keyboard.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.peer')=='2'
 pg.keyboard.press('End');assert pg.evaluate('()=>document.activeElement.dataset.peer')=='4'
 pg.keyboard.press('Home');assert pg.evaluate('()=>document.activeElement.dataset.peer')=='1'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.id')=='search'
 search.fill('Beta');search.dispatch_event('keydown',{'key':'Enter','isComposing':True});assert pg.evaluate('()=>peer===""')
 search.press('Enter');pg.wait_for_function('()=>peer==="2"')
 assert pg.evaluate('()=>document.activeElement.id')=='room-name'
 if w<500:
  pg.locator('#back').click();assert pg.evaluate('()=>document.activeElement.dataset.peer')=='2'
 else:pg.evaluate('()=>back(true)')
 assert pg.evaluate('()=>document.activeElement.dataset.peer')=='2'
 pg.locator('[data-peer="2"]').press('Escape');assert pg.evaluate('()=>document.activeElement.id')=='search'
 search.press('Escape');assert search.input_value()=='' and pg.locator('[data-peer]').count()==4
 search.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.dataset.peer')=='4'
 pg.locator('[data-peer="4"]').press('Enter');pg.wait_for_function('()=>peer==="4"')
 pg.locator('#write').fill('private draft')
 # Search from chat info works even when the chat list is visually hidden.
 pg.locator('#room-name').click();before=len(history_calls)
 pg.locator('#chat-info-global-search').click()
 assert pg.locator('#global-message-search').is_visible() and pg.locator('#chat-info').is_hidden()
 assert pg.locator('#global-message-query').input_value()=='' and len(history_calls)==before
 pg.locator('#global-message-query').fill('Third');pg.locator('#global-message-run').click()
 pg.wait_for_function('()=>el("global-message-status").textContent.startsWith("Проверено чатов:")')
 assert pg.locator('[data-global-result="4:3"]').is_visible()
 pg.locator('#global-message-close').click()
 assert pg.evaluate('()=>peer==="4"&&document.activeElement.id==="room-name"') and pg.locator('#write').input_value()=='private draft'
 pg.keyboard.press('Control+Shift+F');assert pg.locator('#message-search').is_visible() and pg.evaluate('()=>document.activeElement.id')=='message-query'
 pg.keyboard.press('Escape');assert pg.locator('#message-search').is_hidden()
 pg.keyboard.press('Control+k');pg.wait_for_function('()=>document.activeElement.id==="search"')
 if w<640:
  assert pg.evaluate('()=>peer===""')
  search.fill('Delta');search.press('Enter');pg.wait_for_function('()=>peer==="4"')
 else:assert pg.evaluate('()=>peer==="4"')
 assert pg.locator('#write').input_value()=='private draft'
 pg.keyboard.press('Alt+Shift+H');assert pg.locator('#privacy-cover').is_visible()
 pg.keyboard.press('Control+k');assert pg.locator('#privacy-cover').is_visible() and pg.evaluate('()=>document.activeElement.id')=='show-screen'
 pg.locator('#show-screen').click();assert pg.locator('#write').input_value()=='private draft'
 pg.evaluate('()=>back()')
 search.fill('Alpha');search.press('Enter');pg.wait_for_function('()=>peer==="1"')
 pg.evaluate('()=>back()');search.fill('Gamma');search.press('Enter');pg.wait_for_function('()=>peer==="3"')
 pg.evaluate('()=>back()');search.fill('');search.focus()
 assert pg.locator('#recent-search-panel').is_visible()
 assert pg.locator('[data-recent-peer]').evaluate_all('(xs)=>xs.map(n=>n.dataset.recentPeer)')[:2]==['3','1']
 assert pg.evaluate('()=>!Object.keys(localStorage).some(k=>String(localStorage[k]).includes("Gamma"))')
 # Recent chats participate in keyboard traversal in their visible order.
 search.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.recentPeer')=='3'
 pg.keyboard.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.recentPeer')=='1'
 pg.keyboard.press('Home');pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.id')=='search'
 search.press('ArrowDown');pg.keyboard.press('End');pg.keyboard.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.peer')=='1'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>!!document.activeElement.dataset.recentPeer')
 pg.locator('[data-recent-peer="1"]').focus();pg.keyboard.press('Enter');pg.wait_for_function('()=>peer==="1"')
 pg.evaluate('()=>back()');search.focus()
 assert pg.locator('[data-recent-peer]').first.get_attribute('data-recent-peer')=='1'
 search.press('Enter');pg.wait_for_function('()=>peer==="1"');pg.evaluate('()=>back()');search.focus()
 pg.locator('#recent-search-close').click();assert pg.locator('#recent-search-panel').is_hidden()
 search.fill('a');search.fill('');assert pg.locator('#recent-search-panel').is_visible()
 pg.locator('#recent-search-clear').click();assert pg.locator('#recent-search-panel').is_hidden() and pg.locator('#recent-search-list button').count()==0
 # Adjacent-chat controls follow the actual visible list order without wrapping.
 pg.locator('[data-peer="2"]').click();pg.wait_for_function('()=>peer==="2"')
 pg.locator('#write').fill('Beta draft');pg.locator('#room-name').focus()
 pg.keyboard.press('Alt+Shift+ArrowDown');pg.wait_for_function('()=>peer==="3"')
 pg.locator('#room-name').click();assert pg.locator('#chat-info-unread-next').is_disabled() and pg.locator('#chat-info-unread-prev').is_enabled()
 pg.locator('#chat-info-unread-prev').click();pg.wait_for_function('()=>peer==="1"')
 pg.locator('#room-name').click();assert pg.locator('#chat-info-unread-prev').is_disabled()
 pg.keyboard.press('Escape');pg.keyboard.press('Alt+Shift+ArrowDown');pg.wait_for_function('()=>peer==="3"')
 pg.keyboard.press('Alt+Shift+ArrowUp');pg.wait_for_function('()=>peer==="1"')
 assert pg.evaluate('()=>dialogs.find(d=>d.id==="1").unread===2')
 pg.evaluate('()=>select("2",true)');pg.wait_for_function('()=>peer==="2"')
 assert pg.locator('#write').input_value()=='Beta draft'
 pg.locator('#room-name').click();assert not pg.locator('#chat-info-unread-next').is_disabled()
 pg.locator('#chat-info-unread-next').click();pg.wait_for_function('()=>peer==="3"')
 assert pg.evaluate('()=>dialogs.find(d=>d.id==="3").unread===2')
 pg.evaluate('()=>select("2",true)');pg.wait_for_function('()=>peer==="2"')
 pg.locator('#write').focus();pg.keyboard.press('Alt+Shift+ArrowDown');pg.keyboard.press('Alt+Shift+ArrowUp');assert pg.evaluate('()=>peer==="2"')
 pg.locator('#room-name').focus()

 pg.keyboard.press('Alt+ArrowDown');pg.wait_for_function('()=>peer==="3"')
 pg.keyboard.press('Alt+ArrowUp');pg.wait_for_function('()=>peer==="2"')
 assert pg.locator('#write').input_value()=='Beta draft'
 pg.locator('#write').focus();pg.keyboard.press('Alt+ArrowDown');assert pg.evaluate('()=>peer==="2"')
 pg.locator('#room-name').dispatch_event('keydown',{'key':'ArrowDown','altKey':True,'isComposing':True});assert pg.evaluate('()=>peer==="2"')
 pg.locator('#room-name').click();assert pg.locator('#chat-info').is_visible()
 pg.keyboard.press('Alt+ArrowDown');assert pg.evaluate('()=>peer==="2"')
 pg.locator('#chat-info-prev').click();pg.wait_for_function('()=>peer==="1"')
 pg.locator('#room-name').click();assert pg.locator('#chat-info-prev').is_disabled()
 pg.locator('#chat-info-next').click();pg.wait_for_function('()=>peer==="2"')
 assert pg.locator('#write').input_value()=='Beta draft'
 pg.evaluate('()=>{document.querySelector("#search").value="Beta";renderDialogs()}')
 pg.locator('#room-name').focus();pg.keyboard.press('Alt+ArrowDown');assert pg.evaluate('()=>peer==="2"')
 pg.locator('#room-name').click();assert pg.locator('#chat-info-prev').is_disabled() and pg.locator('#chat-info-next').is_disabled() and pg.locator('#chat-info-unread-next').is_disabled()
 pg.keyboard.press('Escape');pg.evaluate('()=>{document.querySelector("#search").value="";renderDialogs()}')
 pg.evaluate('()=>select("4",true)');pg.wait_for_function('()=>peer==="4"')
 pg.keyboard.press('Alt+ArrowDown');assert pg.evaluate('()=>peer==="4"')
 pg.locator('#room-name').click();assert pg.locator('#chat-info-next').is_disabled()
 pg.keyboard.press('Escape')
 first=pg.locator('[data-message-menu="1"]');first.focus()
 pg.keyboard.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='3'
 pg.keyboard.press('End');assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='4'
 pg.keyboard.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='4'
 pg.keyboard.press('Home');assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='1'
 first.dispatch_event('keydown',{'key':'ArrowDown','isComposing':True});assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='1'
 pg.keyboard.press('ArrowDown');pg.evaluate('()=>renderMessages({anchor:true})')
 assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='3'
 pg.keyboard.press('Shift+F10');assert pg.locator('#message-actions').is_visible()
 pg.keyboard.press('Escape');assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='3'
 pg.keyboard.press('Escape');assert pg.evaluate('()=>document.activeElement.id')=='timeline'
 pg.locator('[data-message-menu="3"]').focus();pg.evaluate('async()=>{await historyTail;rows=rows.filter(m=>m.id!==3);renderMessages({anchor:true})}')
 assert pg.evaluate('()=>document.activeElement.id')=='timeline'
 assert pg.locator('#write').input_value()=='private draft'
 assert not errors,errors
 print(w,'keyboard search, arrow navigation, IME safety and focus restoration passed');b.close()
