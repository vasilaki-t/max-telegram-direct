"""Static install metadata is self-contained and never caches private data."""
import json,re
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1]
html=(root/'index.html').read_text()
manifest=json.loads((root/'manifest.webmanifest').read_text())
assert 'manifest-src \'self\'' in html
assert 'href="./manifest.webmanifest"' in html
assert 'href="./assets/client-180.png"' in html
assert manifest['start_url']==manifest['scope']==manifest['id']=='./'
assert manifest['display']=='standalone'
for icon in manifest['icons']:
    assert icon['src'].startswith('./assets/')
    with Image.open(root/icon['src']) as im:
        assert im.size==tuple(map(int,icon['sizes'].split('x')))
        assert im.format=='PNG'
with Image.open(root/'assets/client-180.png') as im:assert im.size==(180,180)
assert 'serviceWorker.register' not in (root/'src/app.js').read_text()
print('Scoped manifest, 180/192/512 icons, and no private offline cache verified.')
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
def mock(route):
    u=urlparse(route.request.url);prefix='/max-telegram-direct/'
    if u.netloc!='localhost' or not u.path.startswith(prefix):return route.abort()
    path=u.path[len(prefix):]
    if path=='api-origin.json':return route.abort()
    f=root/(path or 'index.html')
    if not f.is_file():return route.fulfill(status=404)
    ctype={'html':'text/html','js':'application/javascript','css':'text/css','png':'image/png','webmanifest':'application/manifest+json'}[f.suffix[1:]]
    route.fulfill(status=200,body=f.read_bytes(),content_type=ctype)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
    ctx=b.new_context();pg=ctx.new_page()
    pg.route('**/*',mock)
    pg.goto('http://localhost/max-telegram-direct/')
    cdp=ctx.new_cdp_session(pg)
    result=cdp.send('Page.getAppManifest')
    assert result['url']=='http://localhost/max-telegram-direct/manifest.webmanifest',result
    assert not result['errors'],result
    assert json.loads(result['data'])['display']=='standalone'
    b.close()
print('Chromium accepted manifest at the actual deployment subpath.')
