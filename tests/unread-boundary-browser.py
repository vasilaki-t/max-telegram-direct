"""Use server unread count to guide navigation without marking messages read."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'unread':2,'all_out':False};calls=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 calls.append((route.request.method,path))
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Unread','preview':'Old','unread':state['unread']},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':'message '+str(i)+' long text '*20,'out':state['all_out'] or i%2==0} for i in range(41,70)], 'older':True},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path=='/api/dialogs/1/history' and u.query=='before=41':
  calls.append(('GET','before=41'));return route.fulfill(status=200,body=json.dumps({'messages':[{'id':i,'text':'older '+str(i),'out':i%2==0} for i in range(1,41)],'older':False}),headers=headers,content_type='application/json')
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="69"]').wait_for()
 assert pg.locator('.unread-divider').evaluate('(n)=>n.nextElementSibling.dataset.messageId')=='67'
 assert pg.locator('#jump-unread').inner_text()=='К непрочитанным (2)'
 pg.locator('#jump-unread').click()
 assert pg.locator('.unread-divider').is_in_viewport() if hasattr(pg.locator('.unread-divider'),'is_in_viewport') else pg.evaluate('()=>{const t=document.querySelector(".unread-divider").getBoundingClientRect(),r=document.querySelector("#timeline").getBoundingClientRect();return t.top>=r.top&&t.top<r.bottom;}')
 state['unread']=100;pg.evaluate('()=>refreshLinked(true)')
 assert pg.locator('.unread-divider').inner_text()=='Непрочитанных больше, чем загружено'
 assert pg.locator('.unread-divider').evaluate('(n)=>n.nextElementSibling.dataset.messageId')=='41'
 assert pg.locator('#unread-more').is_visible() and not pg.locator('#unread-more').is_disabled()
 pg.locator('#unread-more').click();pg.locator('[data-message-id="1"]').wait_for()
 assert pg.locator('.unread-divider').evaluate('(n)=>n.nextElementSibling.dataset.messageId')=='1'
 assert pg.locator('#unread-more').is_hidden() and calls.count(('GET','before=41'))==1
 assert pg.evaluate('()=>!historyWindow&&rows.length===69')
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 state['unread']=0;pg.evaluate('()=>refreshLinked(true)')
 assert pg.locator('.unread-divider').count()==0 and pg.locator('#jump-unread').is_hidden()
 # A latest page containing only outgoing messages still offers an
 # explicit earlier-page load without inventing an unread marker.
 state['all_out']=True;state['unread']=2;pg.evaluate('async()=>{await refreshLinked(true);await fetchHistory("return")}')
 assert pg.locator('.unread-divider').count()==0 and pg.locator('#jump-unread').is_hidden()
 assert pg.locator('#unread-more').is_visible() and pg.locator('#unread-more').inner_text()=='К непрочитанным: загрузить раньше'
 before=calls.count(('GET','before=41'));pg.locator('#unread-more').click()
 pg.wait_for_function('()=>el("messages").querySelector(".unread-divider")?.nextElementSibling.dataset.messageId==="37"')
 assert calls.count(('GET','before=41'))==before+1 and pg.locator('#unread-more').is_hidden()
 assert pg.evaluate('()=>document.activeElement.id')=='timeline'
 assert all(method=='GET'  or path=='/api/auth' for method,path in calls),calls
 assert not errors,errors
 print(w,'unread boundary handles outgoing messages, partial history, refresh without read mutation');b.close()
