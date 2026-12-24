"""Synthetic local message search, keyboard navigation and reset across dialogues."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'count':50,'excluded':set()}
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
 messages=[{'id':i,'text':(('Ключевое Слово ' if i in (3,25,50,51) else 'Synthetic message ')+str(i)+' '+('<script> ' if i==3 else '')+('long text '*12)+('👩🏽‍🚀'*250+' Cafe\u0301 ёЛка <script> before https://example.org/a after' if i==12 else '')),'out':i==51,'at':'2026-12-22T18:59:00Z' if i==3 else '2026-12-22T19:01:00Z' if i==50 else 'invalid' if i==11 else '2026-12-23T10:00:00Z',**({'sender':'101','sender_name':'Same name'} if i in (3,50) else {'sender':'202','sender_name':'Same name'} if i==25 else {'sender_name':'Same name'} if i==11 else {}),**({'media':{'image_id':'p1','label':'Photo'}} if i==3 else {})} for i in range(1,state['count']+1) if i not in state['excluded']]
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Test','unread':0},{'id':'2','title':'Second chat','preview':'Second','unread':0}]},'/api/dialogs/1/history':{'messages':messages,'older':True},'/api/dialogs/2/history':{'messages':[{'id':20,'text':'Second chat message','out':False,'at':'2026-12-23T10:00:00Z'}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,timezone_id="Asia/Yekaterinburg").new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('#messages [data-message-id]').last.wait_for()
 pg.locator('#find-message').click()
 pg.evaluate('()=>{const rail=el("timeline"),n=messageEntry("15");rail.scrollTop+=n.getBoundingClientRect().top-rail.getBoundingClientRect().top-9;}')

 pg.locator('#message-query').fill('КЛЮЧЕВОЕ слово')
 assert pg.locator('#message-search-count').inner_text().startswith('3 из 3')
 assert pg.locator('.message-match').count()==3
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='50'
 assert pg.locator('#jump-return').is_visible()
 origin=pg.evaluate('()=>({...returnJump})')
 assert origin['id'] not in ['3','25','50']
 pg.locator('#jump-return').click()
 assert pg.evaluate('(o)=>Math.abs(messageEntry(o.id).getBoundingClientRect().top-el("timeline").getBoundingClientRect().top-o.offset)<2',origin)
 assert pg.locator('#jump-return').is_hidden() and pg.evaluate('()=>returnJump===null')

 assert pg.locator('.message-search-hit').count()==1 and pg.locator('.message-search-hit').inner_text().lower()=='ключевое слово'
 pg.locator('#message-query').dispatch_event('keydown',{'key':'Enter','isComposing':True});assert pg.locator('.message-match-current').get_attribute('data-message-id')=='50'
 pg.locator('#message-prev').click()
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='25'
 assert pg.locator('[data-message-id="50"] .message-search-hit').count()==0 and pg.locator('[data-message-id="25"] .message-search-hit').count()==1
 pg.locator('#message-query').press('Enter')
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='3'
 assert pg.locator('#message-prev').is_disabled()
 pg.locator('#message-next').click()
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='25'
 state['count']=51;pg.evaluate('()=>fetchHistory("latest")')
 assert pg.locator('#message-search-count').inner_text().startswith('2 из 4')
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='25'
 pg.locator('#message-results-open').click()
 assert pg.locator('#message-results').is_visible()
 assert pg.locator('[data-search-result]').evaluate_all('(xs)=>xs.map(x=>x.dataset.searchResult)')==['51','50','25','3']
 assert pg.locator('[data-search-result="25"]').get_attribute('aria-current')=='true'
 assert pg.evaluate('()=>document.activeElement.dataset.searchResult')=='25'
 pg.keyboard.press('ArrowUp');assert pg.evaluate('()=>document.activeElement.dataset.searchResult')=='50'
 pg.keyboard.press('Home');assert pg.evaluate('()=>document.activeElement.dataset.searchResult')=='51'
 pg.keyboard.press('End');assert pg.evaluate('()=>document.activeElement.dataset.searchResult')=='3'
 pg.keyboard.press('ArrowDown');assert pg.evaluate('()=>document.activeElement.dataset.searchResult')=='3'
 assert pg.locator('#message-results').is_visible() and pg.locator('.message-match-current').get_attribute('data-message-id')=='25'

 assert '<script>' in pg.locator('[data-search-result="3"]').inner_text() and pg.locator('#message-results-list script').count()==0
 assert pg.locator('#message-results-list mark.message-search-hit').count()==4
 assert all(x.lower()=='ключевое слово' for x in pg.locator('#message-results-list mark.message-search-hit').all_inner_texts())
 pg.locator('[data-search-result="50"]').focus();pg.evaluate('()=>fetchHistory("latest")')
 assert pg.evaluate('()=>document.activeElement.dataset.searchResult')=='50'
 pg.keyboard.press('End');pg.keyboard.press('Enter');assert pg.locator('#message-results').is_hidden()
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='3'
 assert pg.evaluate('()=>document.activeElement.dataset.messageMenu')=='3'
 pg.keyboard.press('Shift+F10');assert pg.locator('#message-actions').is_visible()
 pg.keyboard.press('Escape');assert pg.locator('#message-actions').is_hidden()
 pg.locator('#message-query').fill('café елка')
 assert pg.locator('[data-message-id="12"] .message-text mark').inner_text()=='Cafe\u0301 ёЛка'
 pg.locator('#message-query').fill('before https://example.org/a after')
 assert ''.join(pg.locator('[data-message-id="12"] .message-text mark').all_text_contents())=='before https://example.org/a after'
 link=pg.locator('[data-message-id="12"] .message-link')
 assert link.get_attribute('href')=='https://example.org/a' and link.get_attribute('rel')=='noopener noreferrer'
 pg.locator('#message-query').fill('👩')
 assert pg.locator('[data-message-id="12"] .message-text mark').count()==250
 assert all(x=='👩🏽‍🚀' for x in pg.locator('[data-message-id="12"] .message-text mark').all_text_contents())
 pg.locator('#message-query').fill('café елка')
 assert link.inner_text()=='https://example.org/a'
 pg.locator('#message-results-open').click()
 result=pg.locator('[data-search-result="12"]')
 assert result.locator('mark').inner_text()=='Cafe\u0301 ёЛка'
 assert result.inner_text().find('…')>=0 and '<script>' in result.inner_text() and result.locator('script').count()==0
 pg.locator('#message-results-close').click();pg.locator('#message-query').fill('КЛЮЧЕВОЕ слово')
 pg.locator('#message-results-open').click();pg.evaluate('()=>hideScreen()');assert pg.evaluate('()=>returnJump===null');assert pg.locator('#message-results').is_hidden() and pg.locator('#message-results-list li').count()==0
 pg.locator('#show-screen').click()
 if w<=400:pg.locator('#message-filter-toggle').click()
 author=pg.locator('#message-author');assert author.is_visible()
 assert author.locator('option[value="id:101"]').inner_text()=='Same name · ID 101'
 assert author.locator('option[value="id:202"]').inner_text()=='Same name · ID 202'
 author.select_option('id:101');assert pg.locator('.message-match').evaluate_all('(xs)=>xs.map(n=>n.dataset.messageId)')==['3','50']
 pg.locator('#message-kind').select_option('photo');assert pg.locator('.message-match-current').get_attribute('data-message-id')=='3'
 pg.locator('#message-kind').select_option('all');pg.locator('#message-query').fill('')
 author.select_option('id:202');assert pg.locator('.message-match').evaluate_all('(xs)=>xs.map(n=>n.dataset.messageId)')==['25']
 author.select_option('self');assert pg.locator('.message-match-current').get_attribute('data-message-id')=='51'
 state['excluded'].add(51);pg.evaluate('async()=>{await historyTail;rows=rows.filter(m=>m.id!==51);renderMessages()}');assert author.input_value()=='self' and pg.locator('.message-match').count()==0
 assert 'нет в загруженной истории' in author.locator('option[value="self"]').inner_text()
 author.select_option('all')
 day=pg.locator('#message-date');assert day.is_visible()
 assert day.locator('option').evaluate_all('(xs)=>xs.map(x=>x.value)')==['all','2026-12-23','2026-12-22']
 day.select_option('2026-12-22');assert pg.locator('.message-match').evaluate_all('(xs)=>xs.map(n=>n.dataset.messageId)')==['3']
 pg.locator('#message-query').fill('ключевое');author.select_option('id:101');pg.locator('#message-kind').select_option('photo')
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='3'
 reset=pg.locator('#message-filter-reset');assert reset.is_visible() and reset.inner_text()=='Сбросить (3)'
 reset.click();assert pg.locator('#message-query').input_value()=='ключевое' and author.input_value()=='all' and day.input_value()=='all' and pg.locator('#message-kind').input_value()=='all'
 assert pg.locator('.message-match-current').get_attribute('data-message-id')=='3' and pg.locator('.message-match').evaluate_all('(xs)=>xs.map(n=>n.dataset.messageId)')==['3','25','50']
 assert reset.is_hidden() and pg.evaluate('()=>document.activeElement.id')=='message-query'
 day.select_option('2026-12-22');author.select_option('id:101');pg.locator('#message-kind').select_option('photo')
 day.select_option('2026-12-23');assert pg.locator('.message-match').count()==0
 pg.locator('#message-kind').select_option('all');assert pg.locator('.message-match-current').get_attribute('data-message-id')=='50'
 day.select_option('2026-12-22');state['excluded'].add(3);pg.evaluate('async()=>{await historyTail;rows=rows.filter(m=>m.id!==3);renderMessages()}')
 assert day.input_value()=='2026-12-22' and pg.locator('.message-match').count()==0 and 'нет в выборке' in day.locator('option[value="2026-12-22"]').inner_text()
 day.select_option('all');author.select_option('all')
 pg.locator('#message-query').fill('does-not-match')
 assert pg.locator('.message-match').count()==0 and pg.locator('.message-search-hit').count()==0
 assert 'не найдено' in pg.locator('#message-search-count').inner_text() and pg.locator('#message-results-open').is_disabled()
 pg.locator('#message-query').press('Escape');assert pg.locator('#message-search').is_hidden()
 pg.locator('#find-message').click();pg.locator('#message-query').fill('ключевое')
 if w<500:pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click()
 pg.get_by_text('Second chat message').wait_for()
 assert pg.locator('#message-search').is_hidden() and pg.locator('#jump-return').is_hidden() and reset.is_hidden()
 assert pg.locator('#message-query').input_value()=='' and pg.locator('#message-author').is_hidden() and pg.locator('#message-author option').count()==1 and pg.locator('#message-date').is_hidden() and pg.locator('#message-date option').count()==1
 assert not errs,errs;print(w,'local message search, match selection, new history and chat reset OK');b.close()
