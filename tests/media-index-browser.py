"""Local attachment/link directory only uses the loaded history."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
calls=[];older_chat=[False];fail_older=[True];photo_chat=[False]
import io,wave
from PIL import Image
preview=io.BytesIO();Image.new('RGB',(24,24),'#225577').save(preview,format='JPEG');jpeg=preview.getvalue()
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
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Attachments','preview':'Old','unread':0},{'id':'2','title':'Other','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'at':'2026-10-15T12:00:00Z','text':'Photo caption','media':{'image_id':'p1','label':'Photo A'}},{'id':2,'at':'2026-10-16T12:00:00Z','text':'File caption','media':{'label':'demo.pdf','download':True}},{'id':3,'at':'2026-11-15T12:00:00Z','text':'Link https://safe.example/path and https://another.example/long?x=2. https://safe.example/path javascript:alert(1)'},{'id':4,'text':'Plain text javascript:alert(9)'},{'id':5,'at':'2026-11-16T12:00:00Z','text':'Voice note','media':{'label':'report.ogg','download':True}},{'id':6,'text':'Video sample','media':{'label':'clip.webm','download':True}}], 'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path=='/api/dialogs/2/history' and older_chat[0]:
  if u.query=='before=41':
   calls.append('before=41')
   if fail_older[0]:return route.fulfill(status=503,body='{"detail":"unavailable"}',headers=headers,content_type='application/json')
   return route.fulfill(status=200,body=json.dumps({'messages':[{'id':1,'at':'2026-09-15T12:00:00Z','text':'archive file','media':{'label':'archive.pdf','download':True}}],'older':False}),headers=headers,content_type='application/json')
  vals[path]={'messages':[{'id':41,'at':'2026-11-15T12:00:00Z','text':'latest file','media':{'label':'latest.pdf','download':True}}],'older':True}
 if path=='/api/dialogs/2/history' and photo_chat[0]:vals[path]={'messages':[{'id':i,'at':'2026-10-15T12:00:00Z' if i<18 else '2026-11-15T12:00:00Z','media':{'image_id':f'photo-{i}','label':f'Photo {i}'}} for i in range(11,19)],'older':False}
 if path.endswith('/file/2'):return route.fulfill(status=200,body=b'%PDF-synthetic',headers={**headers,'Content-Type':'application/octet-stream'})
 if path.endswith('/file/5'):return route.fulfill(status=200,body=wav,headers={**headers,'Content-Type':'application/octet-stream','Access-Control-Expose-Headers':'Content-Disposition','Content-Disposition':'attachment; filename=sample.wav'})
 if '/photo/' in path:return route.fulfill(status=200,body=jpeg,headers={**headers,'Content-Type':'image/jpeg'})
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script('window.IntersectionObserver=class {observe(){} unobserve(){} disconnect(){}};')
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="4"]').wait_for()
 pg.locator('#room-name').click()
 assert pg.locator('#chat-info').is_visible() and pg.locator('#chat-info-name').inner_text()=='Attachments'
 assert pg.locator('#chat-info-stats dd').all_inner_texts()==['0','6','1','3','3','1','1']
 direct=pg.locator('[data-chat-media-kind="audio"]');direct.focus()
 pg.evaluate('()=>paintChatInfo()');assert pg.evaluate('()=>document.activeElement.dataset.chatMediaKind')=='audio'
 direct.click();assert pg.locator('#media-browser').is_visible() and pg.locator('[data-media-filter="audio"]').get_attribute('aria-pressed')=='true'
 assert pg.locator('[data-media-message]').count()==1 and pg.locator('[data-media-message="5"]').is_visible()
 assert not any('/file/' in path for path in calls)
 pg.locator('#media-browser-close').click();pg.locator('#room-name').click()
 pg.locator('#chat-info-search').click();assert pg.locator('#message-search').is_visible() and pg.locator('#chat-info').is_hidden()
 if w<=400:pg.locator('#message-filter-toggle').click()
 kind=pg.locator('#message-kind');q=pg.locator('#message-query')
 for k,ids in [('photo',['1']),('file',['2','5','6']),('link',['3']),('audio',['5']),('video',['6'])]:
  kind.select_option(k);assert pg.locator('.message-match').evaluate_all('(xs)=>xs.map(x=>x.dataset.messageId)')==ids
  assert pg.locator('#message-search-count').inner_text().endswith('загруженная история')
 kind.select_option('file');q.fill('note');assert pg.locator('.message-match').count()==1 and pg.locator('.message-match-current').get_attribute('data-message-id')=='5'
 kind.select_option('photo');assert pg.locator('.message-match').count()==0 and pg.locator('#message-results-open').is_disabled()
 q.fill('');pg.locator('#message-results-open').click();assert pg.locator('[data-search-result="1"]').is_visible();pg.locator('[data-search-result="1"]').click()
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='1'
 kind.select_option('link');q.fill('javascript');assert pg.locator('.message-match-current').get_attribute('data-message-id')=='3'
 assert pg.locator('[data-message-id="3"] a').count()==3
 pg.locator('#message-close').click();assert kind.input_value()=='all' and q.input_value()==''

 pg.locator('#room-avatar').click();assert pg.locator('#chat-info').is_visible()
 pg.locator('#chat-info-media').click()
 assert pg.locator('#chat-info').is_hidden() and pg.locator('#media-browser').is_visible()
 assert pg.locator('[data-media-message]').count()==5
 order=pg.locator('#media-order');assert order.input_value()=='newest'
 before_sort=len(calls);order.select_option('oldest')
 assert pg.locator('[data-media-message]').evaluate_all('(xs)=>xs.map(x=>x.dataset.mediaMessage)')==['1','2','3','5','6']
 order.select_option('newest');assert pg.locator('[data-media-message]').evaluate_all('(xs)=>xs.map(x=>x.dataset.mediaMessage)')==['6','5','3','2','1'] and len(calls)==before_sort
 assert pg.locator('#media-month option').evaluate_all('(xs)=>xs.map(x=>x.value)')==['all','2026-11','2026-10','unknown']
 month=pg.locator('#media-month');month.select_option('2026-11')
 assert pg.locator('[data-media-message]').evaluate_all('(xs)=>xs.map(x=>x.dataset.mediaMessage)')==['5','3']
 pg.locator('[data-media-filter="file"]').click();assert pg.locator('[data-media-message]').count()==1
 pg.locator('#media-query').fill('no match');assert pg.locator('[data-media-message]').count()==0 and month.input_value()=='2026-11'
 pg.locator('#media-query').fill('');month.select_option('unknown');assert pg.locator('[data-media-message="6"]').is_visible()
 month.select_option('2026-10');assert pg.locator('[data-media-message="2"]').is_visible()
 pg.locator('[data-media-filter="all"]').click();assert pg.locator('[data-media-message]').count()==2
 month.select_option('all');assert pg.locator('[data-media-message]').count()==5
 query=pg.locator('#media-query');query.focus();query.press('ArrowDown')
 assert pg.evaluate('()=>document.activeElement.dataset.mediaMessage')=='6'
 pg.keyboard.press('End');assert pg.evaluate('()=>document.activeElement.dataset.mediaMessage')=='1'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.dataset.mediaMessage')=='2'
 pg.keyboard.press('Home');assert pg.evaluate('()=>document.activeElement.dataset.mediaMessage')=='6'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.id')=='media-query' and month.input_value()=='all'
 query.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.mediaMessage')=='6'
 query.fill('');query.press('Enter');assert pg.locator('#media-browser').is_visible()
 query.fill('demo.pdf');query.press('Enter');assert pg.locator('#media-browser').is_hidden()
 assert pg.locator('[data-message-id="2"]').evaluate('(n)=>n.classList.contains("media-jump")')
 assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='2'
 pg.keyboard.press('Shift+F10');assert pg.locator('#message-actions').is_visible()
 pg.keyboard.press('Escape');assert pg.locator('#message-actions').is_hidden()
 assert not any('/file/' in path for path in calls)
 pg.locator('#chat-media').click()

 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')

 pg.locator('[data-media-filter="audio"]').click();assert pg.locator('[data-media-message="5"]').is_visible() and pg.locator('[data-media-message]').count()==1
 pg.locator('[data-media-filter="video"]').click();assert pg.locator('[data-media-message="6"]').is_visible() and pg.locator('[data-media-message]').count()==1
 pg.locator('[data-media-filter="all"]').click();pg.locator('#media-query').fill('note report');assert pg.locator('[data-media-message="5"]').is_visible() and pg.locator('[data-media-message]').count()==1
 pg.locator('#media-query').fill('none');assert pg.get_by_text('В загруженных вложениях ничего не найдено.').is_visible()
 pg.locator('#media-query').fill('')
 pg.locator('[data-media-filter="file"]').click()
 assert pg.locator('[data-media-message]').count()==3 and pg.locator('[data-media-message="2"]').is_visible()
 pg.locator('[data-media-filter="link"]').click();assert pg.locator('[data-media-message="3"]').is_visible()
 links=pg.locator('#media-list .catalog-link')
 assert links.count()==3 and links.nth(0).get_attribute('href')=='https://safe.example/path'
 assert links.nth(1).get_attribute('href')=='https://another.example/long?x=2'
 assert links.nth(0).get_attribute('target')=='_blank' and links.nth(0).get_attribute('rel')=='noopener noreferrer'
 assert links.nth(0).get_attribute('referrerpolicy')=='no-referrer'
 pg.evaluate('()=>{window.linkCopies=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>linkCopies.push(t)}})}')
 assert pg.locator('#media-copy-all-links').inner_text()=='Копировать ссылки (2)'
 pg.locator('#media-copy-all-links').click();assert pg.evaluate('()=>linkCopies')==['https://safe.example/path\nhttps://another.example/long?x=2']
 assert pg.locator('#media-copy-status').inner_text()=='Скопировано ссылок: 2'
 pg.evaluate('()=>linkCopies.length=0')
 pg.locator('#media-query').fill('no match');assert pg.locator('#media-copy-all-links').is_hidden()
 pg.locator('#media-query').fill('')
 pg.locator('[data-catalog-copy-link="3:1"]').click();assert pg.evaluate('()=>linkCopies')==['https://another.example/long?x=2']
 assert pg.locator('#media-copy-status').inner_text()=='Ссылка скопирована.'
 pg.evaluate('()=>{Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async()=>{throw Error("deny")}}});document.execCommand=(n)=>{linkCopies.push(document.activeElement.value);return n==="copy"}}')
 pg.locator('[data-catalog-copy-link="3:0"]').click();assert pg.evaluate('()=>linkCopies.at(-1)')=='https://safe.example/path'
 assert pg.locator('.clipboard-helper').count()==0
 pg.locator('#media-copy-all-links').click();assert pg.evaluate('()=>linkCopies.at(-1)')=='https://safe.example/path\nhttps://another.example/long?x=2'
 pg.evaluate('()=>linkCopies.pop()')

 pg.evaluate('()=>{Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:()=>new Promise((_,reject)=>window.rejectLinkCopy=reject)}})}')
 pg.locator('[data-catalog-copy-link="3:0"]').click();pg.locator('#media-browser-close').click()
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="link"]').click()
 pg.evaluate('()=>rejectLinkCopy(Error("late denied"))')
 assert pg.locator('#media-copy-status').is_hidden() and pg.evaluate('()=>linkCopies.length===2')
 assert pg.locator('#media-browser').is_visible()
 pg.locator('#media-copy-all-links').click();pg.locator('#media-query').fill('no match')
 pg.evaluate('()=>rejectLinkCopy(Error("late bulk denied"))')
 assert pg.locator('#media-copy-all-links').is_hidden() and pg.locator('#media-copy-status').is_hidden() and pg.evaluate('()=>linkCopies.length===2')
 pg.locator('#media-query').fill('')
 # A real click opens only the explicitly chosen link; intercept the popup on the test context.
 pg.context.route('https://safe.example/**',lambda route:route.fulfill(status=200,body='synthetic destination'))
 with pg.expect_popup() as popup:links.nth(0).click()
 popup.value.wait_for_load_state();assert popup.value.url=='https://safe.example/path'
 popup.value.close();assert pg.locator('#media-browser').is_visible()
 pg.locator('[data-media-filter="photo"]').click();assert pg.locator('[data-media-message="1"]').is_visible();assert pg.locator('[data-catalog-action="photo"]').count()==0;assert pg.locator('.catalog-photo-fallback').is_visible() and pg.locator('.catalog-photo img').count()==0
 assert not any('/photo/' in path for path in calls)
 pg.locator('[data-catalog-action="photo-load"][data-catalog-id="1"]').click()
 pg.locator('[data-catalog-action="photo"][data-catalog-id="1"]').wait_for()
 assert pg.locator('#media-browser').is_visible() and pg.locator('.catalog-photo img').count()==1 and [x for x in calls if '/photo/' in x]==['/api/dialogs/1/photo/1']
 pg.locator('[data-media-message="1"]').click();assert pg.locator('#media-browser').is_hidden()
 assert pg.locator('[data-message-id="1"]').evaluate('(n)=>n.classList.contains("media-jump")')
 assert pg.locator('#media-list li').count()==0 and pg.locator('#media-query').input_value()=='' and pg.locator('#media-copy-status').is_hidden()
 assert not any('/file/' in path for path in calls)
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="audio"]').click();pg.locator('[data-catalog-action="audio"][data-catalog-id="5"]').click()
 pg.locator('#audio-viewer').wait_for(state='visible');pg.wait_for_function('()=>el("audio-player").readyState>=1')
 assert pg.locator('#media-browser').is_hidden() and pg.evaluate('()=>el("audio-player").paused')
 pg.locator('#audio-close').click()
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="file"]').click()
 with pg.expect_download() as dl:pg.locator('[data-catalog-action="file"][data-catalog-id="2"]').click()
 assert dl.value.path().read_bytes()==b'%PDF-synthetic' and pg.locator('#media-browser').is_hidden()
 pg.locator('#room-name').click();pg.evaluate('()=>select("2")');assert pg.locator('#chat-info').is_hidden() and pg.locator('#chat-info-name').inner_text()==''
 assert pg.locator('#media-browser').is_hidden() and pg.locator('#media-list li').count()==0 and pg.locator('#media-month option').count()==0
 pg.locator('#chat-media').click();assert pg.get_by_text('В загруженной истории ничего нет.').is_visible()
 pg.locator('#media-browser-close').click();pg.locator('#room-name').click();pg.locator('[data-chat-media-kind="photo"]').click()
 assert pg.locator('[data-media-filter="photo"]').get_attribute('aria-pressed')=='true' and pg.get_by_text('В загруженной истории ничего нет.').is_visible()

 assert [path for path in calls if '/file/' in path]==['/api/dialogs/1/file/5','/api/dialogs/1/file/2']
 pg.locator('#media-browser-close').click();older_chat[0]=True;pg.evaluate('()=>refreshLinked(true)')
 pg.locator('[data-message-id="41"]').wait_for();pg.locator('#chat-media').click()
 pg.locator('[data-media-filter="file"]').click();pg.locator('#media-query').fill('archive')
 assert pg.locator('[data-media-message]').count()==0 and pg.locator('#media-load-older').is_visible()
 assert calls.count('before=41')==0
 pg.locator('#media-load-older').click();pg.get_by_text('Не удалось загрузить предыдущие сообщения. Повторите попытку.').wait_for()
 assert pg.locator('#media-browser').is_visible() and not pg.locator('#media-load-older').is_disabled()
 fail_older[0]=False;pg.locator('#media-load-older').click();pg.locator('[data-media-message="1"]').wait_for()
 assert pg.locator('#media-query').input_value()=='archive' and pg.locator('[data-media-filter="file"]').get_attribute('aria-pressed')=='true'
 assert calls.count('before=41')==2 and pg.locator('#media-load-older').is_hidden()
 assert pg.locator('#media-month option[value="2026-09"]').count()==1 and pg.locator('#media-load-status').inner_text()==''
 assert pg.evaluate('()=>!historyWindow&&document.documentElement.scrollWidth<=innerWidth')
 pg.locator('#media-browser-close').click();older_chat[0]=False;photo_chat[0]=True;pg.evaluate('()=>fetchHistory("return")')
 pg.locator('#chat-media').click();pg.locator('[data-media-filter="photo"]').click();pg.locator('#media-month').select_option('2026-10')
 batch=pg.locator('#media-load-photo-batch');assert batch.is_visible() and batch.inner_text()=='Загрузить превью (6)'
 before=len([x for x in calls if '/photo/' in x]);batch.click()
 pg.wait_for_function('()=>document.querySelectorAll("[data-catalog-action=photo]").length===6')
 loaded=[x for x in calls if '/photo/' in x][before:];assert loaded==[f'/api/dialogs/2/photo/{i}' for i in range(17,11,-1)],loaded
 assert batch.is_hidden() and pg.locator('[data-catalog-action="photo-load"][data-catalog-id="11"]').is_visible()
 assert pg.locator('[data-media-message="18"]').count()==0
 # Also cache a photo outside the selected month. Gallery navigation
 # must honor the displayed set/order and avoid unrelated cached photos.
 pg.locator('#media-month').select_option('2026-11')
 pg.locator('[data-catalog-action="photo-load"][data-catalog-id="18"]').click()
 pg.locator('[data-catalog-action="photo"][data-catalog-id="18"]').wait_for()
 pg.locator('#media-month').select_option('2026-10')
 # Explicit return to the gallery restores its exact filter/month/query
 # with cached photos only; a privacy cover clears the return context.
 order.select_option('oldest');pg.locator('#media-query').fill('Photo');pg.locator('[data-catalog-action="photo"][data-catalog-id="17"]').click()
 assert pg.locator('#photo-back-catalog').is_visible() and pg.locator('#media-browser').is_hidden()
 assert pg.locator('#photo-viewer-count').inner_text()=='6 из 6 фото в подборке' and pg.locator('#photo-viewer-next').is_disabled()
 pg.locator('#photo-viewer-prev').click();assert pg.evaluate('()=>viewerMessageId("photo")')=='16'
 pg.locator('#photo-viewer-next').click();assert pg.evaluate('()=>viewerMessageId("photo")')=='17'
 pg.locator('#photo-back-catalog').click()
 assert pg.locator('#photo-viewer').is_hidden() and pg.locator('#media-query').input_value()=='Photo' and pg.locator('#media-month').input_value()=='2026-10' and order.input_value()=='oldest'
 assert pg.locator('[data-media-filter="photo"]').get_attribute('aria-pressed')=='true'
 assert pg.evaluate('()=>document.activeElement.dataset.catalogId')=='17'
 pg.locator('#media-query').fill('Photo 15');pg.locator('[data-catalog-action="photo"][data-catalog-id="15"]').click()
 assert pg.locator('#photo-viewer-count').inner_text()=='1 из 1 фото в подборке' and pg.locator('#photo-viewer-prev').is_disabled() and pg.locator('#photo-viewer-next').is_disabled()
 pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click()
 assert pg.locator('#photo-back-catalog').is_hidden() and pg.evaluate('()=>photoCatalogReturn===null')
 pg.locator('#chat-media').click();assert order.input_value()=='newest';pg.locator('[data-media-filter="photo"]').click()
 pg.locator('#media-month').select_option('2026-11');assert pg.locator('[data-catalog-action="photo"][data-catalog-id="18"]').is_visible()
 assert len([x for x in calls if '/photo/' in x])==before+7
 assert not errors,errors
 print(w,'loaded media categories, jump, empty state and chat-switch cleanup pass');b.close()
