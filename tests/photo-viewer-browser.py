"""Synthetic JPEG preview and viewer lifecycle. No real Telegram media requests."""
import json,sys,io
from PIL import Image
image=io.BytesIO();Image.new("RGB",(40,24),"#2080ac").save(image,format="JPEG");jpeg=image.getvalue()
file_image=io.BytesIO();Image.new("RGB",(80,48),"#ac8020").save(file_image,format="JPEG");original_jpeg=file_image.getvalue()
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
 if path.endswith('/file/1'):return route.fulfill(status=200,headers={**headers,'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=telegram-photo.jpg','Access-Control-Expose-Headers':'Content-Disposition'},body=original_jpeg)
 if '/photo/' in path:return route.fulfill(status=200,headers={**headers,'Content-Type':'image/jpeg'},body=jpeg)
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'test-'+url.hostname},'/api/web/session':{},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Synthetic preview','unread':1},{'id':'2','title':'Second chat','preview':'Second','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':f'Photo {i}','out':False,'at':'2026-12-23T10:00:00Z','media':{'image_id':f'a{i}','label':'Фото','download':i==1}} for i in ([2] if state['delete'] else [1,2])],'older':False},'/api/dialogs/2/history':{'messages':[{'id':5,'text':'Another chat','out':False}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False},'/api/telegram/logout':{'phase':'idle'}}
 if state['unauthorized'] and path.endswith('/history'):return route.fulfill(status=401,headers=headers,body='{"detail":"expired"}')
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click()
 pg.locator('.photo-preview').last.wait_for()
 for i in range(2):
  pg.locator('.photo-preview').nth(i).scroll_into_view_if_needed();pg.wait_for_function('(i)=>!document.querySelectorAll(".photo-preview")[i].disabled',arg=i)
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="photo"]').click()
 assert pg.locator('[data-catalog-action="photo"]').count()==2
 assert pg.locator('#media-list.photo-grid .catalog-photo img').count()==2
 pg.wait_for_function('()=>[...document.querySelectorAll("#media-list .catalog-photo img")].every(n=>n.naturalWidth===40)')
 assert pg.locator('#media-list .catalog-photo img').first.get_attribute('src').startswith('blob:')
 assert len([r for r in requests if '/photo/' in r[1]])==2
 pg.locator('[data-catalog-action="photo"][data-catalog-id="1"]').click()
 assert pg.locator('#photo-viewer-count').inner_text()=='2 из 2 фото в подборке' and pg.locator('#photo-viewer-next').is_disabled()
 pg.locator('#photo-back-catalog').click();pg.locator('#media-order').select_option('oldest')
 pg.locator('[data-catalog-action="photo"][data-catalog-id="1"]').click()
 assert pg.locator('#media-browser').is_hidden()
 assert pg.locator('#photo-viewer').is_visible()
 pg.wait_for_function('()=>document.querySelector("#photo-viewer-image").naturalWidth===40')
 assert pg.locator('#photo-viewer-count').inner_text().startswith('1 из 2')
 assert pg.locator('#photo-viewer-prev').is_disabled() and pg.locator('#photo-viewer-file').is_visible()
 rotate=pg.locator('#photo-rotate')
 def rotation_is(deg):
  return pg.evaluate('(deg)=>photoRotation===deg&&el("photo-canvas").classList.contains("quarter-turn")===(deg%180!==0)',deg)
 rotate.click();assert rotation_is(90)
 assert pg.evaluate('()=>{const c=el("photo-canvas").getBoundingClientRect(),i=el("photo-viewer-image").getBoundingClientRect();return Math.abs(c.width-i.width)<2&&Math.abs(c.height-i.height)<2;}')
 pg.locator('#photo-zoom').click();assert rotation_is(90)
 assert pg.evaluate('()=>el("photo-stage").scrollWidth>el("photo-stage").clientWidth')
 pg.locator('#photo-zoom').click();assert rotation_is(90)
 rotate.click();assert rotation_is(180)
 rotate.click();assert rotation_is(270)
 rotate.click();assert rotation_is(0)
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')

 before=len([r for r in requests if '/photo/' in r[1] or '/file/' in r[1]])
 with pg.expect_download() as dl:pg.locator('#photo-save-preview').click()
 assert dl.value.suggested_filename=='telegram-preview.jpg' and dl.value.path().read_bytes()==jpeg
 assert len([r for r in requests if '/photo/' in r[1] or '/file/' in r[1]])==before
 assert pg.locator('#photo-viewer').is_visible()
 def swipe(dx,dy=0,secondary=False):
  pg.evaluate("""([dx,dy,secondary])=>{const e=el("photo-stage"),fire=(type,id,x,y,primary=true)=>e.dispatchEvent(new PointerEvent(type,{pointerId:id,pointerType:"touch",isPrimary:primary,clientX:x,clientY:y,bubbles:true}));fire("pointerdown",1,150,150);if(secondary)fire("pointerdown",2,155,155,false);fire("pointerup",1,150+dx,150+dy);}""",[dx,dy,secondary])
 swipe(-90,5);assert pg.locator('#photo-viewer-count').inner_text().startswith('2 из 2') and pg.locator('#photo-viewer-file').is_hidden()
 swipe(90,0,True);assert pg.locator('#photo-viewer-count').inner_text().startswith('2 из 2')
 swipe(70,80);assert pg.locator('#photo-viewer-count').inner_text().startswith('2 из 2')
 swipe(90);assert pg.locator('#photo-viewer-count').inner_text().startswith('1 из 2')
 if w<500:
  cdp=pg.context.new_cdp_session(pg);box=pg.locator('#photo-stage').bounding_box();y=box['y']+box['height']/2
  def touch_swipe(a,z):
   x=box['x']+box['width']*a;end=box['x']+box['width']*z
   cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':(x+end)/2,'y':y}]})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':end,'y':y}]})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  touch_swipe(.8,.2);pg.wait_for_function('()=>el("photo-viewer-count").textContent.startsWith("2 из 2")')
  touch_swipe(.2,.8);pg.wait_for_function('()=>el("photo-viewer-count").textContent.startsWith("1 из 2")')

 # Double tap/click toggles local zoom without replacing the current photo.
 stage=pg.locator('#photo-stage');box=stage.bounding_box()
 if w<500:
  def tap():
   x=box['x']+box['width']*.7;y=box['y']+box['height']*.45
   cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  tap();pg.wait_for_timeout(70);tap();pg.wait_for_function('()=>el("photo-zoom").getAttribute("aria-pressed")==="true"')
  pg.wait_for_timeout(550);tap();pg.wait_for_timeout(70);tap()
  pg.wait_for_function('()=>el("photo-zoom").getAttribute("aria-pressed")==="false"')
  # Native two-finger pinch only affects the preview and cannot swipe to
  # another photo or zoom the page.
  def pinch(start,end):
   cx=box['x']+box['width']/2;cy=box['y']+box['height']/2
   def points(gap):return [{'x':cx-gap/2,'y':cy,'id':1},{'x':cx+gap/2,'y':cy,'id':2}]
   cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':points(start)})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':points((start+end)/2)})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':points(end)})
   cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  page_scale=pg.evaluate('()=>visualViewport.scale')
  pinch(40,120);pg.wait_for_function('()=>el("photo-zoom").getAttribute("aria-pressed")==="true"')
  pinch(120,40);pg.wait_for_function('()=>el("photo-zoom").getAttribute("aria-pressed")==="false"')
  assert pg.evaluate('()=>visualViewport.scale')==page_scale and pg.evaluate('()=>photoPinch===null')
 else:
  stage.dblclick(position={'x':int(box['width']*.7),'y':int(box['height']*.45)})
  assert pg.locator('#photo-zoom').get_attribute('aria-pressed')=='true'
  assert stage.evaluate('(n)=>n.scrollLeft>n.clientWidth/2')
  stage.dblclick();assert pg.locator('#photo-zoom').get_attribute('aria-pressed')=='false'
 assert pg.locator('#photo-viewer-count').inner_text().startswith('1 из 2')
 assert len([r for r in requests if '/photo/' in r[1] or '/file/' in r[1]])==before
 pg.locator('#photo-zoom').click();assert pg.locator('#photo-zoom').get_attribute('aria-pressed')=='true'
 assert pg.evaluate('()=>el("photo-stage").scrollWidth>el("photo-stage").clientWidth&&el("photo-stage").scrollHeight>el("photo-stage").clientHeight')
 if w>=500:
  box=stage.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
  initial=stage.evaluate('(n)=>[n.scrollLeft,n.scrollTop]')
  pg.mouse.move(x,y);pg.mouse.down();pg.mouse.move(x+60,y+40,steps=5)
  assert stage.evaluate('(n)=>n.classList.contains("panning")')
  pg.mouse.up();assert stage.evaluate('(n)=>!n.classList.contains("panning")')
  moved=stage.evaluate('(n)=>[n.scrollLeft,n.scrollTop]')
  assert abs(moved[0]-initial[0]+60)<3 and abs(moved[1]-initial[1]+40)<3,(initial,moved)
 swipe(-90);assert pg.locator('#photo-viewer-count').inner_text().startswith('1 из 2')
 pg.locator('#photo-stage').focus();pg.keyboard.press('ArrowRight')
 assert pg.locator('#photo-viewer-count').inner_text().startswith('1 из 2')
 pg.locator('#photo-zoom').click();assert pg.locator('#photo-zoom').get_attribute('aria-pressed')=='false'
 pg.locator('#photo-zoom').click();rotate.click();assert rotation_is(90)
 pg.locator('#photo-viewer-next').click()
 assert pg.locator('#photo-viewer-count').inner_text().startswith('2 из 2')
 assert pg.locator('#photo-viewer-next').is_disabled() and pg.locator('#photo-zoom').get_attribute('aria-pressed')=='false' and rotation_is(0)
 pg.keyboard.press('ArrowLeft')
 assert pg.locator('#photo-viewer-count').inner_text().startswith('1 из 2')
 pg.locator('#photo-viewer-next').click();pg.locator('#photo-jump-message').click();assert pg.locator('#photo-viewer').is_hidden() and pg.locator('[data-message-id="2"]').evaluate('(n)=>n.classList.contains("media-jump")')
 assert pg.evaluate('()=>document.activeElement.closest("[data-message-id]").dataset.messageId')=='2'
 assert pg.locator('#photo-viewer-image').get_attribute('src') is None
 pg.locator('[data-message-id="1"] .photo-preview').click()
 assert pg.locator('#photo-viewer-file').is_visible()
 with pg.expect_download() as original_dl:pg.locator('#photo-viewer-file').click()
 assert original_dl.value.suggested_filename=='telegram-photo.jpg' and original_dl.value.path().read_bytes()==original_jpeg
 assert original_dl.value.path().read_bytes()!=jpeg and pg.locator('#photo-viewer').is_hidden()
 assert [r[1] for r in requests if '/file/' in r[1]]==['/api/dialogs/1/file/1']
 pg.locator('[data-message-menu="1"]').click()
 assert pg.locator('#message-actions').is_visible()
 pg.locator('[data-message-action=".photo-preview"]').click()
 assert pg.locator('#photo-viewer').is_visible() and pg.locator('#message-actions').is_hidden()
 state['delete']=True;pg.evaluate('()=>{rows=rows.filter(m=>m.id!==1);renderMessages()}')
 assert pg.locator('#photo-viewer').is_hidden()
 pg.locator('.photo-preview').first.click()
 # A chat transition must remove the private preview from the modal.
 pg.evaluate('()=>back()')
 assert pg.locator('#photo-viewer').is_hidden()
 assert pg.locator('#photo-viewer-image').get_attribute('src') is None
 assert len([r for r in requests if '/photo/' in r[1]])==2
 assert [r[1] for r in requests if '/file/' in r[1]]==['/api/dialogs/1/file/1']
 assert not errs,errs;print(w,'photo preview zoom, pan, navigation, cached JPEG and modal cleanup OK');b.close()
