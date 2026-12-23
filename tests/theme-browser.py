"""Local appearance only: auto/light/dark, persistent preference, denied storage."""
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
 calls.append(path)
 return route.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},body='{"demo":false}',content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,color_scheme='dark');pg=ctx.new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html');pg.locator('#open-web-max').wait_for()
 paper=lambda:pg.evaluate('()=>getComputedStyle(document.documentElement).getPropertyValue("--paper").trim()')
 assert paper()=='#182832' and pg.locator('#theme-toggle').inner_text()=='◐'
 pg.locator('#theme-toggle').click();assert paper()=='#fff' and pg.locator('#theme-toggle').inner_text()=='☀'
 pg.reload();pg.locator('#open-web-max').wait_for();assert paper()=='#fff'
 assert pg.evaluate('()=>Object.keys(localStorage)')==['max-ui-theme']
 pg.locator('#theme-toggle').click();assert paper()=='#182832' and pg.locator('#theme-toggle').inner_text()=='☾'
 pg.emulate_media(color_scheme='light');assert paper()=='#182832'
 pg.locator('#theme-toggle').click();assert paper()=='#fff' and pg.locator('#theme-toggle').inner_text()=='◐'
 pg.emulate_media(color_scheme='dark');pg.wait_for_function('()=>getComputedStyle(document.documentElement).getPropertyValue("--paper").trim()==="#182832"')
 pg.evaluate('()=>{Object.defineProperty(window,"localStorage",{configurable:true,get(){throw Error("denied")}})}')
 pg.locator('#theme-toggle').click();assert paper()=='#fff'
 assert set(calls)=={'/api/mode'} and not errors,errors
 print(w,'system, manual light/dark, preference-only storage and denied storage pass');b.close()
