"""Copy only the explicitly selected synthetic message; no clipboard reads or network."""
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
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 calls.append(path)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Copy test','preview':'Test','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':1,'sender_name':'Анна','at':'2026-12-23T10:15:00Z','text':'Текст <script>\nsynthetic line','out':False},{'id':2,'text':'Second text','out':True},{'id':3,'text':'','media':{'label':'File','download':False}}], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,accept_downloads=True,timezone_id="UTC").new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.add_init_script('''(()=>{window.copied=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:async t=>copied.push(t)}});})()''')
 def open_extras():
  if w<=400 and pg.locator('#selection-more').get_attribute('aria-expanded')=='false':pg.locator('#selection-more').click()
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-menu="1"]').wait_for()
 # Select only real loaded text matches; file-only search results cannot be selected.
 pg.locator('#find-message').click()
 if w<=400:pg.locator('#message-filter-toggle').click()
 pg.locator('#message-kind').select_option('file');pg.locator('#message-results-open').click()
 assert pg.locator('#message-results-select').is_disabled()
 pg.locator('#message-results-close').click();pg.locator('#message-kind').select_option('all');pg.locator('#message-query').fill('Second')
 pg.locator('#message-results-open').click();assert pg.locator('#message-results-select').inner_text()=='Выбрать найденные (1)'
 pg.locator('#message-results-select').click()
 assert pg.locator('#selection-bar').is_visible() and pg.evaluate('()=>[...selectedMessages]')==['2']
 assert pg.evaluate('()=>copied.length===0') and pg.locator('#message-search').is_visible()
 pg.locator('#message-query').fill('synthetic');pg.locator('#message-results-open').click()
 assert pg.locator('#message-results-select').inner_text()=='Добавить найденные (1)'
 pg.locator('#message-results-select').click();assert pg.evaluate('()=>[...selectedMessages]')==['2','1']
 pg.locator('#selection-close').click();pg.locator('#message-close').click()
 assert pg.evaluate('()=>copied.length===0&&selectedMessages.size===0')
 pg.locator('#chat-tools').click();pg.locator('#select-messages').click()
 assert pg.locator('#selection-bar').is_visible() and pg.locator('[data-select-message="3"]').count()==0
 pg.locator('#selection-all').click();assert pg.locator('#selection-count').inner_text()=='Выбрано: 2' and pg.locator('#selection-all').inner_text()=='Снять'
 open_extras()
 with pg.expect_download() as dl:pg.locator('#selection-export').click()
 assert dl.value.suggested_filename=='telegram-selected.txt'
 data=dl.value.path().read_text();assert 'Анна\nТекст <script>' in data and '10:15' in data and 'Вы\nSecond text' in data
 assert 'File' not in data and pg.evaluate('()=>copied.length===0')
 # The system share sheet is an explicit plain-text action, not a Telegram forward.
 pg.evaluate('()=>{window.multiShares=[];Object.defineProperty(navigator,"share",{configurable:true,value:async data=>multiShares.push(data)});Object.defineProperty(navigator,"canShare",{configurable:true,value:()=>false});paintSelection();}')
 share=pg.locator('#selection-share');assert share.is_hidden()
 pg.evaluate('()=>{Object.defineProperty(navigator,"canShare",{configurable:true,value:d=>typeof d.text==="string"});paintSelection();}')
 assert share.is_visible() and pg.evaluate('()=>multiShares.length===0')
 share.click()
 assert pg.evaluate('()=>multiShares')==[{'text':'Текст <script>\nsynthetic line\n\nSecond text'}]
 assert pg.evaluate('()=>copied.length===0&&selectedMessages.size===2') and pg.locator('#selection-bar').is_visible()
 pg.evaluate('()=>Object.defineProperty(navigator,"share",{configurable:true,value:async()=>{throw new DOMException("cancel","AbortError")}})')
 share.click();assert pg.locator('#selection-bar').is_visible()

 pg.locator('#selection-all').click();assert pg.locator('#selection-count').inner_text()=='Выбрано: 0'
 pg.locator('[data-select-message="2"]').click();pg.locator('[data-select-message="1"]').click()
 assert pg.locator('#selection-count').inner_text()=='Выбрано: 2' and pg.evaluate('()=>copied.length===0')
 pg.evaluate('()=>renderMessages({anchor:true})')
 assert pg.locator('[data-select-message="1"]').get_attribute('aria-pressed')=='true'
 pg.locator('#selection-copy').click();pg.get_by_text('Выбранные сообщения скопированы.',exact=True).last.wait_for()
 assert pg.evaluate('()=>copied')==['Текст <script>\nsynthetic line\n\nSecond text']
 assert pg.locator('#selection-bar').is_hidden()
 pg.locator('#chat-tools').click();pg.locator('#select-messages').click()
 pg.locator('[data-select-message="1"]').click();pg.locator('#selection-close').click()
 assert pg.locator('#selection-bar').is_hidden() and pg.evaluate('()=>selectedMessages.size===0')
 field=pg.locator('#write');field.fill('x'*4090);pg.locator('#chat-tools').click();pg.locator('#select-messages').click()
 pg.locator('[data-select-message="2"]').click();pg.locator('[data-select-message="1"]').click()
 open_extras();pg.locator('#selection-quote').click();assert pg.locator('#selection-bar').is_visible() and field.input_value()=='x'*4090
 pg.get_by_text('Цитата не помещается',exact=False).wait_for()
 field.fill('Draft');field.evaluate('(f)=>f.setSelectionRange(0,5)');pg.locator('#selection-quote').click()
 expected='Draft\n\nАнна:\n> Текст <script>\n> synthetic line\n\nВы:\n> Second text\n\n'
 assert field.input_value()==expected and field.evaluate('(f)=>f.selectionEnd')==len(expected)
 assert pg.locator('#selection-bar').is_hidden() and pg.evaluate('()=>selectedMessages.size===0&&copied.length===1')
 assert pg.locator('#write script').count()==0
 undo_insert=pg.locator('#draft-undo-insert');assert undo_insert.is_visible()
 undo_insert.click();assert field.input_value()=='Draft' and field.evaluate('(f)=>[f.selectionStart,f.selectionEnd]')==[0,5]
 assert undo_insert.is_hidden() and pg.evaluate('()=>copied.length===1')

 # Range selection is explicit on mobile or with Shift+click; nontext rows are excluded.
 pg.evaluate('()=>{rows.push({id:4,text:"Later text",out:false,media:null,sender:"",sender_name:"",at:""});renderMessages()}')
 pg.locator('#chat-tools').click();pg.locator('#select-messages').click();range_button=pg.locator('#selection-range')
 assert range_button.is_disabled()
 pg.locator('[data-select-message="1"]').click();range_button.click()
 assert range_button.get_attribute('aria-pressed')=='true'
 pg.locator('[data-select-message="4"]').click()
 assert pg.evaluate('()=>[...selectedMessages].sort().join(",")==="1,2,4"&&rangeArmed===false')
 pg.locator('#selection-all').click();assert pg.locator('#selection-count').inner_text()=='Выбрано: 0'
 pg.locator('[data-select-message="4"]').click();pg.locator('[data-select-message="1"]').click(modifiers=['Shift'])
 assert pg.evaluate('()=>[...selectedMessages].sort().join(",")==="1,2,4"')
 assert pg.evaluate('()=>copied.length===1')
 pg.locator('#selection-close').click()
 pg.locator('#chat-tools').click();pg.locator('#select-messages').click();pg.locator('[data-select-message="2"]').click();pg.evaluate('()=>back()')
 assert pg.locator('#selection-bar').is_hidden() and pg.evaluate('()=>selectedMessages.size===0')
 pg.evaluate('()=>select("1")');pg.locator('[data-message-menu="1"]').wait_for();pg.locator('#chat-tools').click();pg.locator('#select-messages').click()
 open_extras();meta=pg.locator('#selection-copy-meta');assert meta.is_disabled()
 pg.locator('[data-select-message="2"]').click();pg.locator('[data-select-message="1"]').click()
 meta.click();pg.wait_for_function('()=>copied.length===2')
 assert pg.evaluate('()=>copied[1]')==data and pg.locator('#selection-bar').is_hidden()
 # A single explicit metadata-copy action uses the same honest format;
 # absent timestamps/authors stay unknown rather than inferred.
 pg.locator('[data-message-menu="1"]').click();pg.locator('[data-message-action="copy-meta"]').click()
 pg.wait_for_function('()=>copied.length===3')
 assert pg.evaluate('()=>copied[2]')==data.split('\n\n')[0]
 assert pg.locator('#copy-status').inner_text()=='Сообщение с датой и автором скопировано.'
 pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="copy-meta"]').click()
 pg.wait_for_function('()=>copied.length===4')
 assert pg.evaluate('()=>copied[3]')=='[Дата не указана] Вы\nSecond text'
 assert '/api/dialogs/1/send' not in calls and not errors, errors
 print(w,'selection, exact chronological copy, repaint, cancel, chat cleanup, no sending pass');b.close()
