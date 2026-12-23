"""Public browser entry never requests an unauthenticated live Telegram account."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
calls=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 calls.append((route.request.method,path,route.request.headers.get('authorization')))
 return route.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},content_type='application/json',body='{"demo":false}')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.route('**/*',mock)
 pg.goto('http://max-test.local/index.html')
 pg.locator('#open-web-max').wait_for(state='visible')
 assert pg.locator('#open-web-max').get_attribute('href')=='https://web.max.ru/'
 assert pg.locator('#open-in-max').is_visible() and pg.locator('#browser-entry-help').is_visible()
 assert pg.locator('#workspace').is_hidden() and pg.locator('#qr-panel').is_hidden()
 assert calls==[('GET','/api/mode',None)],calls
 assert not errors,errors
 print(w,'Browser entry offers official web MAX route; protected data never requested without authorization');b.close()
