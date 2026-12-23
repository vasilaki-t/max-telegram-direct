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
 pg.locator('#hide-screen').click();pg.evaluate('()=>clearLinkedData()')
 assert pg.locator('#privacy-cover').is_visible() and not pg.locator('#app').is_visible()
 pg.locator('#show-screen').click();assert pg.locator('#privacy-cover').is_hidden() and pg.locator('#messages li').count()==0
 assert not any('/send' in path for path in calls)
 assert not errors,errors;print(w,'manual privacy cover, restore draft, account reset and no outgoing messages pass');b.close()
