"""Synthetic chat-list filters, draft restoration, and logout privacy."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'unread':2,'betaUnread':0,'group':False}
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Alpha','preview':'One','unread':state['unread']},{'id':'2','title':'Beta','preview':'Two','unread':state['betaUnread']}]},'/api/telegram/notifications':{'available':False,'enabled':False},'/api/telegram/logout':{}}
 if path=='/api/dialogs' and state['group']:values[path]['dialogs'] += [{'id':'-100456','title':'Alpha channel','preview':'Channel','unread':5},{'id':'-789','title':'Beta group','preview':'Group','unread':0}]
 data=values.get(path,{'messages':[],'older':False})
 return route.fulfill(status=200,body=json.dumps(data),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch')
 pg.locator('[data-peer="1"]').wait_for(state='visible')
 pg.locator('[data-favorite="2"]').click();assert pg.locator('[data-favorite="2"]').get_attribute('aria-pressed')=='true'
 assert pg.evaluate('()=>peer===""&&localStorage.length===0')
 assert pg.locator('#list-option-panel').is_hidden();pg.locator('#list-options').click();pg.locator('#favorite-first').check();assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='2'
 pg.evaluate('()=>listDialogs()');assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='2'
 pg.locator('#favorite-first').uncheck();assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='1'
 pg.locator('#favorite-first').check();assert pg.locator('#list-options').inner_text()=='Настройки (1)'
 # Sort unread chats from the real API counts; favorites have explicit priority.
 pg.locator('#unread-first').check();assert pg.locator('#list-options').inner_text()=='Настройки (2)'
 assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='2'
 pg.locator('#favorite-first').uncheck();assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='1'
 state.update(unread=0,betaUnread=3);pg.evaluate('()=>listDialogs()')
 assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='2'
 state.update(unread=2,betaUnread=2);pg.evaluate('()=>listDialogs()')
 assert pg.locator('[data-peer]').first.get_attribute('data-peer')=='1'
 state['betaUnread']=0;pg.evaluate('()=>listDialogs()')
 pg.locator('#unread-first').uncheck();pg.locator('#favorite-first').check()
 pg.locator('#favorite-first').press('Escape');assert pg.locator('#list-option-panel').is_hidden() and pg.locator('#list-options').get_attribute('aria-expanded')=='false'
 pg.locator('[data-filter="favorite"]').click();assert pg.locator('[data-peer="1"]').count()==0 and pg.locator('[data-peer="2"]').is_visible()
 pg.locator('#search').fill('Alpha');assert pg.get_by_text('Ничего не найдено').is_visible()
 pg.locator('#search').fill('');pg.locator('[data-favorite="2"]').click();assert pg.get_by_text('Нет избранных чатов.',exact=False).is_visible()
 assert pg.evaluate('()=>document.activeElement.dataset.filter')=='favorite'
 pg.locator('[data-filter="all"]').click();pg.locator('[data-favorite="1"]').click()
 pg.evaluate('()=>listDialogs()');assert pg.locator('[data-favorite="1"]').get_attribute('aria-pressed')=='true'
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 pg.locator('[data-filter="unread"]').click()
 assert pg.locator('[data-peer="1"]').is_visible() and pg.locator('[data-peer="2"]').count()==0
 pg.locator('#search').fill('Beta');assert pg.get_by_text('Ничего не найдено').is_visible()
 pg.locator('#search').fill('');pg.locator('[data-filter="all"]').click();pg.locator('[data-peer="2"]').click()
 pg.locator('#write').fill('synthetic unsent private draft')
 if w<500:pg.locator('#back').click()
 pg.locator('[data-filter="draft"]').click()
 assert pg.locator('[data-peer="1"]').count()==0;assert pg.locator('[data-peer="2"] .draft-indicator').inner_text()=='Черновик'
 # Explicit opt-in only; updated draft contents never enter persistent storage or search.
 pg.locator('#list-options').click();pg.locator('#draft-preview').check();pg.locator('#list-options').click()
 assert pg.locator('[data-peer="2"] .draft-indicator').inner_text()=='Черновик: synthetic unsent private draft'
 pg.locator('#search').fill('synthetic unsent private draft');assert pg.locator('[data-peer="2"]').count()==0
 pg.locator('#search').fill('')
 pg.locator('[data-peer="2"]').click()
 field=pg.locator('#write');field.fill('draft <script>\n'+('🙂'*80))
 assert pg.locator('[data-peer="2"] .draft-indicator').text_content().startswith('Черновик: draft <script> ')
 assert pg.locator('[data-peer="2"] .draft-indicator script').count()==0
 assert pg.evaluate('()=>Array.from(document.querySelector(".draft-indicator").textContent).length<=83')
 pg.evaluate('()=>window.draftRow=document.querySelector(".dialog-open")')
 field.fill('updated draft');assert pg.evaluate('()=>window.draftRow===document.querySelector(".dialog-open")&&document.activeElement.id==="write"')
 assert pg.locator('[data-peer="2"] .draft-indicator').text_content()=='Черновик: updated draft'
 assert pg.evaluate('()=>!Object.keys(localStorage).some(k=>String(localStorage[k]).includes("updated draft"))')
 field.fill('synthetic unsent private draft')
 if w<500:pg.locator('#back').click()

 pg.locator('[data-peer="2"]').click();assert pg.locator('#write').input_value()=='synthetic unsent private draft'
 pg.locator('#write').fill('')
 if w<500:pg.locator('#back').click()
 assert pg.get_by_text('Нет черновиков').is_visible()
 pg.locator('[data-filter="unread"]').click();state['unread']=0
 pg.evaluate('()=>listDialogs()')
 assert pg.get_by_text('Нет непрочитанных чатов').is_visible()
 pg.locator('[data-filter="all"]').click();state['group']=True;pg.evaluate('()=>listDialogs()')
 kind=pg.locator('#dialog-kind');pg.locator('#list-options').click();kind.select_option('group')
 assert pg.locator('[data-peer]').evaluate_all('(xs)=>xs.map(x=>x.dataset.peer)')==['-100456','-789']
 pg.locator('#list-options').click();pg.locator('[data-filter="unread"]').click()
 assert pg.locator('[data-peer]').evaluate_all('(xs)=>xs.map(x=>x.dataset.peer)')==['-100456']
 pg.locator('#search').fill('Beta');assert pg.get_by_text('Ничего не найдено').is_visible()
 pg.locator('#search').fill('');pg.locator('[data-filter="all"]').click();pg.locator('#list-options').click();kind.select_option('direct')
 assert pg.locator('[data-peer]').evaluate_all('(xs)=>xs.map(x=>x.dataset.peer)')==['1','2']
 pg.locator('#list-options').click()
 pg.locator('[data-filter="all"]').click();pg.locator('[data-peer="2"]').click();pg.locator('#write').fill('reveal draft')
 pg.locator('#room-name').click();fav=pg.locator('#chat-info-favorite');assert fav.get_attribute('aria-pressed')=='false'
 fav.click();assert fav.get_attribute('aria-pressed')=='true' and pg.evaluate('()=>favorites.has("2")')
 fav.click();assert fav.get_attribute('aria-pressed')=='false'
 pg.evaluate('()=>{dialogFilter="unread";el("search").value="absent";el("dialog-kind").value="group";renderDialogs()}')
 assert pg.locator('[data-peer="2"]').count()==0
 pg.locator('#chat-info-reveal').click();pg.wait_for_function('()=>!peer')
 assert pg.locator('[data-peer="2"]').is_visible() and pg.locator('#search').input_value()=='' and kind.input_value()=='all'
 assert pg.evaluate('()=>dialogFilter==="all"&&document.activeElement.dataset.peer==="2"')
 pg.locator('[data-peer="2"]').click();assert pg.locator('#write').input_value()=='reveal draft'
 pg.locator('#write').fill('discard on logout')
 pg.on('dialog',lambda d:d.accept());pg.locator('#chat-tools').click();pg.locator('#unlink').click();pg.locator('#gate').wait_for(state='visible')
 assert pg.evaluate('()=>drafts.size===0&&favorites.size===0&&dialogFilter==="all"');assert pg.locator('#write').input_value()=='' and not pg.locator('#favorite-first').is_checked() and not pg.locator('#draft-preview').is_checked() and not pg.locator('#unread-first').is_checked() and kind.input_value()=='all'
 assert not errors,errors
 print(w,'unread/draft/favorite filters, search intersection, draft restore and logout cleanup pass');b.close()
