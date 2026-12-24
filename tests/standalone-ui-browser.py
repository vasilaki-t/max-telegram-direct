"""The current frontend can be staged for the same-origin gateway, no MAX launch."""
import json,sys,tempfile,subprocess
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
with tempfile.TemporaryDirectory() as tmp:
 stage=Path(tmp)/'bundle'
 subprocess.run([sys.executable,str(root/'scripts/build-server-ui.py'),str(stage)],check=True)
 assert 'api-origin-config' not in (stage/'index.html').read_text()
 calls=[];state={'auth':False,'linked':False,'qr':False}
 def mock(route):
  req=route.request;u=urlparse(req.url);path=u.path
  if u.hostname!='browser-test.local':return route.abort()
  if not path.startswith('/api/'):
   f=stage/('index.html' if path=='/' else path.split('/')[-1])
   return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
  calls.append(path);status=200;data={}
  if path=='/api/mode':data={'demo':False,'browser_login':True}
  elif path=='/api/browser/auth':
   assert req.post_data_json=={'key':'synthetic-browser-access-key-testing-only'}
   state['auth']=True;data={'ok':True}
  elif not state['auth']:status=401;data={'detail':'not signed in'}
  elif path=='/api/web/session':data={'ok':True,'browser':True}
  elif path=='/api/telegram/status':data={'phase':'linked' if state['linked'] else 'other' if state['qr'] else 'idle'}
  elif path=='/api/telegram/qr':state['qr']=True;data={'phase':'other'}
  elif path=='/api/dialogs':data={'dialogs':[{'id':'1','title':'Synthetic direct chat','preview':'Test','unread':1}]}
  elif path=='/api/dialogs/1/history':data={'messages':[{'id':1,'text':'Synthetic direct hello','out':False}],'older':False}
  elif path=='/api/telegram/notifications':data={'available':False,'enabled':False}
  elif path=='/api/telegram/logout':state.update(auth=False,linked=False);data={'phase':'idle'}
  return route.fulfill(status=status,body=json.dumps(data),content_type='application/json')
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
  pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.route('**/*',mock)
  pg.goto('https://browser-test.local/')
  pg.locator('#browser-auth-panel').wait_for(state='visible')
  assert pg.locator('#open-in-max').is_hidden() and pg.locator('#open-web-max').is_hidden()
  assert pg.locator('#workspace').is_hidden() and '/api/dialogs' not in calls
  assert pg.locator('#brand-title').inner_text()=='Telegram' and 'browser-test.local' in pg.locator('#browser-host').inner_text()
  pg.locator('#browser-key').fill('synthetic-browser-access-key-testing-only');pg.locator('#browser-auth-panel button').click()
  pg.locator('#link').wait_for(state='visible');pg.locator('#link').click()
  pg.locator('#check-connection').wait_for(state='visible')
  assert pg.locator('#link').is_disabled()
  state['linked']=True;before=calls.count('/api/telegram/status')
  pg.locator('#check-connection').click()
  pg.locator('#workspace').wait_for(state='visible')
  assert calls.count('/api/telegram/status')>before and pg.locator('#check-connection').is_hidden()
  assert calls.count('/api/browser/auth')==1
  pg.locator('[data-peer="1"]').click();pg.get_by_text('Synthetic direct hello').wait_for()
  assert pg.locator('[data-filter="unread"]').count()==1
  assert pg.evaluate('()=>JSON.stringify(globalThis.history.state)')=='{"telegramChatView":true}'
  assert pg.url=='https://browser-test.local/'
  pg.evaluate('()=>globalThis.history.back()');pg.wait_for_function('()=>peer===""')
  assert pg.locator('#workspace').is_visible() and pg.locator('[data-peer="1"]').is_visible()
  pg.locator('[data-peer="1"]').click();pg.get_by_text('Synthetic direct hello').wait_for()
  if w<500:
   pg.locator('#back').click();pg.wait_for_function('()=>peer===""')
   pg.locator('[data-peer="1"]').click();pg.get_by_text('Synthetic direct hello').wait_for()
  pg.locator('#write').fill('draft');assert pg.locator('#composer-count').inner_text()=='5 / 4096'
  pg.on('dialog',lambda d:d.accept());pg.locator('#chat-tools').click();pg.locator('#unlink').click()
  pg.locator('#browser-auth-panel').wait_for(state='visible')
  assert pg.locator('#workspace').is_hidden() and pg.locator('#write').input_value()=='' and pg.evaluate('()=>globalThis.history.state===null')
  assert '/api/auth' not in calls and '/api/telegram/notifications' not in calls and not errors,errors
  print(w,'same-origin standalone entry, latest chat features and logout passed');b.close()
