"""Growing composer, limits, and deliberate keyboard send without IME duplicates."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
sends=[]
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 if path.endswith('/send'):sends.append(route.request.post_data_json)
 vals={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Editor test with very long chat title for narrow devices','preview':'Old','unread':0},{'id':'2','title':'Other chat','preview':'Other','unread':0}]},'/api/dialogs/1/history':{'messages':[{'id':i,'text':'message '+str(i)+' test '*12,'out':False} for i in range(1,50)], 'older':False},'/api/telegram/notifications':{'available':False,'enabled':False}}
 return route.fulfill(status=200,body=json.dumps(vals.get(path,{})),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.get_by_text('message 49 test '*0+'message 49',exact=False).last.wait_for()
 assert pg.locator('#send svg').count()==1 and pg.locator('#send').get_attribute('aria-label')=='Отправить сообщение'
 for id in ['find-message','chat-media','chat-tools']+(['back'] if w<641 else []):
  target=pg.locator('#'+id);box=target.bounding_box();assert target.locator('svg').count()==1 and target.get_attribute('aria-label')
  assert box['width']>=43 and box['height']>=43 and box['x']+box['width']<=w
 assert pg.locator('#room-name').evaluate('(n)=>n.clientWidth>40')
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 pg.locator('#find-message').click();assert pg.locator('#message-search').is_visible();pg.locator('#message-close').click()
 pg.locator('#chat-media').click();assert pg.locator('#media-browser').is_visible();pg.locator('#media-browser-close').click()
 field=pg.locator('#write');initial=field.bounding_box()['height']
 field.fill('\n'.join(['Text row']*12));assert field.bounding_box()['height']>initial+30
 assert field.bounding_box()['height']<=h*0.25+2
 assert pg.locator('#composer-count').inner_text()==f"{len(field.input_value())} / 4096"
 assert pg.evaluate('()=>nearLatest()')
 clear=pg.locator('#draft-clear')
 # Undo restores the true editor selection direction and scroll position,
 # not merely the draft text and numerical cursor endpoints.
 long_draft='\n'.join(['Long row '+str(i) for i in range(40)])
 field.fill(long_draft);field.evaluate('(f)=>{f.setSelectionRange(100,110,"backward");f.scrollTop=150}')
 saved_scroll=field.evaluate('(f)=>f.scrollTop');assert saved_scroll>0
 clear.click();clear.click()
 assert field.input_value()==long_draft and field.evaluate('(f)=>[f.selectionStart,f.selectionEnd,f.selectionDirection,f.scrollTop]')==[100,110,'backward',saved_scroll]
 field.evaluate('(f)=>{f.setSelectionRange(100,110,"backward");f.scrollTop=150}')
 pg.locator('#emoji-open').click();pg.get_by_role('button',name='Улыбка',exact=True).click();pg.locator('#emoji-close').click()
 pg.locator('#draft-undo-insert').click()
 assert field.input_value()==long_draft and field.evaluate('(f)=>[f.selectionStart,f.selectionEnd,f.selectionDirection,f.scrollTop]')==[100,110,'backward',saved_scroll]
 pg.evaluate('()=>{recentEmoji.length=0;paintRecentEmoji()}')
 field.fill('Private 🙂 draft\nsecond');field.evaluate('(f)=>f.setSelectionRange(8,10)')
 clear.click();assert field.input_value()=='' and clear.inner_text()=='Вернуть' and not sends
 clear.click();assert field.input_value()=='Private 🙂 draft\nsecond' and field.evaluate('(f)=>[f.selectionStart,f.selectionEnd]')==[8,10]
 assert clear.inner_text()=='Очистить'
 clear.click();field.fill('New draft');assert clear.inner_text()=='Очистить'
 clear.click();pg.evaluate('()=>select("2")');pg.evaluate('()=>select("1")')
 assert field.input_value()=='' and clear.is_hidden() and pg.evaluate('()=>draftClearUndo===null')
 field.fill('Sensitive draft');clear.click();pg.evaluate('()=>hideScreen()');pg.locator('#show-screen').click()
 assert field.input_value()=='' and clear.is_hidden() and pg.evaluate('()=>draftClearUndo===null')
 assert not sends and pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 field.fill('One');assert field.bounding_box()['height']<=initial+2
 field.press('End');field.press('Enter');field.press('T')
 assert field.input_value()=='One\nT' and not sends
 field.dispatch_event('keydown',{'key':'Enter','ctrlKey':True,'isComposing':True});assert not sends
 field.dispatch_event('keydown',{'key':'Enter','ctrlKey':True,'repeat':True});assert not sends
 with pg.expect_request(lambda r:r.url.endswith('/send')):field.press('Control+Enter')
 pg.wait_for_function('()=>document.querySelector("#write").value===""')
 assert len(sends)==1 and sends[0]['text']=='One\nT'
 assert pg.locator('#composer-count').inner_text()=='0 / 4096'
 assert field.bounding_box()['height']<=initial+2
 field.fill('ab');field.evaluate('(f)=>f.setSelectionRange(1,1)');pg.locator('#emoji-open').click()
 assert pg.locator('#emoji-picker').is_visible() and pg.locator('#emoji-recent').is_hidden()
 pg.get_by_role('button',name='Улыбка',exact=True).click()
 assert field.input_value()=='a🙂b'
 pg.get_by_role('button',name='Сердце',exact=True).click()
 pg.locator('#emoji-close').click()
 assert field.input_value()=='a🙂❤️b' and field.evaluate('(f)=>f.selectionStart')==5
 assert field.evaluate('(f)=>document.activeElement===f') and len(sends)==1
 undo_insert=pg.locator('#draft-undo-insert');assert undo_insert.is_visible()
 undo_insert.click();assert field.input_value()=='a🙂b' and field.evaluate('(f)=>f.selectionStart')==3 and undo_insert.is_hidden()
 assert len(sends)==1

 pg.locator('#emoji-open').click()
 assert pg.locator('#emoji-recent-grid button').evaluate_all('(xs)=>xs.map(x=>x.dataset.recentEmoji)')==['❤️','🙂']
 pg.get_by_role('button',name='Недавний эмодзи: Улыбка').click()
 assert pg.locator('#emoji-recent-grid button').evaluate_all('(xs)=>xs.map(x=>x.dataset.recentEmoji)')==['🙂','❤️']
 assert pg.evaluate('()=>document.activeElement.dataset.recentEmoji')=='🙂'
 pg.locator('#emoji-close').click();assert field.input_value()=='a🙂🙂b' and len(sends)==1
 assert pg.evaluate('()=>!Object.keys(localStorage).some(k=>k.includes("emoji"))')
 # Local emoji search finds names without changing the draft; keyboard
 # insertion only on an explicit single-match Enter.
 field.fill('ab');field.evaluate('(f)=>f.setSelectionRange(1,1)');pg.locator('#emoji-open').click();eq=pg.locator('#emoji-query')
 eq.fill('не существует');assert pg.locator('#emoji-search-count').inner_text()=='Эмодзи не найдено.' and pg.locator('#emoji-recent').is_hidden()
 eq.fill('АРБУЗ');assert pg.locator('#emoji-grid button:visible').count()==1 and field.input_value()=='ab'
 eq.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.emoji')=='🍉'
 eq.focus();eq.press('Enter');assert field.input_value()=='a🍉b' and len(sends)==1
 pg.locator('#emoji-close').click();assert eq.input_value()==''
 field.fill('x'*4095);pg.locator('#emoji-open').click()
 pg.get_by_role('button',name='Улыбка',exact=True).click()
 assert field.input_value()=='x'*4095 and 'лимит' in pg.locator('#emoji-status').inner_text()
 pg.keyboard.press('Escape');assert not pg.locator('#emoji-picker').is_visible()
 field.fill('abc');field.evaluate('(f)=>f.setSelectionRange(0,3)');pg.locator('#emoji-open').click();pg.get_by_role('button',name='Улыбка',exact=True).click();pg.locator('#emoji-close').click()
 assert field.input_value()=='🙂' and len(sends)==1 and undo_insert.is_visible()
 pg.locator('#emoji-open').click();eq.fill('Кошка');pg.evaluate('()=>hideScreen()');assert not pg.locator('#emoji-picker').is_visible() and eq.input_value()=='';pg.locator('#show-screen').click()
 assert field.input_value()=='🙂' and len(sends)==1 and undo_insert.is_hidden()
 pg.locator('#emoji-open').click();pg.evaluate('()=>select("2")');assert not pg.locator('#emoji-picker').is_visible() and field.input_value()==''
 pg.evaluate('()=>select("1")');assert field.input_value()=='🙂' and len(sends)==1
 field.fill('x'*4096);assert pg.locator('#composer-count').inner_text()=='4096 / 4096'
 pg.evaluate('()=>{const f=document.querySelector("#write");f.value="x".repeat(4097);f.dispatchEvent(new Event("input"));}')
 assert pg.locator('#send').is_disabled()
 # Opt-in session-only Enter behavior. No automatic submission on settings toggle.
 field.fill('draft after settings');pg.evaluate('()=>back()')
 pg.locator('#list-options').click();pg.locator('#enter-send').check()
 assert len(sends)==1 and ' (1)' in pg.locator('#list-options').inner_text()
 pg.locator('#list-options').click()
 pg.locator('[data-peer="1"]').click();assert field.input_value()=='draft after settings'
 field.fill('Enter test');field.press('End');field.press('Shift+Enter');field.press('X')
 assert field.input_value()=='Enter test\nX' and len(sends)==1
 field.dispatch_event('keydown',{'key':'Enter','isComposing':True});field.dispatch_event('keydown',{'key':'Enter','keyCode':229});field.dispatch_event('keydown',{'key':'Enter','repeat':True})
 # Some IMEs omit isComposing on Enter. An active composition is still
 # not a send action, even when Ctrl is held or the form is submitted.
 field.dispatch_event('compositionstart',{'data':'テスト'})
 field.dispatch_event('keydown',{'key':'Enter','ctrlKey':True,'isComposing':False,'keyCode':13})
 field.dispatch_event('keydown',{'key':'Enter','isComposing':False,'keyCode':13})
 pg.evaluate('()=>el("composer").requestSubmit(el("send"))')
 assert len(sends)==1 and field.input_value()=='Enter test\nX'
 field.dispatch_event('compositionend',{'data':'テスト'})
 assert not pg.evaluate('()=>composerComposing')
 assert len(sends)==1
 assert pg.evaluate('()=>sendOnPlainEnter()')==(w>=641)
 if pg.evaluate('()=>sendOnPlainEnter()'):
  assert 'Shift+Enter' in pg.locator('#composer-shortcut').text_content()
  with pg.expect_request(lambda r:r.url.endswith('/send')):field.press('Enter')
  pg.wait_for_function('()=>document.querySelector("#write").value===""')
  assert len(sends)==2 and sends[-1]['text']=='Enter test\nX'
 else:
  field.press('End');field.press('Enter');assert field.input_value()=='Enter test\nX\n' and len(sends)==1
  with pg.expect_request(lambda r:r.url.endswith('/send')):field.press('Control+Enter')
  pg.wait_for_function('()=>document.querySelector("#write").value===""')
  assert len(sends)==2 and sends[-1]['text']=='Enter test\nX\n'
 field.press('Enter');assert len(sends)==2
 pg.evaluate('()=>reset()');assert not pg.locator('#enter-send').is_checked() and pg.evaluate('()=>recentEmoji.length===0')
 assert pg.locator('#composer-shortcut').text_content()=='Ctrl/⌘ + Enter — отправить'
 assert not errors,errors
 print(w,'composer grows/shrinks, count matches, Enter newline, explicit send and IME/repeat safeguards pass');b.close()
