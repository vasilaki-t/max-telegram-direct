"""Synthetic history updates: stable scroll position and new message count."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'count':50,'deleted':set(),'paged':False};older_calls=[]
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
 messages=[{'id':i,'text':f'Synthetic message {i} '+('long text '*12),'out':False,'at':'2026-12-23T10:00:00Z'} for i in range(1,state['count']+1) if i not in state['deleted']]
 if state['paged'] and path=='/api/dialogs/1/history':
  before=int(url.query.split('=',1)[1]) if url.query else state['count']+1
  start=max(1,before-40)
  if url.query:older_calls.append(url.query)
  return route.fulfill(status=200,headers=headers,body=json.dumps({'messages':[m for m in messages if start<=m['id']<before],'older':start>1}))
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Test','unread':0},{'id':'2','title':'Another chat','preview':'Two','unread':0}]},'/api/dialogs/1/history':{'messages':messages,'older':False},'/api/dialogs/2/history':{'messages':[{'id':101,'text':'Other','out':False}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="50"]').wait_for()
 pg.evaluate('()=>el("timeline").scrollTop=550');pg.locator('#jump-latest').wait_for()
 anchor=pg.evaluate('()=>{const r=el("timeline"),t=r.getBoundingClientRect().top,n=[...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.getBoundingClientRect().bottom>t);return [n.dataset.messageId,n.getBoundingClientRect().top-t]}')
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click();pg.locator('[data-message-id="101"]').wait_for()
 assert pg.evaluate('()=>readingPositions.size===1&&localStorage.length===0')
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="50"]').wait_for()
 offset=pg.evaluate('(id)=>[...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.dataset.messageId===id).getBoundingClientRect().top-el("timeline").getBoundingClientRect().top',anchor[0])
 assert abs(offset-anchor[1])<3,(offset,anchor)
 # Latest refresh can delete messages above the viewport. Keep the same
 # actual reading anchor even while later messages arrive.
 assert int(anchor[0])>2;state['deleted'].add(2);state['count']=51;pg.evaluate('()=>fetchHistory("latest")');assert pg.locator('[data-message-id="2"]').count()==0
 offset=pg.evaluate('(id)=>messageEntry(id).getBoundingClientRect().top-el("timeline").getBoundingClientRect().top',anchor[0])
 assert abs(offset-anchor[1])<3,(offset,anchor)
 # A deleted anchor inside the returned page resumes at the next real
 # message, not an unrelated bottom position or a fabricated row.
 state['deleted'].add(int(anchor[0]));pg.evaluate('()=>fetchHistory("latest")')
 next_id=str(int(anchor[0])+1)
 offset=pg.evaluate('(id)=>messageEntry(id).getBoundingClientRect().top-el("timeline").getBoundingClientRect().top',next_id)
 assert abs(offset-anchor[1])<3,(offset,anchor)
 assert pg.locator('[data-message-id="'+anchor[0]+'"]').count()==0
 # Reopen once the old reading point has fallen outside newest page.
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click();pg.locator('[data-message-id="101"]').wait_for()
 state['paged']=True;state['count']=100
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="100"]').wait_for()
 resume=pg.locator('#resume-reading');assert resume.is_visible() and pg.locator('#resume-reading-dismiss').is_visible() and older_calls==[]
 resume.click();pg.wait_for_function('()=>el("resume-reading").getAttribute("aria-busy")==="false"')
 assert older_calls==['before=61'] and resume.is_visible()
 resume.click();pg.wait_for_function('()=>el("resume-reading").hidden')
 assert older_calls==['before=61','before=21'] and pg.locator('#resume-reading-dismiss').is_hidden()
 saved=pg.evaluate('()=>readingPositions.get("1")')
 offset=pg.evaluate('(id)=>messageEntry(id).getBoundingClientRect().top-el("timeline").getBoundingClientRect().top',saved['mid'])
 assert abs(offset-saved['offset'])<4,(offset,saved)
 pg.locator('#jump-latest').click()
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click();pg.locator('[data-message-id="101"]').wait_for()
 assert pg.evaluate('()=>readingPositions.size===0')
 pg.evaluate('()=>{readingPositions.set("1",{mid:"1",offset:0});reset()}')
 assert pg.evaluate('()=>readingPositions.size===0&&localStorage.length===0')
 assert not errs,errs;print(w,'return to previously read message, latest resets anchor, account reset clears memory');b.close()
