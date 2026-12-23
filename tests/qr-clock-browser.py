"""QR countdown expires locally even when polling is stale; synthetic QR only."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
qr='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAACklEQVR4nGNgAAAAAgABSK+kcQAAAABJRU5ErkJggg=='
state={'phase':'idle','qr':qr,'seconds':2}
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 if path=='/api/telegram/qr':state['phase']='qr'
 if path=='/api/telegram/cancel':state['phase']='idle'
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':state,'/api/telegram/qr':state,'/api/telegram/cancel':state}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('#link').click()
 pg.locator('#qr').wait_for(state='visible');deadline=pg.evaluate('()=>qrExpires')
 assert '2 с' in pg.locator('#expiry').inner_text()
 pg.evaluate('()=>refreshState()');assert pg.evaluate('()=>qrExpires')==deadline
 pg.locator('#qr').wait_for(state='hidden',timeout=5000)
 assert pg.locator('#qr').get_attribute('src') is None and 'истёк' in pg.locator('#expiry').inner_text()
 pg.evaluate('()=>refreshState()');assert pg.locator('#qr').is_hidden()
 state['phase']='expired';pg.evaluate('()=>refreshState()');assert pg.locator('#link').is_visible()
 assert pg.evaluate('()=>!qrIdentity&&qrExpires===0')
 state['seconds']=0;pg.locator('#link').click();assert pg.locator('#qr').is_hidden()
 assert 'недоступен' in pg.locator('#expiry').inner_text()
 pg.locator('#cancel').click();pg.locator('#qr-panel').wait_for(state='hidden')
 assert pg.evaluate('()=>!qrIdentity&&qrExpires===0') and pg.locator('#qr').get_attribute('src') is None
 assert not errs,errs;print(w,'local QR countdown, stale reply never extends deadline, invalid/expired QR hidden, cancel clears');b.close()
