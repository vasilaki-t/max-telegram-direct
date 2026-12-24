"""Local attachment/link directory only uses the loaded history."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
calls=[]
import io,wave
f=io.BytesIO()
with wave.open(f,'wb') as a:a.setnchannels(1);a.setsampwidth(2);a.setframerate(8000);a.writeframes(bytes(16000))
wav=f.getvalue()
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 calls.append(path)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Attachments','preview':'Old','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Photo caption','media':{'image_id':'p1','label':'Photo A'}},{'id':2,'text':'File caption','media':{'label':'demo.pdf','download':True}},{'id':3,'text':'Link https://safe.example/path'},{'id':4,'text':'Plain text'},{'id':5,'text':'Voice note','media':{'label':'report.ogg','download':True}},{'id':6,'text':'Video sample','media':{'label':'clip.webm','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path.endswith('/file/2'):return route.fulfill(status=200,body=b'%PDF-synthetic',headers={**headers,'Content-Type':'application/octet-stream'})
 if path.endswith('/file/5'):return route.fulfill(status=200,body=wav,headers={**headers,'Content-Type':'application/octet-stream','Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':'attachment; filename=sample.wav'})
 if path.endswith('/photo/1'):return route.fulfill(status=404,headers=headers)
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="4"]').wait_for()
 pg.locator('#write').fill('draft private')
 pg.evaluate("""()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));}""")
 assert pg.locator('#privacy-cover').is_hidden()
 pg.evaluate("""()=>{Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'));}""")
 # A browser-native range is distinct from app multi-select; its text
 # must not remain selected when masking the chat.
 pg.evaluate("""()=>{const r=document.createRange();r.selectNodeContents(document.querySelector('[data-message-id="4"] .message-text'));getSelection().removeAllRanges();getSelection().addRange(r)}""")
 assert pg.evaluate('()=>getSelection().toString()')=='Plain text'
 pg.evaluate('()=>hideScreen()')
 assert pg.evaluate('()=>getSelection().rangeCount===0')
 assert pg.evaluate('()=>["copy","cut"].every(type=>!document.dispatchEvent(new Event(type,{cancelable:true,bubbles:true})))')
 pg.locator('#show-screen').click()
 assert pg.evaluate('()=>getSelection().toString()===""&&["copy","cut"].every(type=>document.dispatchEvent(new Event(type,{cancelable:true,bubbles:true})))')
 assert pg.locator('#write').input_value()=='draft private'
 pg.locator('#chat-tools').click();pg.locator('#hide-screen').click()
 assert pg.locator('#privacy-cover').is_visible() and not pg.locator('#app').is_visible()
 assert pg.evaluate('()=>document.activeElement.id')=='show-screen'
 assert pg.locator('#privacy-cover').bounding_box()['width']>=w-1
 pg.keyboard.press('Escape');assert pg.locator('#privacy-cover').is_visible()
 pg.locator('#privacy-auto').check();assert pg.evaluate('()=>localStorage.getItem("max-ui-privacy-auto")')=='1'
 pg.locator('#show-screen').click();assert pg.locator('#privacy-cover').is_hidden() and pg.locator('#app').is_visible()
 pg.evaluate("""()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));}""")
 assert pg.locator('#privacy-cover').is_visible() and not pg.locator('#app').is_visible()
 pg.evaluate("""()=>{Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'));}""")
 assert pg.locator('#privacy-cover').is_visible()
 pg.locator('#privacy-auto').uncheck();assert pg.evaluate('()=>localStorage.getItem("max-ui-privacy-auto")') is None
 pg.locator('#show-screen').click()
 assert pg.locator('#write').input_value()=='draft private'
 assert pg.locator('[data-message-id="4"]').is_visible()
 # Late clipboard failure must never trigger fallback after hiding/reopening.
 pg.evaluate('''()=>{window.fallbackCalls=0;Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:()=>new Promise((_,reject)=>window.rejectClipboard=reject)}});document.execCommand=()=>{fallbackCalls++;return true;};}''')
 if not pg.locator('#select-messages').is_visible():pg.locator('#chat-tools').click()
 pg.locator('#select-messages').click()
 pg.locator('[data-select-message="4"]').click();pg.locator('#selection-copy').click()
 pg.wait_for_function('()=>selectionBusy&&typeof rejectClipboard==="function"')
 pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click()
 assert pg.locator('#selection-bar').is_visible() and pg.locator('#selection-count').inner_text()=='Выбрано: 1' and not pg.locator('#selection-copy').is_disabled()
 pg.evaluate('()=>rejectClipboard(Error("old denied"))');pg.wait_for_timeout(50)
 assert pg.evaluate('()=>fallbackCalls===0&&!selectionBusy') and pg.locator('#selection-bar').is_visible()
 pg.locator('#selection-close').click()
 pg.locator('[data-message-menu="4"]').click();pg.locator('[data-message-action="copy"]').click()
 pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click();pg.evaluate('()=>rejectClipboard(Error("old single denied"))')
 pg.wait_for_timeout(50);assert pg.evaluate('()=>fallbackCalls===0') and pg.locator('.clipboard-helper').count()==0
 # New explicit copy after reopening still works normally.
 pg.evaluate('()=>Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async()=>{throw Error("deny")}}})')
 pg.locator('[data-message-menu="4"]').click();pg.locator('[data-message-action="copy"]').click()
 pg.wait_for_function('()=>fallbackCalls===1')
 assert pg.locator('#write').input_value()=='draft private'
 if not pg.locator('#hide-screen').is_visible():pg.locator('#chat-tools').click()
 pg.locator('#hide-screen').click();pg.evaluate('()=>clearLinkedData()')
 assert pg.locator('#privacy-cover').is_visible() and not pg.locator('#app').is_visible()
 pg.locator('#show-screen').click();assert pg.locator('#privacy-cover').is_hidden() and pg.locator('#messages li').count()==0
 assert not any('/send' in path for path in calls)
 assert not errors,errors;print(w,'manual privacy cover, restore draft, account reset and no outgoing messages pass');b.close()
