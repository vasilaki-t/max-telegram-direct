"""Synthetic JPEG preview and viewer lifecycle. No real Telegram media requests."""
import json,sys,io
from PIL import Image
image=io.BytesIO();Image.new("RGB",(40,24),"#2080ac").save(image,format="JPEG");jpeg=image.getvalue()
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
state={'origin':'first','unauthorized':False,'dialogs':True,'delete':False}; requests=[]
def mock(route):
 url=urlparse(route.request.url);path=url.path
 if url.netloc=='max-test.local':
  if path=='/api-origin.json':body=json.dumps({'apiOrigin':f"https://{state['origin']}.trycloudflare.com"});ctype='application/json'
  else:
   f=root/path.lstrip('/');body=f.read_bytes();ctype={'html':'text/html','js':'application/javascript','css':'text/css'}.get(f.suffix[1:],'text/plain')
  return route.fulfill(status=200,body=body,content_type=ctype)
 if url.hostname not in ['first.trycloudflare.com','second.trycloudflare.com']:return route.abort()
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, POST, OPTIONS','Access-Control-Allow-Headers':'authorization,content-type'})
 headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'}; auth=route.request.headers.get('authorization');requests.append((url.hostname,path,auth))
 if '/photo/' in path:return route.fulfill(status=200,headers={**headers,'Content-Type':'image/jpeg'},body=b'\xff\xd8\xff'+b'x'*(2*1024*1024) if path.endswith('/1') else jpeg)
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'test-'+url.hostname},'/api/web/session':{},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Synthetic preview','unread':1},{'id':'2','title':'Second chat','preview':'Second','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':f'Photo {i}','out':False,'at':'2026-12-23T10:00:00Z','media':{'image_id':f'a{i}','label':'Фото'}} for i in ([2] if state['delete'] else [1,2])],'older':False},'/api/dialogs/2/history':{'messages':[{'id':5,'text':'Another chat','out':False}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False},'/api/telegram/logout':{'phase':'idle'}}
 if state['unauthorized'] and path.endswith('/history'):return route.fulfill(status=401,headers=headers,body='{"detail":"expired"}')
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click()
 pg.wait_for_function('()=>pictureCache.has("photo:1:1:a1")')
 assert pg.evaluate('()=>pictureCache.get("photo:1:1:a1")===null')
 assert pg.locator('[data-message-id="1"] .photo-preview').is_disabled()
 pg.locator('[data-message-id="2"] .photo-preview').scroll_into_view_if_needed()
 pg.wait_for_function('()=>!!pictureCache.get("photo:1:2:a2")')
 assert pg.locator('[data-message-id="2"] .photo-preview').is_enabled()
 assert pg.evaluate("""async()=>{
  const tooBig=new Response(new ReadableStream({start(c){c.enqueue(new Uint8Array(previewLimit+1));c.close()}}));
  const wrong=new Response(new Uint8Array([1,2,3]));
  const valid=new Response(new Uint8Array([255,216,255,217]));
  return await boundedPreview(tooBig,pictureEpoch)===null&&await boundedPreview(wrong,pictureEpoch)===null&&(await boundedPreview(valid,pictureEpoch)).size===4;
 }""")
 pg.evaluate('()=>{for(let i=0;i<14;i++)savePicture("synthetic"+i,URL.createObjectURL(new Blob([new Uint8Array(previewLimit)]) ),previewLimit)}')
 assert pg.evaluate('()=>pictureBytes<=previewCacheLimit&&pictureCache.size<=240&&!pictureCache.has("synthetic0")')
 pg.evaluate('()=>clearPictures()');assert pg.evaluate('()=>pictureBytes===0&&pictureSizes.size===0&&pictureCache.size===0')
 assert not errs,errs;print(w,'oversize rejection, stream limit, JPEG signature, memory budget and logout cleanup pass');b.close()
