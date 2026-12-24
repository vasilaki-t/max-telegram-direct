"""Copy only the explicitly selected synthetic message; no clipboard reads or network."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
calls=[];older_calls=[];state={"earlier":False,"missing_two":False,"edited_one":False}
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 calls.append(path)
 if path=='/api/dialogs/1/history' and u.query=='before=3':
  older_calls.append(u.query)
  if len(older_calls)==1:return route.fulfill(status=503,body='{}',headers=headers,content_type='application/json')
  return route.fulfill(status=200,body=json.dumps({'messages':[{'id':1,'text':'Текст <script>\nsynthetic line','out':False}],'older':False}),headers=headers,content_type='application/json')
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Copy test','preview':'Test','unread':0},{'id':'2','title':'Other','preview':'Second','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'text':'Текст <script>\nsynthetic line','out':False},{'id':2,'text':'Second text','out':True},{'id':3,'text':'','media':{'label':'File','download':False}}], 'older':False},'/api/dialogs/2/history':{'messages':[{'id':1,'text':'Other message','out':False}],'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path=='/api/dialogs/1/history' and state['edited_one'] and not u.query:vals[path]['messages'][0]['text']='Changed synthetic message'
 if path=='/api/dialogs/1/history' and state['missing_two'] and not u.query:vals[path]['messages']=[m for m in vals[path]['messages'] if m['id']!=2]
 if path=='/api/dialogs/1/history' and state['earlier'] and not u.query:vals[path]['messages']=vals[path]['messages'][2:];vals[path]['older']=True
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script('''(()=>{window.copied=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>copied.push(t)}});})()''')
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-menu="1"]').wait_for()
 assert pg.evaluate('()=>copied.length===0') and pg.locator('[data-message-menu="3"]').count()==0
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="copy"]').click()
 assert pg.evaluate('()=>copied')==['Текст <script>\nsynthetic line']
 assert pg.locator('#message-actions').is_hidden()
 assert pg.locator('#copy-status').inner_text()=='Текст скопирован.'
 pg.evaluate('()=>{window.localShares=[];Object.defineProperty(navigator,"share",{configurable:true,value:async d=>localShares.push(d)});Object.defineProperty(navigator,"canShare",{configurable:true,value:d=>typeof d.text==="string"})}')
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="share"]').click()
 assert pg.evaluate('()=>localShares')==[{'text':'Текст <script>\nsynthetic line'}] and pg.locator('#message-actions').is_hidden()
 pg.evaluate('()=>Object.defineProperty(navigator,"share",{configurable:true,value:async()=>{throw new DOMException("cancel","AbortError")}})')
 pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="share"]').click()
 assert pg.locator('#message-actions').is_hidden()
 pg.evaluate('()=>Object.defineProperty(navigator,"canShare",{configurable:true,value:()=>false})')
 pg.locator('[data-message-menu="1"]').click();assert pg.locator('[data-message-action="share"]').count()==0;pg.keyboard.press('Escape')
 pg.evaluate('''()=>{Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async()=>{throw Error("denied")}}});document.execCommand=(name)=>{if(name!=="copy")throw Error("unexpected");copied.push(document.activeElement.value);return true;};}''')
 pg.locator('[data-message-menu="2"]').focus();pg.keyboard.press('Shift+F10');assert pg.locator('#message-actions').is_visible();pg.locator('[data-message-action="copy"]').click()
 assert pg.evaluate('()=>copied.at(-1)')=='Second text' and pg.locator('.clipboard-helper').count()==0
 pg.evaluate('()=>{document.execCommand=()=>false;}')
 pg.locator('[data-message-id="1"] .message-text').click(button='right');pg.locator('[data-message-action="copy"]').click();pg.get_by_text('Буфер обмена недоступен.',exact=False).wait_for()
 assert pg.locator('.clipboard-helper').count()==0
 pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="select"]').click()
 assert pg.locator('[data-select-message="2"]').get_attribute('aria-pressed')=='true'
 pg.locator('#selection-close').click()
 # Inserting a quote is plain text, preserves existing selection/draft, never sends.
 field=pg.locator('#write');field.fill('Черновик');field.evaluate('(f)=>f.setSelectionRange(0,8)')
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="quote"]').click()
 expected='Черновик\n\n> Текст <script>\n> synthetic line\n\n'
 assert field.input_value()==expected and field.evaluate('(f)=>f.selectionEnd')==len(expected)
 assert pg.locator('#composer-count').inner_text()==str(len(expected))+' / 4096'
 assert field.evaluate('(f)=>document.activeElement===f') and pg.evaluate('()=>copied.length')==2
 assert pg.locator('#write script').count()==0
 field.fill('x'*4090);pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="quote"]').click()
 assert field.input_value()=='x'*4090
 pg.get_by_text('Цитата не помещается',exact=False).wait_for()
 field.fill('keep');pg.evaluate('()=>{busy=true}');pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="quote"]').click()
 assert field.input_value()=='keep';pg.evaluate('()=>{busy=false;composerState()}')
 field.fill('');pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="quote"]').click()
 assert field.input_value()=='Вы:\n> Second text\n\n'
 field.fill('')
 # Quote a literal selected part of this message, not the rest.
 pg.evaluate('()=>{const n=messageEntry("1").querySelector(".message-text").firstChild,r=document.createRange();r.setStart(n,6);r.setEnd(n,14);getSelection().removeAllRanges();getSelection().addRange(r);}')
 assert pg.evaluate('()=>messageSelectedFragment("1")')=='<script>'
 pg.evaluate('()=>{window.fragmentCopies=[];window.previousClipboard=navigator.clipboard;Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>fragmentCopies.push(t)}})}')
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="copy-fragment"]').click()
 pg.wait_for_function('()=>fragmentCopies.length===1')
 assert pg.evaluate('()=>fragmentCopies')==['<script>'] and field.input_value()=='' and pg.locator('#copy-status').inner_text()=='Фрагмент скопирован.'
 # If sync changes the source after opening the action menu, stale
 # selection cannot trigger a clipboard write.
 pg.evaluate('()=>{const n=messageEntry("1").querySelector(".message-text").firstChild,r=document.createRange();r.setStart(n,6);r.setEnd(n,14);getSelection().removeAllRanges();getSelection().addRange(r);}')
 pg.locator('[data-message-menu="1"]').click();state['edited_one']=True;pg.evaluate('()=>fetchHistory("latest")')
 pg.locator('[data-message-action="copy-fragment"]').click()
 assert pg.evaluate('()=>fragmentCopies')==['<script>']
 pg.get_by_text('Выделенный фрагмент изменился',exact=False).wait_for()
 state['edited_one']=False;pg.evaluate('()=>fetchHistory("latest")')
 pg.evaluate('()=>{Object.defineProperty(navigator,"clipboard",{configurable:true,value:previousClipboard});const n=messageEntry("1").querySelector(".message-text").firstChild,r=document.createRange();r.setStart(n,6);r.setEnd(n,14);getSelection().removeAllRanges();getSelection().addRange(r);}')
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="quote-fragment"]').click()
 assert field.input_value()=='> <script>\n\n' and pg.locator('#write script').count()==0
 pg.locator('#draft-undo-insert').click();assert field.input_value()==''
 pg.evaluate('()=>{const n=messageEntry("1").querySelector(".message-text").firstChild,r=document.createRange();r.setStart(n,6);r.setEnd(n,14);getSelection().removeAllRanges();getSelection().addRange(r);}')
 pg.locator('[data-message-menu="2"]').click();assert pg.locator('[data-message-action="quote-fragment"]').count()==0 and pg.locator('[data-message-action="copy-fragment"]').count()==0
 pg.keyboard.press('Escape');pg.evaluate('()=>getSelection().removeAllRanges()')
 # Long touch opens only on stationary release, never executes actions.
 def touch_event(kind,x=12,y=15,pointer=11,primary=True):
  pg.locator('[data-message-id="1"] .message-text').evaluate('(n,v)=>n.dispatchEvent(new PointerEvent(v.kind,{bubbles:true,pointerType:"touch",isPrimary:v.primary,pointerId:v.pointer,clientX:v.x,clientY:v.y}))',dict(kind=kind,x=x,y=y,pointer=pointer,primary=primary))
 touch_event('pointerdown');pg.wait_for_timeout(100);touch_event('pointerup');assert pg.locator('#message-actions').is_hidden()
 touch_event('pointerdown');touch_event('pointermove',x=40);pg.wait_for_timeout(580);touch_event('pointerup',x=40);assert pg.locator('#message-actions').is_hidden()
 touch_event('pointerdown');touch_event('pointerdown',pointer=12,primary=False);pg.wait_for_timeout(580);touch_event('pointerup');assert pg.locator('#message-actions').is_hidden()
 touch_event('pointerdown');touch_event('pointercancel');pg.wait_for_timeout(580);touch_event('pointerup');assert pg.locator('#message-actions').is_hidden()
 touch_event('pointerdown');pg.wait_for_timeout(580);touch_event('pointerup');assert pg.locator('#message-actions').is_visible()
 pg.keyboard.press('Escape')
 if w<500:
  pg.locator('[data-message-id="1"]').scroll_into_view_if_needed();box=pg.locator('[data-message-id="1"]').bounding_box()
  # Bubble padding: do not intercept actual native text/link selection.
  cdp=pg.context.new_cdp_session(pg);pt={'x':box['x']+3,'y':box['y']+3}
  cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[pt]});pg.wait_for_timeout(650);cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  pg.locator('#message-actions').wait_for(state='visible');pg.keyboard.press('Escape')

 # Local bookmarks hold only chat and message IDs; no pinned-message API.
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="bookmark"]').click()
 assert pg.locator('[data-message-id="1"] .message-bookmark-mark').count()==1
 pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="bookmark"]').click()
 pg.evaluate('()=>select("2")');pg.get_by_text('Other message',exact=True).wait_for()
 assert not pg.locator('.message-bookmark-mark').count()
 pg.locator('#room-name').click();assert pg.locator('#chat-info-bookmarks').is_hidden();pg.keyboard.press('Escape')
 pg.evaluate('()=>back()');filtered=pg.locator('[data-filter="bookmarks"]')
 assert filtered.is_visible() and filtered.inner_text()=='Закладки (1)'
 filtered.click();assert pg.locator('[data-peer="1"]').is_visible() and pg.locator('[data-peer="2"]').count()==0
 assert '(2)' in pg.locator('[data-open-bookmarks="1"]').get_attribute('aria-label')
 pg.locator('[data-open-bookmarks="1"]').click();pg.locator('#message-bookmarks').wait_for(state='visible')
 assert pg.locator('[data-bookmark-message]').evaluate_all('(xs)=>xs.map(x=>x.dataset.bookmarkMessage)')==['2','1']
 pg.locator('#bookmarks-close').click();pg.evaluate('()=>back()');pg.locator('[data-filter="all"]').click()
 pg.evaluate('()=>select("1")');pg.locator('[data-message-id="1"] .message-bookmark-mark').wait_for()
 assert pg.evaluate('()=>messageBookmarks.size===2&&[...messageBookmarks.values()].every(x=>Object.keys(x).sort().join(",")==="id,peer")')
 assert pg.evaluate('()=>!Object.keys(localStorage).some(k=>k.includes("bookmark"))')
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click()
 assert pg.locator('#message-bookmarks').is_visible() and pg.locator('[data-bookmark-message]').evaluate_all('(xs)=>xs.map(x=>x.dataset.bookmarkMessage)')==['2','1']
 assert '<script>' in pg.locator('[data-bookmark-message="1"]').inner_text() and pg.locator('#bookmarks-list script').count()==0
 q=pg.locator('#bookmarks-query');q.fill('<script>')
 assert pg.locator('[data-bookmark-message]').evaluate_all('(xs)=>xs.map(x=>x.dataset.bookmarkMessage)')==['1']
 assert pg.locator('[data-bookmark-message="1"] mark').inner_text()=='<script>'
 assert pg.locator('#bookmarks-status').inner_text().startswith('Найдено 1') and pg.locator('#bookmarks-list script').count()==0
 q.fill('no match');assert pg.get_by_text('В загруженных закладках ничего не найдено.').is_visible()
 q.fill('<script>');q.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.bookmarkMessage')=='1'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.id')=='bookmarks-query' and q.input_value()=='<script>'
 q.press('Enter');assert pg.locator('#message-bookmarks').is_hidden() and q.input_value()==''
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click()

 pg.locator('[data-bookmark-message="1"]').click();assert pg.locator('#message-bookmarks').is_hidden() and pg.locator('[data-message-id="1"]').evaluate('(n)=>n.classList.contains("media-jump")')
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click()
 # Simulate server removal through the same mock used by periodic sync.
 state['missing_two']=True;pg.evaluate('()=>fetchHistory("latest")')
 assert pg.locator('#bookmarks-status').inner_text()=='Загружено 1 из 2 закладок'
 pg.evaluate('()=>fetchHistory("latest")')
 assert pg.locator('.bookmark-unloaded').is_visible() and pg.locator('[data-bookmark-message="2"]').count()==0
 q.fill('no match');assert pg.locator('.bookmark-unloaded').count()==0 and pg.locator('#bookmarks-status').inner_text().startswith('Найдено 0 · Загружено 1 из 2')
 q.fill('')
 assert pg.locator('[data-remove-bookmark="2"]').is_visible()
 pg.locator('[data-remove-bookmark="2"]').click()
 assert pg.locator('#bookmarks-status').inner_text()=='Загружено 1 из 1 закладок' and pg.locator('.bookmark-unloaded').count()==0
 assert pg.evaluate('()=>messageBookmarks.size===1&&document.activeElement.dataset.removeBookmark==="1"')
 state['missing_two']=False;pg.evaluate('()=>fetchHistory("latest")')

 pg.evaluate('()=>hideScreen()');assert pg.locator('#message-bookmarks').is_hidden() and pg.locator('#bookmarks-list li').count()==0 and q.input_value()==''
 pg.locator('#show-screen').click()
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click();pg.locator('[data-remove-bookmark="1"]').click()
 assert pg.locator('#bookmarks-status').inner_text()=='Загружено 0 из 0 закладок' and pg.locator('.message-bookmark-mark').count()==0
 assert pg.evaluate('()=>document.activeElement.id')=='bookmarks-close'
 pg.locator('#bookmarks-close').click();pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="bookmark"]').click()
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click();pg.locator('#bookmarks-clear').click()
 assert pg.locator('#bookmarks-status').inner_text()=='Загружено 0 из 0 закладок'
 assert pg.evaluate('()=>messageBookmarks.size===0') and pg.locator('.message-bookmark-mark').count()==0
 assert pg.locator('#bookmarks-clear').inner_text()=='Вернуть закладки (1)' and pg.locator('#bookmarks-clear').is_enabled()
 before=len(calls);pg.locator('#bookmarks-clear').click()
 assert pg.evaluate('()=>messageBookmarks.size===1&&bookmarkClearUndo===null') and pg.locator('.message-bookmark-mark').count()==1
 # Only unrelated ordinary synchronization may occur while restoring.
 assert set(calls[before:])<={'/api/dialogs/1/history','/api/dialogs','/api/telegram/notifications'} and pg.locator('#bookmarks-clear').inner_text()=='Очистить закладки этого чата'
 pg.locator('#bookmarks-clear').click();assert pg.evaluate('()=>messageBookmarks.size===0')
 assert filtered.is_hidden()
 pg.locator('#bookmarks-close').click()
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="bookmark"]').click()
 state['earlier']=True;pg.evaluate('async()=>{await historyTail;rows=rows.filter(m=>m.id===3);for(let i=4;i<=242;i++)rows.push({id:i,text:"Synthetic "+i,out:false,sender:"",sender_name:"",at:"",media:null});older=true;renderMessages()}')
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click()
 load=pg.locator('#bookmarks-load-older');assert load.is_visible() and not older_calls and load.inner_text()=='Перейти в более раннюю историю'
 load.click();pg.wait_for_function('()=>el("bookmarks-load-status").textContent.includes("Повторите")');assert len(older_calls)==1 and not load.is_disabled()
 q.fill('<script>');load.click();pg.locator('[data-bookmark-message="1"]').wait_for()
 assert len(older_calls)==2 and load.is_hidden() and q.input_value()=='<script>' and pg.evaluate('()=>historyWindow&&rows.length===240')
 state['earlier']=False
 assert pg.locator('[data-bookmark-message="1"] mark').inner_text()=='<script>'
 pg.locator('#bookmarks-close').click();pg.evaluate('()=>fetchHistory("return")')
 pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="bookmark"]').click()
 pg.evaluate('()=>{historyWindow=true;rows=rows.filter(m=>m.id===1);renderMessages()}')
 pg.locator('#room-name').click();pg.locator('#chat-info-bookmarks').click()
 latest=pg.locator('#bookmarks-load-latest');assert latest.is_visible() and pg.locator('[data-bookmark-message="2"]').count()==0
 latest.click();pg.locator('[data-bookmark-message="2"]').wait_for()
 assert latest.is_hidden() and pg.evaluate('()=>!historyWindow&&messageBookmarks.size===2')
 assert pg.locator('[data-bookmark-message="1"]').is_visible() and pg.locator('#bookmarks-load-status').inner_text().startswith('Последние сообщения загружены')
 pg.locator('#bookmarks-clear').click();assert pg.locator('#bookmarks-clear').inner_text()=='Вернуть закладки (2)';pg.locator('#bookmarks-close').click();assert pg.evaluate('()=>bookmarkClearUndo===null')
 pg.locator('[data-message-menu="1"]').click();pg.keyboard.press('Escape');assert pg.locator('#message-actions').is_hidden()
 pg.locator('[data-message-menu="1"]').click();pg.evaluate('()=>hideScreen()');assert pg.locator('#message-actions').is_hidden() and pg.locator('#privacy-cover').is_visible();pg.locator('#show-screen').click()
 pg.locator('[data-message-menu="1"]').click();pg.evaluate('()=>back()');assert pg.locator('#message-actions').is_hidden()
 pg.evaluate('()=>reset()');assert pg.evaluate('()=>messageBookmarks.size===0')
 assert '/api/dialogs/1/send'  not in calls and not errors, errors
 print(w,'explicit message copy, exact plain text, fallback, no network/send pass');b.close()
