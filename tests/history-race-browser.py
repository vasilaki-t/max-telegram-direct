"""Synthetic concurrency checks: ordered history refresh and cancellation on chat switch."""
import json,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];w,h=map(int,sys.argv[1:3]);state={'count':50}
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
 messages=[{'id':i,'text':f'Synthetic message {i} '+('long text '*12),'out':False,'at':'2026-12-23T10:00:00Z'} for i in range(1,state['count']+1)]
 values={'/api/mode':{'demo':False},'/api/auth':{'access':'fake-token'},'/api/telegram/status':{'phase':'linked'},'/api/dialogs':{'dialogs':[{'id':'1','title':'Test chat','preview':'Test','unread':0},{'id':'2','title':'Second chat','preview':'Second','unread':0}]},'/api/dialogs/1/history':{'messages':messages,'older':True},'/api/dialogs/2/history':{'messages':[{'id':20,'text':'Second chat message','out':False,'at':'2026-12-23T10:00:00Z'}],'older':False},'/api/telegram/notifications':{'enabled':False,'available':False}}
 route.fulfill(status=200,headers=headers,body=json.dumps(values.get(path,{})))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',args=['--no-sandbox','--disable-gpu','--no-zygote','--single-process'])
 pg=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',mock)
 pg.goto('https://max-test.local/index.html#WebAppData=synthetic-launch');pg.locator('[data-peer="1"]').click();pg.locator('#messages [data-message-id]').last.wait_for()
 pg.evaluate("""()=>{window.realFetch=window.fetch;window.waiting=[];window.calls=0;
 window.fetch=(url,opts)=>String(url).includes('/dialogs/1/history')?new Promise((resolve,reject)=>{
   window.calls++;const abort=()=>reject(new DOMException('Aborted','AbortError'));
   opts.signal.addEventListener('abort',abort,{once:true});
   window.waiting.push({resolve:(data)=>{opts.signal.removeEventListener('abort',abort);resolve(new Response(JSON.stringify(data),{status:200,headers:{'Content-Type':'application/json'}}));},signal:opts.signal});
 }):window.realFetch(url,opts);
 window.historyResult1=fetchHistory('latest');window.historyResult2=fetchHistory('latest');
 }""")
 pg.wait_for_function('()=>calls===1')
 pg.evaluate("""()=>waiting[0].resolve({messages:[{id:51,text:'First ordered refresh',at:'2026-12-23T11:00:00Z'}],older:true})""")
 pg.wait_for_function('()=>calls===2')
 pg.evaluate("""()=>waiting[1].resolve({messages:[{id:51,text:'Second ordered refresh',at:'2026-12-23T11:00:00Z'}],older:true})""")
 pg.evaluate('()=>Promise.all([historyResult1,historyResult2])')
 assert pg.locator('#messages').inner_text().find('Second ordered refresh')>=0
 assert 'First ordered refresh' not in pg.locator('#messages').inner_text()
 pg.evaluate('()=>{window.capHistory=fetchHistory("latest")}')
 pg.wait_for_function('()=>calls===3')
 pg.evaluate("""()=>waiting[2].resolve({messages:Array.from({length:240},(_,i)=>({id:100+i,text:'Page '+i,at:'2026-12-23T11:00:00Z'})),older:true})""")
 pg.evaluate('()=>capHistory')
 assert pg.locator('#messages [data-message-id]').count()==240
 assert pg.locator('#older').is_visible()
 assert pg.locator('#history-limit').is_hidden()
 pg.evaluate('()=>{window.cancelledHistory=fetchHistory("latest");window.queuedHistory=fetchHistory("latest")}')
 pg.wait_for_function('()=>calls===4')
 if w<500: pg.locator('#back').click()
 pg.locator('[data-peer="2"]').click()
 pg.get_by_text('Second chat message').wait_for()
 pg.evaluate('()=>Promise.all([cancelledHistory,queuedHistory])')
 assert pg.evaluate('()=>waiting[3].signal.aborted && calls===4')
 assert pg.locator('#banner').is_hidden()
 assert not errs,errs
 print(w,'history serialized; switching chat aborts in-flight request, skips queued stale requests');b.close()
