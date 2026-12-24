"""Chat opens with compact top controls; settings remain reachable."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Long chat name for mobile viewport without overflow','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':'message '+str(i)+' text '*8,'out':False} for i in range(1,50)], 'older':False},'/api/telegram/notifications':{'available':True,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="49"]').wait_for()
 assert pg.locator('#app-toolbar').is_hidden() and pg.locator('#sync-bar').is_hidden()
 before=pg.locator('#timeline').bounding_box()['height']
 assert before>=h*.60,(w,h,before)
 pg.locator('#chat-tools').click()
 assert pg.locator('#app-toolbar').is_visible() and pg.locator('#sync-bar').is_visible()
 assert pg.locator('#unlink').is_visible() and pg.locator('#refresh-chats').is_visible()
 assert pg.locator('#chat-tools').get_attribute('aria-expanded')=='true'
 pg.locator('#notify').wait_for(state='visible')
 assert pg.evaluate("""()=>[...document.querySelectorAll('.top-actions button:not([hidden])')].every(b=>b.getBoundingClientRect().left>=0&&b.getBoundingClientRect().right<=document.documentElement.clientWidth+1)"""),pg.evaluate("""()=>[...document.querySelectorAll('.top-actions button:not([hidden])')].map(b=>[b.id,b.getBoundingClientRect().left,b.getBoundingClientRect().right,document.documentElement.clientWidth])""")
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1')
 pg.locator('#chat-tools').click()
 assert pg.locator('#app-toolbar').is_hidden() and pg.locator('#timeline').bounding_box()['height']>=before-1
 pg.locator('#chat-tools').click();pg.locator('#select-messages').click()
 pg.locator('#selection-all').click();collapsed=pg.locator('#timeline').bounding_box()['height']
 more=pg.locator('#selection-more')
 if w<=400:
  assert more.is_visible() and pg.locator('#selection-export').is_hidden()
  more.click();assert more.get_attribute('aria-expanded')=='true' and pg.locator('#selection-export').is_visible()
  expanded=pg.locator('#timeline').bounding_box()['height'];assert collapsed>expanded+20,(collapsed,expanded)
  assert pg.locator('#selection-count').inner_text()=='Выбрано: 49'
  more.click();assert pg.locator('#timeline').bounding_box()['height']>=collapsed-1
 else:assert more.is_hidden() and pg.locator('#selection-export').is_visible()
 pg.locator('#selection-close').click();assert pg.locator('#selection-bar').is_hidden() and more.get_attribute('aria-expanded')=='false'
 pg.locator('#find-message').click();toggle=pg.locator('#message-filter-toggle');before_filter=pg.locator('#timeline').bounding_box()['height']
 if w<=400 or 400<w<=1000 and h<=500:
  if w>400:
   if w>=600:assert before_filter>=h*.50,(w,h,before_filter)
   else:assert before_filter>=h*.40,(w,h,before_filter)
   pg.evaluate('()=>{older=true;paintHistoryState()}');pg.locator('#message-query').fill('message');assert pg.locator('#message-results-open').is_enabled() and pg.locator('#search-older').is_visible()
   assert pg.evaluate('()=>el("message-search").scrollWidth<=el("message-search").clientWidth+1')
   pg.locator('#message-query').fill('');pg.evaluate('()=>{older=false;paintHistoryState()}')
  assert toggle.is_visible() and pg.locator('#message-kind').is_hidden()
  toggle.click();assert pg.locator('#message-kind').is_visible() and pg.locator('#timeline').bounding_box()['height']<before_filter-20
  pg.locator('#message-kind').select_option('photo');assert toggle.inner_text()=='Фильтры (1)'
  toggle.click();assert pg.locator('#message-kind').is_hidden() and pg.locator('#message-kind').input_value()=='photo' and toggle.inner_text()=='Фильтры (1)'
  toggle.click();assert pg.locator('#message-kind').is_visible()
 else:assert toggle.is_hidden() and pg.locator('#message-kind').is_visible()
 pg.locator('#message-close').click();assert toggle.get_attribute('aria-expanded')=='false'
 pg.evaluate('()=>notice("Long error ".repeat(120))')
 assert pg.locator('#banner').bounding_box()['height']<=60
 pg.locator('#banner-close').click();assert pg.locator('#banner').is_hidden()
 pg.evaluate('()=>{Object.defineProperty(navigator,"onLine",{configurable:true,value:false});paintSync();}')
 assert pg.locator('#sync-bar').is_visible() and 'Нет сети' in pg.locator('#sync-label').inner_text()
 if w<640:pg.locator('#back').click();assert pg.locator('#app-toolbar').is_visible()
 assert not errors,errors
 print(w,h,'timeline',round(before),'px; toolbar collapses, settings and warning accessible');b.close()
