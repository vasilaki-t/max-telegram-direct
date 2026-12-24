"""Synthetic API only: confirm cross-dialog drafts and retry request IDs."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'fail':False};sends=[]
def mock(route):
 url=urlparse(route.request.url);path=url.path
 if url.netloc=='max-test.local':
  if path=='/api-origin.json':body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'});ctype='application/json'
  else:
   f=root/path.lstrip('/');body=f.read_bytes();ctype={'html':'text/html','js':'application/javascript','css':'text/css'}.get(f.suffix[1:],'text/plain')
  return route.fulfill(status=200,body=body,content_type=ctype)
 if url.hostname!='first.trycloudflare.com':return route.abort()
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, POST, OPTIONS','Access-Control-Allow-Headers':'authorization,content-type'})
 headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'}
 if path.endswith('/send'):
  data=route.request.post_data_json;sends.append((path,data))
  return route.fulfill(status=503 if state['fail'] else 200,headers=headers,body='{"detail":"Synthetic timeout"}' if state['fail'] else '{}')
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-test-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Chat A','preview':'A','unread':0},{'id':'2','title':'Chat B','preview':'B','unread':0}]},'/api/dialogs/1/history':{'messages':[],'older':False},'/api/dialogs/2/history':{'messages':[],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
def open_chat(pg,id):
 if w<500 and pg.locator('#back').is_visible() and pg.locator('#workspace').evaluate("(e)=>e.classList.contains('show-chat')"):pg.locator('#back').click()
 pg.locator(f'[data-peer="{id}"]').click()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').wait_for();open_chat(pg,'1')
 assert pg.locator('#send').is_disabled()
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).endsWith('/api/dialogs/1/send')?new Promise(resolve=>{window.releaseSend=()=>{window.fetch=original;resolve(new Response("{}",{headers:{"Content-Type":"application/json"}}));};}):original(url,opts);}''')
 pg.locator('#write').fill('first');pg.locator('#send').click();assert pg.locator('#send-status').is_visible()
 pg.locator('#write').fill('newer draft');pg.locator('#write').evaluate('(f)=>f.setSelectionRange(1,5,"backward")')
 open_chat(pg,'2');pg.locator('#write').fill('second draft');pg.locator('#write').evaluate('(f)=>f.setSelectionRange(2,2)')
 pg.evaluate('()=>releaseSend()');pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='second draft'
 open_chat(pg,'1');assert pg.locator('#write').input_value()=='newer draft' and pg.locator('#write').evaluate('(f)=>[f.selectionStart,f.selectionEnd,f.selectionDirection]')==[1,5,'backward']
 assert pg.evaluate('()=>document.activeElement.id!=="write"')
 open_chat(pg,'2');assert pg.locator('#write').evaluate('(f)=>[f.selectionStart,f.selectionEnd]')==[2,2]
 open_chat(pg,'1');assert pg.locator('#write').evaluate('(f)=>[f.selectionStart,f.selectionEnd]')==[1,5]
 # A real user's subsequent focus/selection takes priority over any
 # deferred native-engine selection repair, never reopen the keyboard.
 pg.locator('#write').focus();pg.locator('#write').evaluate('(f)=>f.setSelectionRange(3,3)')
 pg.evaluate('()=>el("write").dispatchEvent(new Event("selectionchange",{bubbles:true}))')
 assert pg.locator('#write').evaluate('(f)=>[f.selectionStart,f.selectionEnd]')==[3,3] and pg.evaluate('()=>draftRestoreGuard===null')
 pg.locator('#write').fill('retry me');state['fail']=True;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='retry me';assert pg.locator('#send-status').is_visible()
 state['fail']=False;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='' and pg.locator('#send').is_disabled() and pg.evaluate('()=>!draftPositions.has("1")')
 assert len(sends)==2 and sends[0][1]['request_id']==sends[1][1]['request_id'],sends
 # Explicit retry of the old request works without replacing a newer draft.
 pg.locator('#write').fill('Old message <script>\n'+ 'long '*30);state['fail']=True;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 old=sends[-1][1];pg.locator('#write').fill('Keep newer draft')
 retry=pg.locator('#retry-pending-send');assert retry.is_visible() and 'Old message' in retry.inner_text()
 assert len(sends)==3
 review=pg.locator('#review-pending-send');review.click()
 assert pg.locator('#pending-review').is_visible() and pg.locator('#pending-review-text').text_content()==old['text'] and pg.locator('#pending-review-text script').count()==0
 assert len(sends)==3 and pg.locator('#write').input_value()=='Keep newer draft'
 pg.keyboard.press('Escape');assert pg.locator('#pending-review').is_hidden() and pg.locator('#pending-review-text').text_content()==''
 review.click();pg.evaluate('()=>hideScreen()');assert pg.locator('#pending-review').is_hidden() and pg.locator('#pending-review-text').text_content()=='' and len(sends)==3
 pg.locator('#show-screen').click()
 # A failed request remains discoverable from the chat list, without exposing
 # its content as a preview or claiming the server definitely did not accept it.
 if w<500:pg.locator('#back').click()
 failed_filter=pg.locator('[data-filter="failed"]');assert failed_filter.is_visible()
 assert pg.locator('[data-peer="1"] .pending-indicator').inner_text()=='Отправка не подтверждена'
 assert 'Old message' not in pg.locator('[data-peer="1"]').inner_text()
 failed_filter.click();assert pg.locator('[data-peer="2"]').count()==0 and pg.locator('[data-peer="1"]').is_visible()
 pg.locator('[data-filter="all"]').click()

 open_chat(pg,'2');assert retry.is_hidden() and pg.locator('#write').input_value()=='second draft'
 open_chat(pg,'1');assert retry.is_visible()
 retry.click();pg.wait_for_function('()=>!busy');assert pg.locator('#write').input_value()=='Keep newer draft'
 assert sends[-1][1]==old and len(sends)==4
 state['fail']=False;review.click();pg.locator('#pending-review-retry').click();pg.wait_for_function('()=>!busy');assert pg.locator('#pending-review-text').text_content()==''
 assert sends[-1][1]==old and len(sends)==5 and retry.is_hidden()
 assert failed_filter.is_hidden() and pg.locator('[data-peer="1"] .pending-indicator').count()==0
 assert pg.locator('#write').input_value()=='Keep newer draft' and not pg.locator('#send').is_disabled()
 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert len(sends)==6 and sends[-1][1]['text']=='Keep newer draft' and sends[-1][1]['request_id']!=old['request_id']
 # Even if the user edits the new draft to identical text during an
 # in-flight explicit retry, that independently typed draft is untouched.
 pg.locator('#write').fill('Same later');state['fail']=True;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 pg.locator('#write').fill('Another draft')
 pg.evaluate('''()=>{const original=window.fetch;window.fetch=(url,opts)=>String(url).endsWith('/api/dialogs/1/send')?new Promise(resolve=>{window.releaseRetry=()=>{window.fetch=original;resolve(new Response("{}",{headers:{"Content-Type":"application/json"}}));};}):original(url,opts);}''')
 retry.click();pg.wait_for_function('()=>busy&&typeof releaseRetry==="function"')
 pg.locator('#write').fill('Same later');pg.evaluate('()=>releaseRetry()');pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='Same later' and retry.is_hidden()
 # Distinct ambiguous sends remain independently retryable, even when a
 # later message succeeds. The original UUID survives each new request.
 state['fail']=True;pg.locator('#write').fill('Queued old');pg.locator('#send').click();pg.wait_for_function('()=>!busy');queued=sends[-1][1]
 pg.locator('#write').fill('Queued new');pg.locator('#send').click();pg.wait_for_function('()=>!busy');new=sends[-1][1]
 assert queued['request_id']!=new['request_id'] and 'Ещё неподтверждённых: 1' in pg.locator('#send-status').inner_text()
 pg.locator('#write').fill('Successful newer');state['fail']=False;pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert pg.locator('#write').input_value()=='' and 'Queued old' in retry.inner_text()
 pg.locator('#write').fill('Current draft');before=len(sends);review.click()
 assert pg.locator('#pending-review-count').inner_text()=='1 из 2' and pg.locator('#pending-review-text').text_content()=='Queued old'
 pg.locator('#pending-review-next').click();assert pg.locator('#pending-review-count').inner_text()=='2 из 2' and pg.locator('#pending-review-text').text_content()=='Queued new'
 pg.locator('#pending-review-prev').click();assert pg.locator('#pending-review-text').text_content()=='Queued old'
 pg.locator('#pending-review-next').click();assert len(sends)==before
 pg.locator('#pending-review-retry').click();pg.wait_for_function('()=>!busy')
 assert sends[-1][1]==new and 'Queued old' in retry.inner_text() and pg.locator('#write').input_value()=='Current draft'
 retry.click();pg.wait_for_function('()=>!busy');assert sends[-1][1]==queued and retry.is_hidden() and pg.locator('#write').input_value()=='Current draft'
 assert pg.evaluate('()=>!pendingOlder.size && !pending.size')
 state['fail']=True;pg.locator('#write').fill('Keep same draft');pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 assert retry.is_hidden() and review.is_visible()
 before=len(sends);review.click();pg.once('dialog',lambda d:d.accept());pg.locator('#pending-review-dismiss').click()
 assert pg.locator('#pending-review').is_hidden() and len(sends)==before and pg.locator('#write').input_value()=='Keep same draft'
 assert pg.evaluate('()=>!pending.has("1")') and not pg.locator('#send').is_disabled()
 state['fail']=True
 for i in range(8):
  pg.locator('#write').fill('Unconfirmed '+str(i));pg.locator('#send').click();pg.wait_for_function('()=>!busy')
 before=len(sends);pg.locator('#write').fill('Ninth new draft')
 assert pg.locator('#send').is_disabled() and 'лимит 8' in pg.locator('#send-status').inner_text()
 pg.evaluate('()=>sendComposerText()');assert len(sends)==before
 review.click();pg.locator('#pending-review-next').click()
 chosen=pg.locator('#pending-review-text').text_content();assert chosen=='Unconfirmed 0'
 dismiss=pg.locator('#pending-review-dismiss')
 pg.once('dialog',lambda d:d.dismiss());dismiss.click()
 assert pg.locator('#pending-review-count').inner_text()=='2 из 8' and len(sends)==before
 pg.once('dialog',lambda d:d.accept());dismiss.click()
 assert pg.locator('#pending-review-count').inner_text()=='1 из 7' and len(sends)==before
 assert pg.evaluate('()=>!reviewPendingList().some(x=>x.text==="Unconfirmed 0")') and pg.locator('#write').input_value()=='Ninth new draft'
 pg.locator('#pending-review-close').click();assert not pg.locator('#send').is_disabled()
 state['fail']=False;retry.click();pg.wait_for_function('()=>!busy')
 assert not pg.locator('#send').is_disabled() and pg.locator('#write').input_value()=='Ninth new draft'
 pg.evaluate('()=>reset()');assert pg.evaluate('()=>!pendingOlder.size && !pending.size && !draftPositions.size')
 assert not errors,errors;print(w,'newer drafts preserved across two chats; retry uses same request ID; empty send disabled');b.close()
