"""Local calendar labels, invalid timestamp, and paging with same-day boundary."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3])
def msg(i,t,who=None,out=False,name='Same Name'):
 result={'id':i,'text':f'Message {i}','out':out,'at':t,'sender':who,'sender_name':name}
 if i==1:result['text']='Ок'
 if i==5:result['media']={'label':'file.pdf','download':False}
 if i==7:result['text']='Line 1\nLine 2'
 if i==8:result['text']='https://example.test/'+('long-path-'*40)
 return result
def mock(route):
 u=urlparse(route.request.url);path=u.path
 if u.hostname=='max-test.local':
  if path=='/api-origin.json':return route.fulfill(status=200,body=json.dumps({'apiOrigin':'https://first.trycloudflare.com'}),content_type='application/json')
  f=root/path.lstrip('/');return route.fulfill(status=200,body=f.read_bytes(),content_type={'html':'text/html','js':'application/javascript','css':'text/css'}[f.suffix[1:]])
 if u.hostname!='first.trycloudflare.com':return route.abort()
 headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'authorization,content-type','Access-Control-Allow-Methods':'GET, POST, OPTIONS'}
 if route.request.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'synthetic'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test','preview':'Text','unread':1},{'id':'-5','title':'Group','preview':'Text','unread':0}]},'/api/telegram/notifications':{'available':False,'enabled':False}}
 if path.endswith('/history'):
  data={'messages':[msg(1,'2026-12-23T10:00:00Z','1'),msg(2,'2026-12-23T10:00:30Z','1'),msg(3,'2026-12-23T10:01:00Z','2'),msg(4,'2026-12-23T10:01:30Z',None),msg(5,'2026-12-23T10:02:00Z',None),msg(6,'2026-12-23T10:03:00Z',out=True),msg(7,'2026-12-23T10:03:30Z',out=True),msg(8,'2026-12-23T10:08:00Z',out=True),msg(9,'2026-12-23T10:09:00Z','3'),msg(10,'2026-12-23T10:09:30Z','3')],'older':False}
 else:data=values.get(path,{})
 return route.fulfill(status=200,body=json.dumps(data),headers=headers,content_type='application/json')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,timezone_id='Asia/Yekaterinburg').new_page()
 pg.route('**/*',mock);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto('http://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('[data-message-id="10"]').wait_for()
 grouped=pg.locator('.group-next').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.messageId)')
 assert grouped==['2','7'],grouped
 assert pg.locator('.group-before').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.messageId)')==['1','6']
 assert pg.locator('[data-message-id="2"] .message-meta .sr-only').text_content()=='Same Name · '
 assert pg.locator('[data-message-id="3"] .message-sender').inner_text()=='Same Name'
 assert pg.locator('[data-message-id="1"] .message-sender').count()==0
 assert pg.locator('[data-message-id="1"] .message-meta .sr-only').text_content()=='Same Name · '
 assert pg.locator('[data-message-id="3"] .message-sender').get_attribute('class')!=pg.locator('[data-message-id="9"] .message-sender').get_attribute('class')
 assert pg.locator('[data-message-id="4"] .message-sender').get_attribute('class')=='message-sender'
 assert pg.locator('[data-message-id="5"] .message-sender').get_attribute('class')=='message-sender'
 assert pg.locator('[data-message-id="6"] .message-sender').count()==0
 a=pg.locator('[data-message-id="1"]');text=a.locator('.message-text').bounding_box();meta=a.locator('.message-meta').bounding_box()
 assert text['y']<meta['y']+meta['height'] and meta['y']<text['y']+text['height'] and text['x']+text['width']<=meta['x']+1,(text,meta)
 assert a.bounding_box()['height']<=46,a.bounding_box()
 assert pg.locator('[data-message-id="5"].inline-meta,[data-message-id="7"].inline-meta').count()==0
 assert pg.locator('[data-message-id="8"] .message-link').is_visible()
 assert pg.evaluate("""()=>[...document.querySelectorAll("#messages li.inline-meta")].every(n=>{const r=n.getBoundingClientRect();return [...n.children].every(c=>{const x=c.getBoundingClientRect();return x.left>=r.left-1&&x.right<=r.right+1})})""")
 pg.evaluate('()=>setSelection(true)');assert pg.locator('[data-select-message="1"]').is_visible()
 pg.evaluate('()=>setSelection(false)')
 assert pg.locator('.unread-divider').count()==1
 assert pg.locator('[data-message-id]').count()==10 and pg.locator('[data-message-menu]').count()==10
 assert pg.locator('[data-message-id="1"]').evaluate('(n)=>getComputedStyle(n).marginBottom')=='2px'
 clock=pg.locator('[data-message-id="1"] .message-clock');assert clock.get_attribute('datetime')=='2026-12-23T10:00:00.000Z'
 assert '2026' in clock.get_attribute('title') and clock.inner_text()=='15:00'
 assert pg.locator('[data-message-id="1"]').evaluate('(n)=>getComputedStyle(n,"::after").content')=='none'
 assert pg.locator('[data-message-id="2"]').evaluate('(n)=>getComputedStyle(n,"::after").content')=='""'
 assert pg.locator('[data-message-id="7"]').evaluate('(n)=>getComputedStyle(n,"::after").right')=='-6px'
 for theme in ['light','dark']:
  pg.evaluate('(t)=>document.documentElement.dataset.theme=t',theme)
  assert pg.locator('[data-message-id="1"]').evaluate('(n)=>getComputedStyle(n).backgroundColor')==('rgb(255, 255, 255)' if theme=='light' else 'rgb(32, 54, 64)')
  assert pg.locator('[data-message-id="7"]').evaluate('(n)=>getComputedStyle(n).backgroundColor===getComputedStyle(n,"::after").backgroundColor')
  assert pg.evaluate('()=>el("timeline").scrollWidth<=el("timeline").clientWidth')
 pg.evaluate('()=>delete document.documentElement.dataset.theme')
 pg.evaluate('()=>select("-5")');pg.locator('[data-message-id="10"]').wait_for()
 assert pg.locator('[data-message-id="1"] .message-sender').inner_text()=='Same Name'
 assert pg.locator('[data-message-id="2"] .message-sender').count()==0
 assert pg.locator('[data-message-id="1"] .message-sender').evaluate('(n)=>n.nextElementSibling.classList.contains("message-text")')
 sender=pg.locator('[data-message-id="1"] [data-search-author-message]')
 assert sender.count()==1 and pg.locator('[data-message-id="4"] [data-search-author-message]').count()==0
 sender.click();assert pg.locator('#message-search').is_visible() and pg.locator('#message-author').input_value()=='id:1'
 assert pg.locator('.message-match').evaluate_all('(xs)=>xs.map(x=>x.dataset.messageId)')==['1','2']
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='1'
 pg.locator('#message-query').fill('Message')
 pg.locator('[data-message-id="9"] [data-search-author-message]').click()
 assert pg.locator('#message-author').input_value()=='id:3' and pg.locator('#message-query').input_value()=='Message'
 assert pg.locator('.message-match').evaluate_all('(xs)=>xs.map(x=>x.dataset.messageId)')==['9','10']
 pg.locator('#message-close').click();pg.locator('[data-message-menu="2"]').click();pg.locator('[data-message-action="author"]').click()
 assert pg.locator('#message-author').input_value()=='id:1' and pg.locator('.message-match').count()==2
 pg.locator('#message-close').click()

 assert pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors
 print(w,'identity-safe visual groups, unread boundary, preserved attribution and copy controls pass');b.close()
