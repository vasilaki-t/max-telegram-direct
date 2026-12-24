"use strict";
const el=(id)=>document.getElementById(id);
const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
let emojiSession=null;
let access="", demo=false, peer="", rows=[], older=false, dialogs=[], phase="", busy=false, booted=false;
let standaloneEnabled=false,browserMode=false,browserSession=false,browserBackPending=false;
let browserNotifyEnabled=false,browserNotifyBusy=false,browserUnreadBaseline=null,browserNotice=null;
let qrIdentity="",qrExpires=0,qrClockTimer=0;
let uiTheme="auto",textSize="normal";
let apiOrigin=location.origin, accessOrigin="", sessionEpoch=0, booting=false;
let draftRestoreGuard=null,readingResume=null,readingResumeTask=null,composerComposing=false,loginStateRev=0,unreadLoad=null,mediaPage=null,mediaBulkCopy=null,draftClearUndo=null,datePage=null,privacyEpoch=0,returnJump=null,downloadRetry=null,draftInsertUndo=null;
let chatSeq=0,lastList=0,lastPref=0,blockedUntil=0,bg=false,notifying=false;
let unreadWhileBrowsing=0,dialogRenderKey="",dialogViewKey="",roomAvatarKey="";
let historyTail=Promise.resolve(),historyController=null,historyState="idle",historyWindow=false,returningLatest=false,loadingLater=false,historyForward=[];
const messageBookmarks=new Map();let bookmarkSession=null,bookmarkRenderKey="",bookmarkPage=null;
let messageResultSession=null,messageResultKey="",authorOptionsKey="",dateOptionsKey="";
let messageMatches=[],messageMatch=null,lastRenderedDay="",renderedUnreadCount=0,searchScan=null,searchScanResult="";
let dialogFilter="all";
let selectionMode=false,selectionEpoch=0,selectionBusy=false,selectionAnchor=null,rangeArmed=false;const selectedMessages=new Set();
let lastSync=0,syncProblem=false,syncManual=false;
const playbackPositions=new Map(),mediaRateChoices=["0.5","0.75","1","1.25","1.5","1.75","2","2.5"];let playbackResume=null,mediaRates={audio:1,video:1};
let textBlob=null,textFilename="";
let mediaOriginal=null,mediaFilename="";
let photoPinch=null,photoSwipe=null,photoPan=null,photoTap=null,photoTouchZoomAt=0,photoRotation=0,viewerKey=null,downloadTask=null,audioUrl="",audioMid="",textMid="",textValue="",textHits=[],textIndex=-1,textViewerEpoch=0,mediaFilter="all",mediaRenderKey="",mediaCopyEpoch=0,photoCatalogReturn=null,audioCatalogReturn=null,textCatalogReturn=null;
const fileLimit=20*1024*1024;
const drafts=new Map(), draftPositions=new Map(), pending=new Map(), pendingOlder=new Map(), favorites=new Set(), readingPositions=new Map();
const pictureCache=new Map(), pictureJobs=new Map(), pictureSizes=new Map();
const previewLimit=2*1024*1024,previewCacheLimit=24*1024*1024;let pictureBytes=0;
let pictureWorker=false,pictureEpoch=0,pictureController=null,pictureRetry=0,pictureBlockedUntil=0;
const dateFormat=new Intl.DateTimeFormat("ru-RU",{hour:"2-digit",minute:"2-digit"});
const mediaMonthFormat=new Intl.DateTimeFormat("ru-RU",{month:"long",year:"numeric"});
const dayFormat=new Intl.DateTimeFormat("ru-RU",{day:"numeric",month:"long",year:"numeric"});
const dialogDateFormat=new Intl.DateTimeFormat("ru-RU",{day:"2-digit",month:"2-digit"});
const dialogYearFormat=new Intl.DateTimeFormat("ru-RU",{day:"2-digit",month:"2-digit",year:"2-digit"});
const dialogWeekdayFormat=new Intl.DateTimeFormat("ru-RU",{weekday:"short"});
function dialogStamp(date,now){
  if(!localDay(date))return "";
  if(localDay(date)===localDay(now))return dateFormat.format(date);
  const week=new Date(now.getFullYear(),now.getMonth(),now.getDate()-6);
  if(date>=week&&date<now)return dialogWeekdayFormat.format(date);
  return date.getFullYear()===now.getFullYear()?dialogDateFormat.format(date):dialogYearFormat.format(date);
}
function localDay(d){
  return d&&!Number.isNaN(d.getTime())?[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-"):"";
}
function calendarLabel(d,now){
  if(localDay(d)===localDay(now))return "Сегодня";
  const yesterday=new Date(now.getFullYear(),now.getMonth(),now.getDate()-1);
  return localDay(d)===localDay(yesterday)?"Вчера":dayFormat.format(d);
}
const show=(id,on)=>{el(id).hidden=!on;};
const themeMedia=window.matchMedia?.("(prefers-color-scheme: dark)");
function applyTheme(next,save=false){
  uiTheme=["auto","light","dark"].includes(next)?next:"auto";
  if(uiTheme==="auto")delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme=uiTheme;
  const dark=uiTheme==="dark"||(uiTheme==="auto"&&themeMedia?.matches);
  const label={auto:"системная",light:"светлая",dark:"тёмная"}[uiTheme];
  const button=el("theme-toggle");
  button.textContent={auto:"◐",light:"☀",dark:"☾"}[uiTheme];
  button.title="Тема: "+label+". Нажмите для переключения";
  button.setAttribute("aria-label",button.title);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content",dark?"#182832":"#0a6297");
  if(save)try{localStorage.setItem("max-ui-theme",uiTheme);}catch{}
}
function setupTheme(){
  let saved="auto";try{saved=localStorage.getItem("max-ui-theme")||"auto";}catch{}
  applyTheme(saved);
  el("theme-toggle").addEventListener("click",()=>applyTheme({auto:"light",light:"dark",dark:"auto"}[uiTheme],true));
  themeMedia?.addEventListener?.("change",()=>{if(uiTheme==="auto")applyTheme("auto");});
}
function applyTextSize(next,save=false){
  const rail=el("timeline"),bottom=!!peer&&nearLatest();
  const top=rail.getBoundingClientRect().top;
  const anchor=peer&&!bottom?[...el("messages").children].find(n=>n.getBoundingClientRect().bottom>top):null;
  const offset=anchor?anchor.getBoundingClientRect().top-top:0;
  textSize=["normal","large","larger"].includes(next)?next:"normal";
  if(textSize==="normal")delete document.documentElement.dataset.textSize;
  else document.documentElement.dataset.textSize=textSize;
  const button=el("text-size"),label={normal:"обычный",large:"крупный",larger:"очень крупный"}[textSize];
  button.textContent={normal:"Аа",large:"А+",larger:"А++"}[textSize];
  button.title="Размер текста: "+label+". Нажмите для переключения";
  button.setAttribute("aria-label",button.title);
  sizeComposer();
  if(bottom)rail.scrollTop=rail.scrollHeight;
  else if(anchor)rail.scrollTop+=anchor.getBoundingClientRect().top-rail.getBoundingClientRect().top-offset;
  if(save)try{localStorage.setItem("max-ui-text-size",textSize);}catch{}
}
function setupTextSize(){
  let saved="normal";try{saved=localStorage.getItem("max-ui-text-size")||"normal";}catch{}
  applyTextSize(saved);
  el("text-size").addEventListener("click",()=>applyTextSize({normal:"large",large:"larger",larger:"normal"}[textSize],true));
}
function notice(text=""){el("banner-text").textContent=text;show("banner",!!text);}
function apiUrl(path){return apiOrigin+"/api/"+path;}
function apiCredentials(){return apiOrigin===location.origin?"same-origin":"omit";}
function staleRequest(){const e=new Error("Запрос относится к закрытому сеансу.");e.stale=true;return e;}
function checkSession(epoch,origin){if(epoch!==sessionEpoch||origin!==apiOrigin)throw staleRequest();}
function malformedData(){return new Error("Сервер вернул неожиданные данные. Попробуйте обновить позже.");}
function record(value){return value!==null&&typeof value==="object"&&!Array.isArray(value);}
function optionalText(value){if(value==null)return "";if(typeof value!=="string")throw malformedData();return value;}
function optionalIdentifier(value,cacheOnly=false){
  if(value==null||value==="")return null;
  if(typeof value==="string"||Number.isSafeInteger(value)||(cacheOnly&&typeof value==="number"&&Number.isFinite(value)))return String(value);
  throw malformedData();
}
function checkedDialogs(data){
  if(!Array.isArray(data.dialogs)||data.dialogs.length>2000)throw malformedData();
  const ids=new Set();
  return data.dialogs.map(d=>{
    if(!record(d))throw malformedData();
    const id=optionalIdentifier(d.id);
    if(!id||! /^-?[0-9]{1,20}$/.test(id)||ids.has(id))throw malformedData();
    ids.add(id);
    if(d.unread!=null&&(!Number.isSafeInteger(d.unread)||d.unread<0))throw malformedData();
    return {...d,id,title:optionalText(d.title)||"Чат Telegram",preview:optionalText(d.preview),unread:d.unread??0,at:typeof d.at==="string"?d.at:"",avatar_id:optionalIdentifier(d.avatar_id,true)};
  });
}
function checkedHistory(data){
  if(!Array.isArray(data.messages)||data.messages.length>2000||typeof data.older!=="boolean")throw malformedData();
  const ids=new Set();
  const messages=data.messages.map(m=>{
    if(!record(m))throw malformedData();
    const id=typeof m.id==="string"&&/^[0-9]+$/.test(m.id)?Number(m.id):m.id;
    if(!Number.isSafeInteger(id)||id<=0||ids.has(id))throw malformedData();
    ids.add(id);
    if(m.out!=null&&typeof m.out!=="boolean")throw malformedData();
    let media=null;
    if(m.media!=null){
      if(!record(m.media))throw malformedData();
      if(m.media.download!=null&&typeof m.media.download!=="boolean")throw malformedData();
      media={...m.media,label:optionalText(m.media.label),download:m.media.download===true,image_id:optionalIdentifier(m.media.image_id,true)};
    }
    const sender=(typeof m.sender==="string"||Number.isSafeInteger(m.sender))&&/^-?[0-9]{1,20}$/.test(String(m.sender))?String(m.sender):"";
    return {...m,id,text:optionalText(m.text),out:m.out===true,at:optionalText(m.at),sender,sender_name:optionalText(m.sender_name),media};
  });
  messages.sort((a,b)=>a.id-b.id);
  return {messages,older:data.older};
}
function clearLinkedData(){
  // Keep the verified web entry session, but invalidate every in-flight chat
  // request and erase data from a disconnected Telegram account.
  sessionEpoch++;stopBrowserNotifications();busy=false;bg=false;notifying=false;lastPref=0;lastList=0;blockedUntil=0;
  lastSync=0;syncProblem=false;syncManual=false;
  reset();
}
function invalidateAuth(){
  access="";accessOrigin="";booted=false;phase="idle";
  clearLinkedData();gate({phase:"idle"});
}
function launchData(){
  const bridge=globalThis.WebApp?.initData;
  if(typeof bridge==="string"&&bridge)return bridge;
  function fromHash(hash){
    const values=new URLSearchParams(hash.replace(/^#/,"")).getAll("WebAppData");
    return values.length===1?values[0]:"";
  }
  const current=fromHash(location.hash);
  if(current)return current;
  try{
    const navigation=performance.getEntriesByType("navigation")[0];
    return navigation?fromHash(new URL(navigation.name).hash):"";
  }catch{return "";}
}
function paintClientMode(mode){
  const labels={browser:["Telegram","В браузере · приватный клиент"],max:["Telegram в MAX","Ваши чаты · приватный клиент"],demo:["Telegram","Демо · без реальных сообщений"],entry:["Telegram","Приватный клиент"]};
  const [name,subtitle]=labels[mode]||labels.entry;
  el("brand-title").textContent=name;el("subtitle").textContent=subtitle;document.title=name+" · "+(mode==="demo"?"демо":"приватный клиент");
}
function showBrowserEntry(){
  paintClientMode("browser");el("browser-host").textContent="Сервер: "+location.host;
  booted=false;show("workspace",false);show("sync-bar",false);show("gate",true);
  show("link",false);show("retry-load",false);show("direct-load",false);
  show("open-in-max",false);show("open-web-max",false);show("browser-entry-help",false);
  show("open-browser-client",false);show("standalone-status",false);
  show("browser-auth-panel",true);el("gate-title").textContent="Вход в Telegram";
  el("gate-copy").textContent="Приватный клиент в браузере. MAX не требуется.";
}
function showMaxLaunch(){
  const link=el("open-in-max");
  if(!link?.getAttribute("href"))return false;
  notice();booted=false;
  show("workspace",false);show("sync-bar",false);show("gate",true);show("link",false);show("retry-load",false);
  if(el("direct-load"))show("direct-load",false);
  el("gate-title").textContent="Вход в Telegram";
  el("gate-copy").textContent="Откройте Telegram напрямую или используйте MAX.";
  paintClientMode("entry");
  const direct=el("open-browser-client");
  const available=standaloneEnabled&&apiOrigin!==location.origin;
  if(available)direct.href=new URL("/",apiOrigin).href;else direct.removeAttribute("href");
  show("open-browser-client",available);
  el("standalone-status").textContent=available?"Вход в отдельный клиент на приватном сервере, без MAX.":"Отдельный вход без MAX ещё не включён на сервере.";
  show("standalone-status",true);
  show("open-in-max",true);show("open-web-max",true);show("browser-entry-help",true);
  return true;
}
function timeoutSignal(ms){
  if(typeof AbortSignal.timeout==="function")return AbortSignal.timeout(ms);
  const controller=new AbortController();setTimeout(()=>controller.abort(),ms);return controller.signal;
}
async function configureApi(){
  const link=document.querySelector('meta[name="api-origin-config"]');
  if(!link)return;
  const configUrl=new URL(link.content,location.href);configUrl.searchParams.set("v",String(Date.now()));
  const response=await fetch(configUrl.href,{cache:"no-store",credentials:"omit",signal:timeoutSignal(15000)});
  if(!response.ok)throw new Error("Сервер Telegram временно недоступен. Откройте приложение позже.");
  const config=await response.json(), candidate=new URL(config.apiOrigin);
  if(candidate.protocol!=="https:"||(candidate.origin!=="https://max.vasilaki.ru"&&!candidate.hostname.endsWith(".trycloudflare.com"))||candidate.origin!==config.apiOrigin)
    throw new Error("Не удалось проверить адрес сервера Telegram.");
  if(access&&accessOrigin!==candidate.origin)invalidateAuth();
  apiOrigin=candidate.origin;
}
async function api(path,method="GET",data,signal){
  const epoch=sessionEpoch,origin=apiOrigin;
  const hdr={Accept:"application/json"};
  if(access){if(accessOrigin!==origin)throw staleRequest();hdr.Authorization="Bearer "+access;}
  if(method==="POST")hdr["Content-Type"]="application/json";
  let r;
  try{r=await fetch(apiUrl(path),{method,headers:hdr,credentials:apiCredentials(),cache:"no-store",signal:signal??timeoutSignal(28000),...(method==="POST"?{body:JSON.stringify(data??{})}:{})});}
  catch{checkSession(epoch,origin);throw new Error("Не удалось связаться с сервером Telegram. Попробуйте ещё раз.");}
  checkSession(epoch,origin);
  if(!r.ok){
    let msg="Не удалось выполнить запрос.";
    try{msg=(await r.json()).detail??msg;}catch{}
    checkSession(epoch,origin);
    const retry=r.headers.get("Retry-After");
    const e=new Error(typeof msg==="string"?msg:"Проверьте данные запроса.");
    e.status=r.status;e.retry=r.status===429?Math.max(1,Number(retry)||15):0;throw e;
  }
  let result;
  try{result=await r.json();}catch{checkSession(epoch,origin);throw malformedData();}
  checkSession(epoch,origin);if(!record(result))throw malformedData();return result;
}
function handle(e){
  if(e.stale)return;
  if(e.status===401 && booted){
    invalidateAuth();el("link").disabled=true;
    if(launchData()){show("retry-load",true);el("link").textContent="Сеанс истёк";}
    else if(browserMode&&standaloneEnabled&&apiOrigin===location.origin)showBrowserEntry();else showMaxLaunch();
    notice("Сеанс истёк. Повторите вход.");return;
  }
  if(e.status===429 && e.retry){blockedUntil=Date.now()+e.retry*1000;paintHistoryState();}
  notice(e.message);
}
function clearQrClock(){
  clearTimeout(qrClockTimer);qrIdentity="";qrExpires=0;
  el("qr").removeAttribute("src");show("qr",false);el("expiry").textContent="";
}
function paintQrClock(){
  clearTimeout(qrClockTimer);
  if(phase!=="qr")return;
  const seconds=Math.max(0,Math.ceil((qrExpires-Date.now())/1000));
  if(!seconds||!qrIdentity){
    el("qr").removeAttribute("src");show("qr",false);
    el("expiry").textContent=qrIdentity?"Код истёк. Ожидаем новый статус.":"Код недоступен. Ожидаем обновления.";
    return;
  }
  if(el("qr").getAttribute("src")!==qrIdentity)el("qr").src=qrIdentity;
  show("qr",true);el("expiry").textContent="Код действует ещё "+seconds+" с";
  qrClockTimer=setTimeout(paintQrClock,Math.min(1000,Math.max(1,qrExpires-Date.now())));
}
function gate(data){
  if(!record(data)||!["idle","linked","qr","password","other","expired","failed"].includes(data.phase))throw malformedData();
  const wasLinked=phase==="linked";phase=data.phase;
  const linked=phase==="linked", qr=phase==="qr", password=phase==="password";
  if(wasLinked&&!linked)clearLinkedData();
  show("workspace",linked);show("gate",!linked);show("unlink",linked&&!demo);show("hide-screen",linked);paintSync();
  if(!linked)show("notify",false);
  show("qr-panel",qr);show("password-panel",password);show("cancel",qr||password);show("link",!linked&&!qr&&!password);
  el("link").disabled=!booted||phase==="other";
  el("link").textContent=demo?"Открыть демочаты":phase==="expired"||phase==="failed"?"Получить новый QR":"Показать QR-код";
  el("gate-title").textContent=demo?"Попробуйте клиент":password?"Двухэтапная проверка":"Подключите Telegram";
  if(demo)el("gate-copy").textContent="Здесь только вымышленные чаты. Вход в Telegram и отправка наружу отключены.";
  else if(phase==="other")el("gate-copy").textContent="Подключение уже идёт в другом окне.";
  else el("gate-copy").textContent="Сообщения отправляются в ваш Telegram. Они не пересылаются в чаты MAX.";
  if(qr){
    if(typeof data.qr==="string"&&data.qr.startsWith("data:image/png;base64,")&&data.qr.length<=128000&&Number.isFinite(data.seconds)&&data.seconds>0&&data.seconds<=600){
      const deadline=Date.now()+data.seconds*1000;
      if(qrIdentity!==data.qr){qrIdentity=data.qr;qrExpires=deadline;}
      else qrExpires=Math.min(qrExpires,deadline);
    }else{qrExpires=0;qrIdentity="";}
    paintQrClock();
  }else clearQrClock();
  if(!password)el("password").value="";
}
function route(id){return "dialogs/"+encodeURIComponent(id);}
function visibleHeight(){
  const viewport=window.visualViewport;
  if(viewport&&Math.abs(viewport.scale-1)<0.01&&Number.isFinite(viewport.height)&&viewport.height>=160)return Math.round(viewport.height);
  return null;
}
function sendOnPlainEnter(){return el("enter-send").checked&&matchMedia("(pointer:fine)").matches&&matchMedia("(min-width:641px)").matches;}
function paintSendShortcut(){
  const plain=sendOnPlainEnter();
  el("composer-shortcut").textContent=plain?"Enter — отправить · Shift+Enter — строка":"Ctrl/⌘ + Enter — отправить";
  el("send").title=plain?"Отправить сообщение (Enter)":"Отправить сообщение (Ctrl/⌘ + Enter)";
  el("send").setAttribute("aria-keyshortcuts",plain?"Enter Control+Enter Meta+Enter":"Control+Enter Meta+Enter");
}
function fitViewport(){
  const app=el("app"),rail=el("timeline"),atBottom=!!peer&&nearLatest();
  const height=visibleHeight();
  if(height!==null)app.style.setProperty("--visible-height",height+"px");
  else app.style.removeProperty("--visible-height");
  sizeComposer();paintSendShortcut();
  if(atBottom)rail.scrollTop=rail.scrollHeight;
  updateJump();
}
function sizeComposer(){
  const field=el("write"),rail=el("timeline");
  if(!field.getClientRects().length)return;
  const atBottom=nearLatest(),selectionTop=field.scrollTop;
  field.style.height="auto";
  const limit=Math.max(44,Math.floor((visibleHeight()??window.innerHeight)*0.25));
  field.style.height=Math.min(limit,Math.max(44,field.scrollHeight+2))+"px";
  field.scrollTop=selectionTop;
  if(atBottom)rail.scrollTop=rail.scrollHeight;
}
function paintDraftClear(){
  const field=el("write"),button=el("draft-clear"),text=field.value;
  if(draftClearUndo&&(draftClearUndo.peer!==peer||draftClearUndo.seq!==chatSeq||draftClearUndo.epoch!==sessionEpoch||text))draftClearUndo=null;
  const ready=!!peer&&phase==="linked"&&!busy&&!pending.has(peer)&&!el("privacy-cover").open;
  show("draft-clear",ready&&(!!text||!!draftClearUndo));button.disabled=!ready;
  button.textContent=draftClearUndo?"Вернуть":"Очистить";
  button.setAttribute("aria-label",draftClearUndo?"Вернуть очищенный черновик":"Очистить черновик");
}
function clearOrRestoreDraft(){
  const field=el("write"),button=el("draft-clear");
  if(button.hidden||button.disabled||!peer||phase!=="linked"||busy||pending.has(peer)||el("privacy-cover").open)return;
  if(draftClearUndo&&draftClearUndo.peer===peer&&draftClearUndo.seq===chatSeq&&draftClearUndo.epoch===sessionEpoch&&!field.value){
    const undo=draftClearUndo;draftClearUndo=null;field.value=undo.text;field.focus({preventScroll:true});composerState();
    field.setSelectionRange(undo.start,undo.end,undo.direction);field.scrollTop=undo.scroll;return;
  }else if(field.value){
    draftClearUndo={peer,seq:chatSeq,epoch:sessionEpoch,text:field.value,start:field.selectionStart,end:field.selectionEnd,direction:field.selectionDirection,scroll:field.scrollTop};
    field.value="";field.focus({preventScroll:true});
  }else return;
  composerState();
}
function paintDraftInsertUndo(){
  const field=el("write"),button=el("draft-undo-insert"),u=draftInsertUndo;
  if(u&&(u.peer!==peer||u.seq!==chatSeq||u.epoch!==sessionEpoch||u.after!==field.value))draftInsertUndo=null;
  const visible=!!draftInsertUndo&&!!peer&&phase==="linked"&&!el("privacy-cover").open;
  show("draft-undo-insert",visible);button.disabled=!visible||busy;
}
function applyDraftInsertion(field,value,start,end){
  const before=field.value,selectionStart=field.selectionStart,selectionEnd=field.selectionEnd,direction=field.selectionDirection,scroll=field.scrollTop;
  field.setRangeText(value,start,end,"end");
  if(before!==field.value)draftInsertUndo={peer,seq:chatSeq,epoch:sessionEpoch,before,after:field.value,start:selectionStart,end:selectionEnd,direction,scroll};
  field.dispatchEvent(new Event("input",{bubbles:true}));
}
function undoDraftInsertion(){
  const field=el("write"),u=draftInsertUndo,b=el("draft-undo-insert");
  if(!u||b.hidden||b.disabled||busy||u.peer!==peer||u.seq!==chatSeq||u.epoch!==sessionEpoch||u.after!==field.value||el("privacy-cover").open)return;
  draftInsertUndo=null;field.value=u.before;field.focus({preventScroll:true});composerState();field.setSelectionRange(u.start,u.end,u.direction);field.scrollTop=u.scroll;
}
let pendingReview=null;
function reviewPendingList(){
  const current=peer?pending.get(peer):null;
  return current?.status==="failed"?[current,...pendingOlder.get(peer)||[]]:[];
}
function closePendingReview(restore=true){
  pendingReview=null;const d=el("pending-review");if(d.open)d.close();
  el("pending-review-text").textContent="";el("pending-review-count").textContent="";el("pending-review-retry").disabled=true;el("pending-review-dismiss").disabled=true;
  show("pending-review-nav",false);el("pending-review-prev").disabled=true;el("pending-review-next").disabled=true;
  if(restore&&peer&&!el("review-pending-send").hidden)el("review-pending-send").focus({preventScroll:true});
}
function validPendingReview(){
  const r=pendingReview;
  return !!r&&r.id===peer&&r.seq===chatSeq&&r.epoch===sessionEpoch&&reviewPendingList().some(x=>x.key===r.key)&&phase==="linked"&&!el("privacy-cover").open;
}
function paintPendingReview(){
  if(!validPendingReview()){closePendingReview(false);return;}
  const list=reviewPendingList(),i=list.findIndex(x=>x.key===pendingReview.key),value=list[i].text,body=el("pending-review-text");
  if(body.textContent!==value){body.textContent=value;body.scrollTop=0;}
  show("pending-review-nav",list.length>1);el("pending-review-count").textContent=(i+1)+" из "+list.length;
  el("pending-review-prev").disabled=i===0;el("pending-review-next").disabled=i===list.length-1;
  el("pending-review-retry").disabled=busy||navigator.onLine===false||Date.now()<blockedUntil;el("pending-review-dismiss").disabled=busy;
}
function stepPendingReview(delta){
  if(!el("pending-review").open||!validPendingReview())return;
  const list=reviewPendingList(),i=list.findIndex(x=>x.key===pendingReview.key),next=list[i+delta];
  if(next){pendingReview.key=next.key;paintPendingReview();}
}
function openPendingReview(){
  const p=peer?pending.get(peer):null;
  if(el("review-pending-send").hidden||el("review-pending-send").disabled||!p||p.status!=="failed"||phase!=="linked"||el("privacy-cover").open)return;
  pendingReview={id:peer,seq:chatSeq,epoch:sessionEpoch,key:p.key};
  el("pending-review").showModal();paintPendingReview();el("pending-review-close").focus();
}
function retryReviewedPending(){
  if(!el("pending-review").open||!validPendingReview()||el("pending-review-retry").disabled||busy||navigator.onLine===false||Date.now()<blockedUntil)return;
  const current=pending.get(peer);
  if(current.key!==pendingReview.key){
    const list=pendingOlder.get(peer),i=list?.findIndex(x=>x.key===pendingReview.key)??-1;
    if(i<0)return;const chosen=list[i];list[i]=current;pending.set(peer,chosen);
  }
  closePendingReview(false);void sendComposerText(true);
}
function dismissReviewedPending(){
  const r=pendingReview;
  if(!el("pending-review").open||!validPendingReview()||busy||el("pending-review-dismiss").disabled)return;
  if(!confirm("Убрать только локальную отметку? Это не отменяет и не удаляет сообщение в Telegram. Если отправить тот же текст позже, возможен дубль."))return;
  if(pendingReview!==r||!validPendingReview()||busy)return;
  const current=pending.get(peer),list=pendingOlder.get(peer);
  if(current.key===r.key)completePending(peer);
  else{
    const i=list?.findIndex(x=>x.key===r.key)??-1;if(i<0)return;
    list.splice(i,1);if(!list.length)pendingOlder.delete(peer);
  }
  const next=pending.get(peer);if(next)pendingReview.key=next.key;else closePendingReview(false);
  composerState();notice("Локальная отметка убрана. Сообщение в Telegram не изменено.");
}
function paintRetryPending(){
  const button=el("retry-pending-send"),p=peer?pending.get(peer):undefined,text=el("write").value;
  const visible=!!peer&&phase==="linked"&&p?.status==="failed"&&p.text!==text;
  const reviewVisible=!!peer&&phase==="linked"&&p?.status==="failed";
  show("retry-pending-send",visible);show("review-pending-send",reviewVisible);
  el("review-pending-send").disabled=!reviewVisible||busy||el("privacy-cover").open;
  el("review-pending-send").textContent=reviewVisible&&pendingOlderCount(peer)?"Неподтверждённые ("+(1+pendingOlderCount(peer))+")":"Посмотреть прежний текст";
  if(el("pending-review").open)paintPendingReview();
  button.disabled=!visible||busy||navigator.onLine===false||Date.now()<blockedUntil||el("privacy-cover").open;
  const chars=Array.from((p?.text||"").trim().replace(/\s+/g," "));
  button.textContent=visible?"Повторить прежнее: «"+chars.slice(0,48).join("")+(chars.length>48?"…":"")+"»":"Повторить прежнее сообщение";
}
// Keep separate ambiguous sends available until they are explicitly confirmed.
const pendingLimit=8;
function pendingOlderCount(id){return pendingOlder.get(id)?.length||0;}
function queuePriorPending(id,prior){
  const list=pendingOlder.get(id)||[];list.push(prior);pendingOlder.set(id,list);
}
function completePending(id){
  const list=pendingOlder.get(id),next=list?.shift();
  if(next)pending.set(id,next);else pending.delete(id);
  if(!list?.length)pendingOlder.delete(id);
}
function pendingFull(id,text){
  const p=pending.get(id);return p?.status==="failed"&&p.text!==text&&pendingOlderCount(id)>=pendingLimit-1;
}
function composerState(){
  const text=el("write").value,p=peer?pending.get(peer):undefined,send=el("send");
  let status=p?.status==="sending"?"Отправка сообщения…":p?.status==="failed"?(p.text===text?"Отправка не подтверждена. Повторите отправку с тем же запросом.":"Предыдущая отправка не подтверждена; новый текст будет отдельным сообщением."):"";
  const previousCount=pendingOlderCount(peer);
  if(previousCount)status+=" · Ещё неподтверждённых: "+previousCount+".";
  if(pendingFull(peer,text))status+=" Сначала повторите прежнее сообщение (лимит "+pendingLimit+").";
  el("send-status").textContent=status;show("send-status",!!status);paintRetryPending();
  send.disabled=!peer||phase!=="linked"||busy||!text.trim()||text.length>4096||pendingFull(peer,text);
  el("emoji-open").disabled=!peer||phase!=="linked"||busy;
  el("composer-count").textContent=text.length+" / 4096";
  el("composer-count").classList.toggle("near-limit",text.length>=4000);paintDraftClear();paintDraftInsertUndo();
  sizeComposer();
  send.setAttribute("aria-busy",String(p?.status==="sending"));
  if(peer)rememberDraft(peer,text);
  renderDialogs();
}
const pictureObserver=typeof IntersectionObserver==="function"?new IntersectionObserver(entries=>{
  for(const entry of entries)if(entry.isIntersecting)queuePicture(entry.target);
},{rootMargin:"100px"}):null;

function showPicture(target,url,building=false){
  if(!url||(!building&&!target.isConnected))return;
  const img=target.querySelector("img");
  img.src=url;img.hidden=false;
  target.querySelector(".image-fallback").hidden=true;
  if(target.classList.contains("photo-preview")){target.disabled=false;if(viewerKey)paintPhotoViewer();}
}
function watchPicture(target,key,path){
  target.dataset.pictureKey=key;
  target.dataset.picturePath=path;
  if(pictureCache.has(key)){
    const url=pictureCache.get(key);
    if(url)showPicture(target,url,true);
  }else if(pictureObserver)pictureObserver.observe(target);
  else queueMicrotask(()=>queuePicture(target));
}
function forgetPictureNodes(root){
  if(pictureObserver)for(const n of root.querySelectorAll("[data-picture-key]"))pictureObserver.unobserve(n);
}
function queuePicture(target){
  pictureObserver?.unobserve(target);
  const key=target.dataset.pictureKey;
  if(pictureCache.has(key)){showPicture(target,pictureCache.get(key));return;}
  let job=pictureJobs.get(key);
  if(!job){job={path:target.dataset.picturePath,targets:new Set()};pictureJobs.set(key,job);}
  job.targets.add(target);
  void processPictures();
}
function savePicture(key,url,size=0){
  pictureBytes-=pictureSizes.get(key)||0;
  pictureCache.set(key,url);pictureSizes.set(key,size);pictureBytes+=size;
  while(pictureCache.size>240||pictureBytes>previewCacheLimit){
    const oldest=[...pictureCache.keys()].find(k=>k!==viewerKey&&k!==key);
    if(!oldest)break;
    const oldUrl=pictureCache.get(oldest);if(oldUrl)URL.revokeObjectURL(oldUrl);
    pictureBytes-=pictureSizes.get(oldest)||0;pictureSizes.delete(oldest);pictureCache.delete(oldest);
    for(const target of document.querySelectorAll("[data-picture-key]")){
      if(target.dataset.pictureKey!==oldest)continue;
      const img=target.querySelector("img");img.removeAttribute("src");img.hidden=true;
      target.querySelector(".image-fallback").hidden=false;
      if(target.classList.contains("photo-preview"))target.disabled=true;
      pictureObserver?.observe(target);
    }
  }
  if(el("media-browser").open)paintMediaBrowser();
}
async function boundedPreview(response,epoch){
  const raw=response.headers.get("Content-Length"),declared=raw&&/^\d+$/.test(raw)?Number(raw):null;
  if(declared!==null&&declared>previewLimit){void response.body?.cancel().catch(()=>{});return null;}
  if(!response.body)return null;
  const reader=response.body.getReader(),chunks=[];let bytes=0;
  try{
    while(true){
      const {value,done}=await reader.read();
      if(epoch!==pictureEpoch||bytes+(value?.byteLength||0)>previewLimit){void reader.cancel().catch(()=>{});return null;}
      if(done)break;
      chunks.push(value);bytes+=value.byteLength;
    }
    if(!bytes)return null;
    const blob=new Blob(chunks,{type:"image/jpeg"});
    const signature=new Uint8Array(await blob.slice(0,3).arrayBuffer());
    return signature[0]===255&&signature[1]===216&&signature[2]===255?blob:null;
  }catch{return null;}finally{reader.releaseLock();}
}
function schedulePictureRetry(){
  clearTimeout(pictureRetry);
  const delay=Math.max(100,pictureBlockedUntil-Date.now()+100);
  pictureRetry=setTimeout(()=>void processPictures(),Math.min(delay,2147483647));
}
function pictureRetryDelay(value){
  const seconds=value&&/^\d+$/.test(value)?Number(value):NaN;
  const date=Number.isFinite(seconds)?NaN:Date.parse(value||"");
  const delay=Number.isFinite(seconds)?seconds*1000:Number.isFinite(date)?date-Date.now():60000;
  return Math.max(5000,delay);
}
async function processPictures(){
  if(pictureWorker||navigator.onLine===false)return;
  if(Date.now()<pictureBlockedUntil){schedulePictureRetry();return;}
  pictureWorker=true;
  try{
    while(pictureJobs.size){
      const [key,job]=pictureJobs.entries().next().value;
      if(!Array.from(job.targets).some(target=>target.isConnected&&target.getClientRects().length)){
        pictureJobs.delete(key);if(el("media-browser").open)paintMediaBrowser();continue;
      }
      const epoch=pictureEpoch,controller=new AbortController();pictureController=controller;
      const timer=setTimeout(()=>controller.abort(),25000);
      let keepJob=false;
      const recover=()=>{
        if(epoch!==pictureEpoch)return false;
        if(navigator.onLine===false){keepJob=true;return true;}
        job.attempts=(job.attempts||0)+1;
        if(job.attempts>2)return false;
        keepJob=true;pictureBlockedUntil=Date.now()+1000*2**(job.attempts-1);schedulePictureRetry();return true;
      };
      try{
        const headers=access&&accessOrigin===apiOrigin?{Authorization:"Bearer "+access}:{};
        const r=await fetch(apiUrl(job.path),{headers,credentials:apiCredentials(),cache:"no-store",signal:controller.signal});
        if(epoch!==pictureEpoch)continue;
        if(r.status===429){
          keepJob=true;pictureBlockedUntil=Date.now()+pictureRetryDelay(r.headers.get("Retry-After"));
          void r.body?.cancel().catch(()=>{});schedulePictureRetry();
          break;
        }
        if(r.status>=500&&recover()){void r.body?.cancel().catch(()=>{});break;}
        if(r.status===404||r.status===422)savePicture(key,null);
        else if(r.ok&&r.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase()==="image/jpeg"){
          const blob=await boundedPreview(r,epoch);
          if(epoch!==pictureEpoch)continue;
          if(!blob){savePicture(key,null);continue;}
          const url=URL.createObjectURL(blob);savePicture(key,url,blob.size);
          for(const target of job.targets)showPicture(target,url);
        }
      }catch{if(recover())break;}finally{
        clearTimeout(timer);pictureController=null;
        if(!keepJob&&pictureJobs.get(key)===job)pictureJobs.delete(key);
        if(el("media-browser").open)paintMediaBrowser();
      }
    }
  }finally{pictureWorker=false;}
}
function clearPictures(){
  closePhotoViewer(false);pictureEpoch++;pictureController?.abort();clearTimeout(pictureRetry);pictureBlockedUntil=0;
  pictureJobs.clear();
  for(const url of pictureCache.values())if(url)URL.revokeObjectURL(url);
  pictureCache.clear();pictureSizes.clear();pictureBytes=0;
}
function avatar(d){
  const initials=d.title.trim().split(/\s+/).slice(0,2).map(word=>Array.from(word)[0]).join("").toLocaleUpperCase("ru")||"?";
  const wrap=node("span",undefined,"avatar");wrap.setAttribute("aria-hidden","true");
  const label=node("span",initials,"image-fallback"), img=node("img");img.alt="";img.hidden=true;
  wrap.append(label,img);
  if(d.avatar_id)watchPicture(wrap,"avatar:"+d.id+":"+d.avatar_id,route(d.id)+"/avatar");
  return wrap;
}
function paintRoomIdentity(d){
  const title=d?.title||"Выберите чат",name=el("room-name");
  if(name.textContent!==title)name.textContent=title;
  name.disabled=!d;if(d)name.title=title;else name.removeAttribute("title");
  roomAvatar(d);paintChatInfo();
}
function roomAvatar(d){
  const key=d?JSON.stringify([d.id,d.title,d.avatar_id]):"";
  if(key===roomAvatarKey)return;roomAvatarKey=key;
  const mount=el("room-avatar");forgetPictureNodes(mount);mount.replaceChildren();
  if(d)mount.append(avatar(d));
  mount.hidden=!d;
}
function photoPreview(m){
  const wrap=node("button",undefined,"photo-preview"),img=node("img");img.alt="Фото из Telegram";img.hidden=true;
  wrap.type="button";wrap.disabled=true;wrap.setAttribute("aria-label","Открыть фото");
  wrap.append(node("span","Фото","image-fallback"),img);
  watchPicture(wrap,"photo:"+peer+":"+m.id+":"+m.media.image_id,route(peer)+"/photo/"+m.id);
  return wrap;
}
function availablePhotos(catalog=photoCatalogReturn){
  const photos=rows.filter(m=>m.media?.image_id).map(m=>{
    const key="photo:"+peer+":"+m.id+":"+m.media.image_id;
    return {key,url:pictureCache.get(key)};
  }).filter(p=>!!p.url);
  // Gallery navigation follows the user's actual filtered cached results,
  // in the chosen order, rather than unrelated loaded photos from the chat.
  if(catalog?.peer===peer&&catalog.seq===chatSeq&&catalog.epoch===sessionEpoch&&Array.isArray(catalog.photoKeys)){
    const byKey=new Map(photos.map(p=>[p.key,p]));
    return catalog.photoKeys.map(key=>byKey.get(key)).filter(Boolean);
  }
  return photos;
}
function setPhotoRotation(degrees){
  photoRotation=((degrees%360)+360)%360;clearPhotoPan();photoSwipe=null;photoTap=null;
  const stage=el("photo-stage"),canvas=el("photo-canvas"),button=el("photo-rotate");
  canvas.classList.toggle("quarter-turn",photoRotation%180!==0);
  canvas.style.setProperty("--photo-rotation",photoRotation+"deg");
  button.setAttribute("aria-label","Повернуть превью на 90° · сейчас "+photoRotation+"°");
  button.title="Поворот превью · "+photoRotation+"°";
  if(stage.classList.contains("zoomed")){
    stage.scrollLeft=(stage.scrollWidth-stage.clientWidth)/2;stage.scrollTop=(stage.scrollHeight-stage.clientHeight)/2;
  }
}
function setPhotoZoom(zoom,point=null){
  clearPhotoPan();photoSwipe=null;photoTap=null;
  const stage=el("photo-stage"),button=el("photo-zoom");
  stage.classList.toggle("zoomed",zoom);
  button.setAttribute("aria-pressed",String(zoom));button.textContent=zoom?"1×":"2×";
  button.setAttribute("aria-label",zoom?"Вернуть исходный масштаб":"Увеличить превью вдвое");
  stage.scrollLeft=zoom?(point?point.x:(stage.scrollWidth-stage.clientWidth)/2):0;
  stage.scrollTop=zoom?(point?point.y:(stage.scrollHeight-stage.clientHeight)/2):0;
}
function photoFileTarget(){
  if(!peer||!viewerKey||phase!=="linked")return null;
  const m=rows.find(row=>row.media?.image_id&&row.media.download&&"photo:"+peer+":"+row.id+":"+row.media.image_id===viewerKey);
  if(!m)return null;
  const b=messageEntry(String(m.id))?.querySelector("[data-file]");
  return b?.dataset.file===String(m.id)?b:null;
}
function paintPhotoFile(){
  const b=el("photo-viewer-file"),target=photoFileTarget();show("photo-viewer-file",!!target);b.disabled=!target||target.disabled||!!downloadTask;
}
function downloadPhotoFile(){
  if(!viewerKey||!el("photo-viewer").open||el("privacy-cover").open||downloadTask)return;
  const target=photoFileTarget();if(!target||target.disabled)return;
  closePhotoViewer(false);target.focus({preventScroll:true});target.click();
}
function paintPhotoViewer(){
  if(!viewerKey)return;
  const photos=availablePhotos(),i=photos.findIndex(p=>p.key===viewerKey);
  if(i<0){closePhotoViewer(false);return;}
  const img=el("photo-viewer-image");
  if(img.getAttribute("src")!==photos[i].url){setPhotoZoom(false);setPhotoRotation(0);img.src=photos[i].url;}
  el("photo-viewer-count").textContent=(i+1)+" из "+photos.length+(photoCatalogReturn?" фото в подборке":" загруженных фото");
  el("photo-viewer-prev").disabled=i===0;
  el("photo-viewer-next").disabled=i===photos.length-1;paintPhotoFile();paintViewerJumps();
  if(el("photo-viewer").open&&document.activeElement?.disabled)el("photo-viewer-close").focus();
}
function openPhotoViewer(key,catalog=null){
  if(phase!=="linked"||!peer||!availablePhotos(catalog).some(p=>p.key===key))return;
  viewerKey=key;photoCatalogReturn=catalog;show("photo-back-catalog",!!catalog);paintPhotoViewer();
  const dialog=el("photo-viewer");
  if(!dialog.open)dialog.showModal();
  el("photo-viewer-close").focus();
}
function savePhotoPreview(){
  if(!viewerKey||!peer||phase!=="linked"||!el("photo-viewer").open||el("privacy-cover").open)return;
  const photo=availablePhotos().find(p=>p.key===viewerKey);
  if(!photo||!photo.url.startsWith("blob:")||el("photo-viewer-image").getAttribute("src")!==photo.url)return;
  // Preview endpoint validates JPEG bytes; do not pretend this cached image is the original.
  const a=node("a");a.href=photo.url;a.download="telegram-preview.jpg";document.body.append(a);a.click();a.remove();
}
function stepPhotoViewer(delta){
  const photos=availablePhotos(),i=photos.findIndex(p=>p.key===viewerKey);
  if(i<0||!photos[i+delta])return;
  viewerKey=photos[i+delta].key;paintPhotoViewer();
}
function rememberDownloadRetry(task){
  if(!task||task.epoch!==sessionEpoch||task.seq!==chatSeq||task.id!==peer||task.origin!==apiOrigin||el("privacy-cover").open)return;
  downloadRetry={epoch:task.epoch,seq:task.seq,id:task.id,origin:task.origin,mid:task.mid,catalog:task.catalog||null,kind:task.text?"text-preview":task.audio?"audio":task.video?"video":task.generic?"media-preview":"file"};
}
function downloadRetryTarget(){
  const s=downloadRetry;
  if(!s||s.epoch!==sessionEpoch||s.seq!==chatSeq||s.id!==peer||s.origin!==apiOrigin||phase!=="linked"){downloadRetry=null;return null;}
  const target=messageEntry(s.mid)?.querySelector("[data-"+s.kind+"]");
  if(!target){downloadRetry=null;return null;}
  return target;
}
function paintDownloadRetry(){
  const b=el("download-retry"),target=downloadRetryTarget();
  show("download-retry",!!target&&!downloadTask);
  b.disabled=!target||target.disabled||!!downloadTask||navigator.onLine===false||Date.now()<blockedUntil||el("privacy-cover").open;
}
function retryDownload(){
  const b=el("download-retry"),target=downloadRetryTarget();
  if(b.hidden||b.disabled||!target||target.disabled||downloadTask||el("privacy-cover").open)return;
  const catalog=downloadRetry?.catalog||null;downloadRetry=null;paintDownloadRetry();void downloadAttachment(target,catalog);
}
function paintDownloadButtons(){
  for(const b of el("messages").querySelectorAll("[data-file],[data-audio],[data-video],[data-media-preview],[data-text-preview]")){
    b.disabled=!!downloadTask;
    b.setAttribute("aria-busy",String(downloadTask?.mid===(b.dataset.file||b.dataset.audio||b.dataset.video||b.dataset.mediaPreview||b.dataset.textPreview)));
  }
  paintMediaBrowser();paintPhotoFile();paintDownloadRetry();paintViewerJumps();if(audioUrl)updateMediaNeighbors();
}
function downloadNotice(text,active=false,details=null){
  el("download-label").textContent=text;show("download-progress",!!text);show("download-cancel",active);show("download-dismiss",!!text&&!active);
  const d=el("download-details"),valid=!!details&&typeof details.name==="string"&&Number.isSafeInteger(details.size)&&details.size>=0;
  d.textContent=valid?details.name+" · "+(details.size>=1024?fileSizeLabel(details.size)+" · ":"")+new Intl.NumberFormat("ru").format(details.size)+" байт":"";
  show("download-details",valid);paintDownloadRetry();
}
function dismissDownloadNotice(){
  if(downloadTask||el("download-dismiss").hidden)return;
  downloadRetry=null;downloadNotice("");
}
function clearDownloadTimers(task){if(!task)return;clearTimeout(task.idleTimer);clearTimeout(task.totalTimer);task.idleTimer=null;task.totalTimer=null;}
function armDownloadIdle(task){
  if(downloadTask!==task)return;
  clearTimeout(task.idleTimer);task.idleTimer=setTimeout(()=>{if(downloadTask===task)cancelDownload("Загрузка остановилась: нет данных 45 секунд. Повторите попытку.",true);},45000);
}
function fileSizeLabel(bytes){return bytes>=1024*1024?(bytes/(1024*1024)).toFixed(1).replace(".",",")+" МБ":Math.max(1,Math.round(bytes/1024))+" КБ";}
function cancelDownload(message="",retryable=false){
  const task=downloadTask;downloadRetry=null;if(retryable)rememberDownloadRetry(task);downloadTask=null;clearDownloadTimers(task);task?.controller.abort();
  downloadNotice(message);paintDownloadButtons();
}
function checkDownload(task){
  checkSession(task.epoch,task.origin);
  if(downloadTask!==task||task.seq!==chatSeq||task.id!==peer||task.controller.signal.aborted)throw staleRequest();
}
function downloadFilename(header,label){
  let name="";
  const encoded=header?.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
  if(encoded)try{name=decodeURIComponent(encoded);}catch{}
  if(!name)name=header?.match(/filename="?([^";]+)"?/i)?.[1]||"";
  if(!name&&typeof label==="string"&&/\.[a-z0-9]{1,10}$/i.test(label))name=label;
  name=name.replace(/[\/\\<>:"|?*\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g,"_").trim().replace(/^\.+/,"").slice(0,160);
  return name||"telegram.bin";
}
function textExtension(name){return typeof name==="string"?name.toLowerCase().match(/\.(txt|csv|tsv|md|json|log)$/)?.[1]||"":"";}
let textLineRange=null,textCopyBusy=false,textSearchData=null;
function scrollTextMark(content,mark){
  const bar=content.getBoundingClientRect(),r=mark.getBoundingClientRect();
  content.scrollTop+=r.top-bar.top-Math.max(0,(content.clientHeight-r.height)/2);
  if(content.classList.contains("no-wrap"))content.scrollLeft+=r.left-bar.left-Math.max(0,(content.clientWidth-r.width)/2);
}
function jumpTextLine(){
  if(!textMid||!textValue||!el("text-viewer").open||el("privacy-cover").open)return;
  const input=el("text-line-number"),number=input.valueAsNumber,count=Number(input.max);
  if(!Number.isSafeInteger(number)||number<1||number>count){el("text-find-status").textContent="Укажите строку от 1 до "+count+".";return;}
  let start=0,line=1,end=textValue.length;
  for(const match of textValue.matchAll(/\r\n?|\n/g)){
    if(line===number){end=match.index;break;}
    start=match.index+match[0].length;line++;
  }
  el("text-find").value="";textHits=[];textIndex=-1;textLineRange={start,end,number};
  paintTextHit(true);
}
function setTextWrap(wrap){
  const content=el("text-viewer-content"),button=el("text-wrap");
  content.classList.toggle("no-wrap",!wrap);button.setAttribute("aria-pressed",String(wrap));button.textContent=wrap?"Перенос ✓":"Перенос ×";
  if(wrap)content.scrollLeft=0;
}
function closeTextViewer(restoreFocus=true){
  const id=textMid;textMid="";textCatalogReturn=null;show("text-back-catalog",false);textBlob=null;textFilename="";el("text-download").disabled=true;textViewerEpoch++;textCopyBusy=false;textValue="";textSearchData=null;el("text-copy-fragment").disabled=true;textHits=[];textIndex=-1;textLineRange=null;el("text-line-number").value="";el("text-line-number").removeAttribute("max");el("text-line-number").disabled=true;el("text-line-go").disabled=true;el("text-find").value="";el("text-find-status").textContent="";el("text-prev").disabled=true;el("text-next").disabled=true;el("text-copy").disabled=true;const dialog=el("text-viewer");if(dialog.open)dialog.close();
  el("text-viewer-name").textContent="Текстовый файл";el("text-viewer-content").textContent="";el("text-file-lines").textContent="";setTextWrap(true);
  if(restoreFocus&&id)[...el("messages").querySelectorAll("[data-text-preview]")].find(b=>b.dataset.textPreview===id)?.focus({preventScroll:true});
}
async function openTextViewer(blob,name,task){
  let value;try{value=new TextDecoder("utf-8",{fatal:true}).decode(await blob.arrayBuffer());}catch{throw new Error("Файл не в кодировке UTF-8. Можно скачать его отдельно.");}
  checkDownload(task);
  if(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value))throw new Error("Это не обычный текстовый файл. Можно скачать его отдельно.");
  closeTextViewer(false);textCatalogReturn=task.catalog;show("text-back-catalog",!!textCatalogReturn);textMid=task.mid;textBlob=blob;textFilename=name;el("text-download").disabled=false;textValue=value;el("text-viewer-name").textContent=name;el("text-copy").disabled=!value;el("text-viewer-content").textContent=value||"Пустой файл";const lines=value?value.split(/\r\n?|\n/).length:0;el("text-file-lines").textContent="Строк: "+lines;el("text-line-number").max=String(lines);el("text-line-number").disabled=!lines;el("text-line-go").disabled=!lines;el("text-viewer").showModal();paintTextCopyControls();paintViewerJumps();el("text-viewer-close").focus();
}
function paintTextHit(scroll=false){
  const content=el("text-viewer-content"),hit=textHits[textIndex]||(textLineRange?[textLineRange.start,textLineRange.end]:null);
  content.replaceChildren();
  if(hit){
    const mark=node("mark",textValue.slice(hit[0],hit[1]));content.append(document.createTextNode(textValue.slice(0,hit[0])),mark,document.createTextNode(textValue.slice(hit[1])));
    if(textLineRange&&hit[0]===hit[1])mark.classList.add("empty-line-mark");
    if(scroll)scrollTextMark(content,mark);
  }else content.textContent=textValue||"Пустой файл";
  el("text-prev").disabled=textHits.length<2;el("text-next").disabled=textHits.length<2;paintTextCopyControls();
  el("text-find-status").textContent=textLineRange?"Строка "+textLineRange.number+" из "+el("text-line-number").max:el("text-find").value?(hit?(textIndex+1)+" / "+textHits.length:"Совпадений нет"):"";
}
function foldTextSearch(value){return value.normalize("NFC").toLocaleLowerCase("ru").replace(/ё/g,"е");}
function textSearchRanges(term){
  const q=foldTextSearch(term);
  if(!q)return [];
  // Reuse the folded preview for this open file. No copy or download
  // ever uses the folded version, and closing clears it.
  if(!textSearchData)textSearchData={folded:foldTextSearch(textValue),rawOffsets:null,foldOffsets:null};
  const cache=textSearchData,folded=cache.folded;if(!folded.includes(q))return [];
  if(!cache.rawOffsets&&(folded.length!==textValue.length||/[\uD800-\uDFFF]|\p{M}/u.test(textValue))){
    const raw=[0],normalized=[0],segments=resultSegmenter?resultSegmenter.segment(textValue):textValue.matchAll(/\P{M}\p{M}*|\p{M}+/gu);
    for(const part of segments){const value=resultSegmenter?part.segment:part[0];raw.push(raw.at(-1)+value.length);normalized.push(normalized.at(-1)+foldTextSearch(value).length);}
    if(normalized.at(-1)!==folded.length||raw.at(-1)!==textValue.length)return [];
    cache.rawOffsets=raw;cache.foldOffsets=normalized;
  }
  const hits=[],raw=cache.rawOffsets,offsets=cache.foldOffsets;let from=0,g=0;
  while(from<folded.length){
    const i=folded.indexOf(q,from);if(i<0)break;from=i+q.length;
    let start=i,end=from;
    if(raw){
      while(g+1<offsets.length&&offsets[g+1]<=i)g++;
      let j=g+1;while(j<offsets.length&&offsets[j]<from)j++;
      start=raw[g];end=raw[Math.min(j,raw.length-1)];
    }
    const last=hits.at(-1);if(last&&start<last[1])last[1]=Math.max(last[1],end);else hits.push([start,end]);
  }
  return hits;
}
function findText(){
  if(!textMid)return;
  const term=el("text-find").value.slice(0,120);textHits=textSearchRanges(term);textIndex=textHits.length?0:-1;textLineRange=null;el("text-line-number").value="";
  paintTextHit(true);
}
function stepTextHit(delta){if(!textHits.length)return;textIndex=(textIndex+delta+textHits.length)%textHits.length;paintTextHit(true);}
function downloadTextOriginal(){
  if(!peer||phase!=="linked"||!textMid||!textBlob||!el("text-viewer").open||el("privacy-cover").open||!textFilename)return;
  const url=URL.createObjectURL(textBlob),a=node("a");a.href=url;a.download=textFilename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function selectedTextFragment(){
  if(!textMid||!textValue||!el("text-viewer").open||el("privacy-cover").open)return "";
  const selection=getSelection(),content=el("text-viewer-content");
  if(!selection||selection.rangeCount!==1||selection.isCollapsed)return "";
  const range=selection.getRangeAt(0);
  return content.contains(range.startContainer)&&content.contains(range.endContainer)?range.toString():"";
}
function paintTextCopyControls(){
  const ready=!!textMid&&!!textValue&&el("text-viewer").open&&!el("privacy-cover").open&&!textCopyBusy;
  el("text-copy").disabled=!ready;
  el("text-copy-fragment").disabled=!ready||!selectedTextFragment();
}
async function copyTextFile(fragment=false){
  const button=el(fragment?"text-copy-fragment":"text-copy");
  if(!textMid||!textValue||button.disabled||!el("text-viewer").open||el("privacy-cover").open||textCopyBusy)return;
  const epoch=textViewerEpoch,value=fragment?selectedTextFragment():textValue;if(!value)return;
  textCopyBusy=true;paintTextCopyControls();let ok=false;
  try{
    if(navigator.clipboard?.writeText)try{await navigator.clipboard.writeText(value);ok=true;}catch{}
    if(epoch!==textViewerEpoch||el("privacy-cover").open||!el("text-viewer").open)return;
    if(!ok)ok=fallbackCopy(value,el("text-viewer"));
    el("text-find-status").textContent=ok?(fragment?"Фрагмент скопирован.":"Текст скопирован."):"Не удалось скопировать. Выделите текст вручную.";
  }finally{if(epoch===textViewerEpoch){textCopyBusy=false;paintTextCopyControls();}}
}
function audioExtension(name){return typeof name==="string"?name.toLowerCase().match(/\.(ogg|opus|mp3|wav|m4a|aac|flac)$/)?.[1]||"":"";}
function videoExtension(name){return typeof name==="string"?name.toLowerCase().match(/\.(mp4|webm|ogv)$/)?.[1]||"":"";}
async function videoMime(blob,ext){
  const bytes=new Uint8Array(await blob.slice(0,16).arrayBuffer()),tag=(a,b)=>String.fromCharCode(...bytes.slice(a,b));
  if(ext==="mp4"&&tag(4,8)==="ftyp")return "video/mp4";
  if(ext==="webm"&&bytes[0]===26&&bytes[1]===69&&bytes[2]===223&&bytes[3]===163)return "video/webm";
  if(ext==="ogv"&&tag(0,4)==="OggS")return "video/ogg";
  return "";
}
async function audioMime(blob,ext){
  const bytes=new Uint8Array(await blob.slice(0,16).arrayBuffer()),tag=(a,b)=>String.fromCharCode(...bytes.slice(a,b));
  if((ext==="ogg"||ext==="opus")&&tag(0,4)==="OggS")return "audio/ogg";
  if(ext==="wav"&&tag(0,4)==="RIFF"&&tag(8,12)==="WAVE")return "audio/wav";
  if(ext==="mp3"&&(tag(0,3)==="ID3"||bytes[0]===255&&(bytes[1]&224)===224))return "audio/mpeg";
  if(ext==="m4a"&&tag(4,8)==="ftyp")return "audio/mp4";
  if(ext==="aac"&&bytes[0]===255&&(bytes[1]&246)===240)return "audio/aac";
  if(ext==="flac"&&tag(0,4)==="fLaC")return "audio/flac";
  return "";
}
async function genericMediaMime(blob,name){
  const ext=audioExtension(name)||videoExtension(name);
  if(audioExtension(name))return audioMime(blob,ext);
  if(videoExtension(name))return videoMime(blob,ext);
  const bytes=new Uint8Array(await blob.slice(0,256).arrayBuffer()),tag=(a,b)=>String.fromCharCode(...bytes.slice(a,b));
  if(tag(0,4)==="OggS"){
    const header=tag(0,256);
    if(header.includes("OpusHead")||header.includes("vorbis"))return "audio/ogg";
    if(header.includes("theora"))return "video/ogg";
    return "";
  }
  if(tag(0,4)==="RIFF"&&tag(8,12)==="WAVE")return "audio/wav";
  if(tag(0,4)==="fLaC")return "audio/flac";
  if(tag(4,8)==="ftyp")return tag(8,12)==="M4A "?"audio/mp4":"video/mp4";
  if(bytes[0]===26&&bytes[1]===69&&bytes[2]===223&&bytes[3]===163)return "video/webm";
  if(bytes[0]===255&&(bytes[1]&246)===240)return "audio/aac";
  if(tag(0,3)==="ID3"||bytes[0]===255&&(bytes[1]&224)===224)return "audio/mpeg";
  return "";
}
function activeMediaPlayer(){return audioUrl?[el("audio-player"),el("video-player")].find(p=>!p.hidden):null;}
function mediaNeighborList(){
  const player=activeMediaPlayer();if(!player||!audioMid||!peer)return [];
  const attr=player.id==="video-player"?"video":"audio";
  const buttons=new Map([...el("messages").querySelectorAll("[data-"+attr+"]")].map(b=>[b.dataset[attr],b]));
  const list=rows.map(m=>({id:String(m.id),b:buttons.get(String(m.id))})).filter(x=>x.id===audioMid||x.b);
  const catalog=audioCatalogReturn;
  if(catalog?.peer===peer&&catalog.seq===chatSeq&&catalog.epoch===sessionEpoch&&Array.isArray(catalog.mediaIds)){
    const map=new Map(list.map(x=>[x.id,x]));
    return catalog.mediaIds.map(id=>map.get(id)).filter(Boolean);
  }
  return list;
}
function updateMediaNeighbors(){
  const list=mediaNeighborList(),i=list.findIndex(x=>x.id===audioMid),prev=list[i-1]?.b,next=list[i+1]?.b;
  el("media-prev-item").disabled=i<0||!!downloadTask||!prev||prev.disabled;
  el("media-next-item").disabled=i<0||!!downloadTask||!next||next.disabled;
  el("media-item-count").textContent=i<0?"":(i+1)+" из "+list.length+(audioCatalogReturn?" в подборке":" в истории");
  show("media-neighbors",i>=0&&list.length>1);
}
function switchMediaItem(delta){
  if(!peer||phase!=="linked"||!el("audio-viewer").open||el("privacy-cover").open||downloadTask)return;
  const list=mediaNeighborList(),i=list.findIndex(x=>x.id===audioMid),next=list[i+delta];
  if(i<0||!next?.b||next.b.disabled)return;
  const catalog=audioCatalogReturn;closeAudioViewer(false);jumpToMediaMessage(next.id);next.b.focus({preventScroll:true});void downloadAttachment(next.b,catalog);
}
function updateMediaControls(){
  const p=activeMediaPlayer(),seekable=!!p&&Number.isFinite(p.duration)&&p.duration>0;
  el("media-back").disabled=!seekable;el("media-forward").disabled=!seekable;
  el("media-rate").disabled=!p;
  if(p&&mediaRateChoices.includes(String(p.playbackRate)))el("media-rate").value=String(p.playbackRate);
  updateMediaNeighbors();
}
function seekMedia(delta){
  const p=activeMediaPlayer();if(!p||!Number.isFinite(p.duration)||p.duration<=0)return;
  p.currentTime=Math.max(0,Math.min(p.duration,p.currentTime+delta));
}
function rememberMediaPosition(){
  const r=playbackResume,p=activeMediaPlayer();
  if(!r||r.epoch!==sessionEpoch||r.seq!==chatSeq||!p||p.currentSrc!==audioUrl||!Number.isFinite(p.duration)||p.duration<30||!Number.isFinite(p.currentTime))return;
  playbackPositions.delete(r.key);
  if(p.currentTime>=2&&p.duration-p.currentTime>=2){playbackPositions.set(r.key,{size:r.size,duration:p.duration,time:p.currentTime});if(playbackPositions.size>32)playbackPositions.delete(playbackPositions.keys().next().value);}
}
function restoreMediaPosition(player){
  const r=playbackResume;
  if(!r||r.applied||r.epoch!==sessionEpoch||r.seq!==chatSeq||player!==activeMediaPlayer()||player.currentSrc!==audioUrl||player.readyState<1||!Number.isFinite(player.duration))return;
  r.applied=true;const saved=playbackPositions.get(r.key);
  if(!saved)return;
  if(saved.size!==r.size||Math.abs(saved.duration-player.duration)>=0.25||saved.time<2||player.duration-saved.time<2){playbackPositions.delete(r.key);return;}
  if(!player.paused)return;
  try{player.currentTime=saved.time;el("audio-status").textContent="Позиция сохранена · нажмите воспроизведение.";}catch{}
}
function closeAudioViewer(restoreFocus=true){
  rememberMediaPosition();playbackResume=null;
  const id=audioMid;audioMid="";audioCatalogReturn=null;show("audio-back-catalog",false);mediaOriginal=null;mediaFilename="";el("media-download-original").disabled=true;
  for(const player of [el("audio-player"),el("video-player")]){player.pause();player.removeAttribute("src");player.load();player.playbackRate=1;player.hidden=true;}
  if(audioUrl)URL.revokeObjectURL(audioUrl);audioUrl="";el("media-rate").value="1";updateMediaControls();
  const dialog=el("audio-viewer");if(dialog.open)dialog.close();
  el("audio-name").textContent="";el("audio-status").textContent="Нажмите воспроизведение.";
  if(restoreFocus&&id)[...el("messages").querySelectorAll("[data-audio],[data-video],[data-media-preview]")].find(b=>(b.dataset.audio||b.dataset.video||b.dataset.mediaPreview)===id)?.focus({preventScroll:true});
}
function downloadMediaOriginal(){
  if(!mediaOriginal||!mediaFilename||!audioMid||phase!=="linked"||!peer||!el("audio-viewer").open||el("privacy-cover").open)return;
  const url=URL.createObjectURL(mediaOriginal),a=node("a");a.href=url;a.download=mediaFilename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function openAudioViewer(blob,mime,name,id,filename=name,catalog=null){
  closeAudioViewer(false);audioCatalogReturn=catalog;show("audio-back-catalog",!!catalog);mediaOriginal=blob;mediaFilename=filename;el("media-download-original").disabled=false;audioUrl=URL.createObjectURL(new Blob([blob],{type:mime}));audioMid=id;playbackResume={key:JSON.stringify([peer,id,mime,name]),size:blob.size,epoch:sessionEpoch,seq:chatSeq,applied:false};
  const video=mime.startsWith("video/"),player=el(video?"video-player":"audio-player");
  el("audio-viewer-title").textContent=video?"Видео":"Аудио";el("audio-close").setAttribute("aria-label",video?"Закрыть видео":"Закрыть аудио");
  el("audio-name").textContent=name;player.hidden=false;player.src=audioUrl;player.playbackRate=mediaRates[video?"video":"audio"];updateMediaControls();
  el("audio-viewer").showModal();paintViewerJumps();el("audio-close").focus();
}
async function boundedFile(response,task){
  const limit=task.text?256*1024:fileLimit,tooLarge=task.text?"Просмотр текста доступен до 256 КБ. Скачайте файл отдельно.":"Вложения доступны до 20 МБ.";
  const raw=response.headers.get("Content-Length");
  const declared=raw&&/^\d+$/.test(raw)?Number(raw):null;
  if(declared!==null&&declared>limit)throw new Error(tooLarge);
  if(!response.body){
    if(declared===null)throw new Error("Не удалось проверить размер вложения.");
    const blob=await response.blob();checkDownload(task);
    if(blob.size>limit)throw new Error(tooLarge);
    return new Blob([blob],{type:"application/octet-stream"});
  }
  const reader=response.body.getReader(),chunks=[];let size=0,last=0;
  try{
    while(true){
      const {value,done}=await reader.read();checkDownload(task);
      if(done)break;
      size+=value.byteLength;if(value.byteLength)armDownloadIdle(task);
      if(size>limit)throw new Error(tooLarge);
      chunks.push(value);
      if(Date.now()-last>250){
        const progress=declared>0?Math.min(100,Math.round(size/declared*100))+"% · "+fileSizeLabel(size)+" / "+fileSizeLabel(declared):fileSizeLabel(size);
        downloadNotice("Загрузка: "+progress,true);last=Date.now();
      }
    }
    return new Blob(chunks,{type:"application/octet-stream"});
  }catch(e){void reader.cancel().catch(()=>{});throw e;}
  finally{reader.releaseLock();}
}
function closePhotoViewer(restoreFocus=true){
  const key=viewerKey;viewerKey=null;photoSwipe=null;photoPinch=null;photoCatalogReturn=null;show("photo-back-catalog",false);
  const dialog=el("photo-viewer");if(dialog.open)dialog.close();
  el("photo-viewer-image").removeAttribute("src");setPhotoZoom(false);setPhotoRotation(0);paintPhotoFile();
  if(restoreFocus&&key)Array.from(el("messages").querySelectorAll(".photo-preview")).find(b=>b.dataset.pictureKey===key)?.focus({preventScroll:true});
}
function rememberDraft(id,text){
  if(drafts.get(id)!==text)draftPositions.delete(id);
  if(text)drafts.set(id,text);else{drafts.delete(id);draftPositions.delete(id);}
}
function rememberDraftPosition(id){
  const f=el("write");rememberDraft(id,f.value);
  if(f.value)draftPositions.set(id,{start:f.selectionStart,end:f.selectionEnd,direction:f.selectionDirection,scroll:f.scrollTop});
}
function restoreDraftPosition(id){
  const f=el("write"),saved=draftPositions.get(id);
  if(!saved||!f.value||saved.start<0||saved.end>f.value.length||saved.start>saved.end)return;
  // Restore the cursor without focusing or opening a mobile keyboard.
  f.setSelectionRange(saved.start,saved.end,saved.direction);
  f.scrollTop=saved.scroll;
  draftRestoreGuard={id,seq:chatSeq,epoch:sessionEpoch,text:f.value,...saved};
}
function hasDraft(id){return !!drafts.get(id)?.trim();}
function draftPreview(id){
  if(!el("draft-preview").checked)return "Черновик";
  const value=(drafts.get(id)||"").trim().replace(/\s+/g," "),chars=Array.from(value);
  return value?"Черновик: "+chars.slice(0,72).join("")+(chars.length>72?"…":""):"Черновик";
}
function normalizeChatSearch(text){return text.normalize("NFC").toLocaleLowerCase("ru").replace(/ё/g,"е").trim();}
const recentSearchIds=[];let recentSearchOpen=false,recentSearchKey="";
function rememberRecentSearch(id){
  const i=recentSearchIds.indexOf(id);if(i>=0)recentSearchIds.splice(i,1);
  recentSearchIds.unshift(id);if(recentSearchIds.length>8)recentSearchIds.length=8;
}
function paintRecentSearches(){
  const kind=el("dialog-kind").value,matches=recentSearchIds.map(id=>dialogs.find(d=>d.id===id)).filter(d=>d&&(kind==="all"||kind==="group"&&d.id.startsWith("-")||kind==="direct"&&!d.id.startsWith("-")));
  const visible=phase==="linked"&&recentSearchOpen&&!normalizeChatSearch(el("search").value)&&matches.length>0;
  show("recent-search-panel",visible);
  const key=visible?JSON.stringify(matches.map(d=>[d.id,d.title])):"";
  if(key===recentSearchKey)return;recentSearchKey=key;
  const root=el("recent-search-list"),focused=document.activeElement?.dataset?.recentPeer;root.replaceChildren();
  if(visible)for(const d of matches){
    const li=node("li"),b=node("button",d.title,"quiet");b.type="button";b.dataset.recentPeer=d.id;b.title=d.title;
    li.append(b);root.append(li);
  }
  if(visible&&focused)([...root.querySelectorAll("[data-recent-peer]")].find(b=>b.dataset.recentPeer===focused)||el("search")).focus({preventScroll:true});
}
function closeRecentSearches(){recentSearchOpen=false;paintRecentSearches();}
let hiddenDialogAnchor=null;
function rememberHiddenDialogAnchor(){
  const root=el("dialogs");
  if(!matchMedia("(max-width: 640px)").matches||!root.clientHeight)return;
  const offset=root.getBoundingClientRect().top,scroll=root.scrollTop;
  const first=scroll>3?[...root.querySelectorAll("[data-peer]")].find(b=>b.getBoundingClientRect().bottom>offset):null;
  hiddenDialogAnchor={epoch:sessionEpoch,view:dialogViewKey,id:first?.dataset.peer||"",offset:first?first.getBoundingClientRect().top-offset:0,scroll};
}
function restoreHiddenDialogAnchor(){
  const a=hiddenDialogAnchor;hiddenDialogAnchor=null;
  const root=el("dialogs");
  if(!a||a.epoch!==sessionEpoch||a.view!==dialogViewKey||!root.clientHeight||!matchMedia("(max-width: 640px)").matches)return;
  const btn=a.id?[...root.querySelectorAll("[data-peer]")].find(b=>b.dataset.peer===a.id):null;
  if(btn)root.scrollTop+=btn.getBoundingClientRect().top-root.getBoundingClientRect().top-a.offset;
  else root.scrollTop=a.scroll;
}
let globalMessageSession=null;
function globalSearchCurrent(s){return !!s&&globalMessageSession===s&&s.epoch===sessionEpoch&&phase==="linked"&&el("global-message-search").open&&!el("privacy-cover").open;}
function closeGlobalMessageSearch(restore=true){
  const s=globalMessageSession;globalMessageSession=null;s?.controller?.abort();
  if(el("global-message-search").open)el("global-message-search").close();
  el("global-message-query").value="";el("global-message-scope").value="recent";el("global-message-scope-count").textContent="";el("global-message-results").replaceChildren();el("global-result-chat").replaceChildren();show("global-result-chat-label",false);el("global-message-status").textContent="";el("global-message-run").disabled=true;el("global-message-run").textContent="Найти";
  if(restore&&phase==="linked"){
    const target=s?.fromChat&&peer===s.fromChat?el("room-name"):el("global-message-open");
    if(target.getClientRects().length)target.focus({preventScroll:true});
  }
}
function globalSearchTargets(){
  const mode=el("global-message-scope").value;
  const list=mode==="visible"?dialogButtons().map(b=>dialogs.find(d=>d.id===b.dataset.peer)).filter(Boolean):dialogs.filter(d=>mode==="recent"||mode==="favorite"&&favorites.has(d.id));
  return list.slice(0,5).map(d=>({id:d.id,title:d.title}));
}
function globalResultChatFilter(results){
  const select=el("global-result-chat"),counts=new Map();
  for(const x of results){const v=counts.get(x.peer)||{title:x.title,count:0};v.count++;counts.set(x.peer,v);}
  const before=select.value,options=[["all","Все результаты ("+results.length+")"],...[...counts].map(([id,x])=>[id,x.title+" ("+x.count+")"])];
  if(JSON.stringify([...select.options].map(o=>[o.value,o.textContent]))!==JSON.stringify(options)){
    select.replaceChildren(...options.map(([id,label])=>{const o=node("option",label);o.value=id;return o;}));
  }
  show("global-result-chat-label",counts.size>1);
  select.value=counts.size>1&&counts.has(before)?before:"all";
  return select.value;
}
function paintGlobalMessageSearch(){
  const s=globalMessageSession,b=el("global-message-run");
  if(!s||!globalSearchCurrent(s))return;
  const targets=globalSearchTargets();el("global-message-scope-count").textContent=(s.running?"Проверяется чатов: ":"Будет проверено чатов: ")+(s.running?s.targetCount:targets.length);
  b.textContent=s.running?"Остановить":"Найти";
  b.disabled=!s.running&&(!normalizeChatSearch(el("global-message-query").value)||navigator.onLine===false||Date.now()<blockedUntil||!targets.length);
  b.setAttribute("aria-busy",String(s.running));
  el("global-message-status").textContent=s.status;
  const root=el("global-message-results"),chat=globalResultChatFilter(s.results);
  // Dialog synchronization must not replace a result under a pointer or
  // reset the reading position while the user inspects completed results.
  if(s.paintedResults===s.results&&s.paintedCount===s.results.length&&s.paintedChat===chat)return;
  s.paintedResults=s.results;s.paintedCount=s.results.length;s.paintedChat=chat;
  const focus=document.activeElement?.dataset?.globalResult;root.replaceChildren();
  for(const x of s.results){if(chat!=="all"&&x.peer!==chat)continue;const li=node("li"),btn=node("button",undefined,"quiet");btn.type="button";btn.dataset.globalResult=x.peer+":"+x.id;btn.append(node("strong",x.title),node("small",[x.author,x.date].filter(Boolean).join(" · ")),renderResultSnippet(x));li.append(btn);root.append(li);}
  if(focus)([...root.querySelectorAll("[data-global-result]")].find(x=>x.dataset.globalResult===focus)||b).focus({preventScroll:true});
}
function openGlobalMessageSearch(fromChat=false){
  if(phase!=="linked"||!dialogs.length||el("privacy-cover").open||el("global-message-search").open)return;
  closeRecentSearches();globalMessageSession={epoch:sessionEpoch,fromChat:fromChat===true?peer:"",running:false,controller:null,results:[],status:""};
  el("global-message-query").value=fromChat===true?"":el("search").value.slice(0,120);el("global-message-search").showModal();paintGlobalMessageSearch();el("global-message-query").focus();
}
function stopGlobalMessageSearch(clear=false){
  const s=globalMessageSession;if(!s)return;
  s.controller?.abort();s.controller=null;s.running=false;s.run=null;
  if(clear){s.results=[];s.status="";el("global-result-chat").value="all";}else s.status="Поиск остановлен. Найдено: "+s.results.length+".";
  paintGlobalMessageSearch();
}
async function runGlobalMessageSearch(){
  const s=globalMessageSession;if(!s||!globalSearchCurrent(s))return;
  if(s.running){stopGlobalMessageSearch();return;}
  const q=normalizeChatSearch(el("global-message-query").value);
  if(!q||el("global-message-run").disabled)return;
  const targets=globalSearchTargets(),run={};if(!targets.length)return;s.run=run;s.targetCount=targets.length;s.running=true;s.results=[];el("global-result-chat").value="all";s.status="Ищем… 0 / "+targets.length;paintGlobalMessageSearch();
  const current=()=>globalSearchCurrent(s)&&s.run===run;
  let done=0,skipped=0;
  const skippedText=()=>skipped?" · недоступно: "+skipped:"";
  try{
    for(const d of targets){
      if(!current())return;
      const controller=new AbortController();s.controller=controller;const timer=setTimeout(()=>controller.abort(),28000);
      let data;
      try{data=checkedHistory(await api(route(d.id)+"/history","GET",undefined,controller.signal));}
      catch(e){
        if(!current())return;
        // A disappeared conversation should not discard the remaining
        // explicitly selected search targets. Auth, rate limit and network
        // errors still stop the whole bounded scan as before.
        if(e.status!==404)throw e;
        skipped++;s.status="Ищем… "+(done+skipped)+" / "+targets.length+" · найдено "+s.results.length+skippedText();paintGlobalMessageSearch();continue;
      }finally{clearTimeout(timer);}
      if(!current())return;
      for(const m of data.messages.slice(-40).reverse())if([m.text,m.media?.label].some(x=>typeof x==="string"&&normalizeChatSearch(x).includes(q))){const date=m.at?new Date(m.at):null;s.results.push({peer:d.id,id:String(m.id),title:d.title,author:m.out?"Вы":m.sender_name||"",date:localDay(date)?dayFormat.format(date)+" "+dateFormat.format(date):"",...messageResultSnippet(m,q)});}
      done++;s.status="Ищем… "+(done+skipped)+" / "+targets.length+" · найдено "+s.results.length+skippedText();paintGlobalMessageSearch();
    }
    s.status="Проверено чатов: "+done+" · найдено: "+s.results.length+skippedText()+". Только последние сообщения." ;
  }catch(e){
    if(!current())return;
    if(e.status===401){handle(e);return;}
    if(e.status===429&&e.retry){blockedUntil=Date.now()+e.retry*1000;paintSync();}
    s.status="Поиск прерван. Проверено чатов: "+done+" · найдено: "+s.results.length+skippedText()+". Повторите попытку." ;
  }finally{if(current()){s.running=false;s.controller=null;s.run=null;paintGlobalMessageSearch();}}
}
async function chooseGlobalMessage(e){
  const s=globalMessageSession,b=e.target.closest("[data-global-result]");
  if(!b||!globalSearchCurrent(s))return;
  const x=s.results.find(r=>r.peer+":"+r.id===b.dataset.globalResult);if(!x||!dialogs.some(d=>d.id===x.peer))return;
  const epoch=sessionEpoch,cover=privacyEpoch;closeGlobalMessageSearch(false);const task=select(x.peer,true),seq=chatSeq;await task;
  if(epoch!==sessionEpoch||cover!==privacyEpoch||seq!==chatSeq||peer!==x.peer||phase!=="linked"||el("privacy-cover").open)return;
  let target=jumpToMediaMessage(x.id);
  // A global hit comes from the latest page. A selected chat may instead
  // be displaying an older window, in which case selecting it is a no-op.
  // The explicit result click authorizes reloading that chat's latest page.
  if(!target&&historyWindow&&!returningLatest&&!loadingLater){
    await toLatest();
    if(epoch!==sessionEpoch||cover!==privacyEpoch||seq!==chatSeq||peer!==x.peer||phase!=="linked"||el("privacy-cover").open)return;
    target=jumpToMediaMessage(x.id);
  }
  if(!target)notice("Сообщение уже вне загруженной истории.");
  else el("timeline").focus({preventScroll:true});
}
function renderDialogs(){
  paintRecentSearches();
  const term=normalizeChatSearch(el("search").value),tokens=term.split(/\s+/).filter(Boolean);
  const root=el("dialogs"),kind=el("dialog-kind").value;
  // The gateway returns Telegram's marked peer ID: negative chat/channel
  // peers, positive user peers (including bots). Do not guess from titles.
  const eligible=dialogs.filter(d=>kind==="all"||kind==="group"&&d.id.startsWith("-")||kind==="direct"&&!d.id.startsWith("-"));
  const unreadCount=eligible.filter(d=>d.unread>0).length;
  const draftCount=eligible.filter(d=>hasDraft(d.id)).length;
  const favoriteCount=eligible.filter(d=>favorites.has(d.id)).length;
  const failedCount=eligible.filter(d=>pending.get(d.id)?.status==="failed").length;
  const bookmarkCounts=new Map();for(const x of messageBookmarks.values())bookmarkCounts.set(x.peer,(bookmarkCounts.get(x.peer)||0)+1);
  const bookmarkChatCount=eligible.filter(d=>bookmarkCounts.has(d.id)).length;
  for(const b of el("dialog-filters").querySelectorAll("[data-filter]")){
    const f=b.dataset.filter,count=f==="unread"?unreadCount:f==="draft"?draftCount:f==="favorite"?favoriteCount:f==="failed"?failedCount:f==="bookmarks"?bookmarkChatCount:null;
    const label=f==="all"?"Все":f==="unread"?"Новые":f==="favorite"?"★":f==="failed"?"Не подтверждено":f==="bookmarks"?"Закладки":"Черновики";
    if(f==="failed")b.hidden=!failedCount&&dialogFilter!=="failed";
    if(f==="bookmarks")b.hidden=!bookmarkChatCount&&dialogFilter!=="bookmarks";
    b.textContent=label+(count?" ("+count+")":"");
    b.setAttribute("aria-pressed",String(f===dialogFilter));
  }
  const includePreview=el("search-preview").checked;
  const titleMatch=d=>tokens.every(token=>normalizeChatSearch(d.title).includes(token));
  const previewMatch=d=>includePreview&&tokens.every(token=>normalizeChatSearch(d.title+" "+d.preview).includes(token));
  const list=eligible.filter(d=>(titleMatch(d)||previewMatch(d))&&
    (dialogFilter==="all"||dialogFilter==="unread"&&d.unread>0||dialogFilter==="draft"&&hasDraft(d.id)||dialogFilter==="favorite"&&favorites.has(d.id)||dialogFilter==="failed"&&pending.get(d.id)?.status==="failed"||dialogFilter==="bookmarks"&&bookmarkCounts.has(d.id)));
  show("dialog-search-count",!!term);el("dialog-search-count").textContent="Найдено чатов: "+list.length+(includePreview?" · имя и последнее сообщение":" · имя");
  const favoriteFirst=el("favorite-first").checked,unreadFirst=el("unread-first").checked;
  const selectedOptions=Number(kind!=="all")+Number(includePreview)+Number(favoriteFirst)+Number(unreadFirst)+Number(el("enter-send").checked)+Number(el("draft-preview").checked);
  el("list-options").textContent="Настройки"+(selectedOptions?" ("+selectedOptions+")":"");
  if((favoriteFirst||unreadFirst)&&dialogFilter==="all")list.sort((a,b)=>(favoriteFirst?Number(favorites.has(b.id))-Number(favorites.has(a.id)):0)||(unreadFirst?Number(b.unread>0)-Number(a.unread>0):0));
  const now=new Date();
  const key=JSON.stringify([term,kind,includePreview,favoriteFirst,unreadFirst,el("draft-preview").checked,dialogFilter,peer,localDay(now),list.map(d=>[d.id,d.title,d.preview,d.unread,d.at,d.avatar_id,hasDraft(d.id),favorites.has(d.id),pending.get(d.id)?.status||"",bookmarkCounts.get(d.id)||0])]);
  if(key===dialogRenderKey){
    if(peer&&el("draft-preview").checked){const current=[...root.querySelectorAll("[data-peer]")].find(b=>b.dataset.peer===peer)?.querySelector(".draft-indicator");if(current){const value=draftPreview(peer);if(current.textContent!==value)current.textContent=value;}}
    return;
  }
  const view=JSON.stringify([term,kind,includePreview,favoriteFirst,unreadFirst,dialogFilter]),sameView=view===dialogViewKey;
  dialogRenderKey=key;dialogViewKey=view;
  const focus=document.activeElement?.dataset?.peer,starFocus=document.activeElement?.dataset?.favorite,bookmarkFocus=document.activeElement?.dataset?.openBookmarks;
  // The server may reorder recent dialogs on every refresh. Keep the first
  // visible conversation in place unless the user has changed the filter.
  const top=root.getBoundingClientRect().top,oldScroll=root.scrollTop;
  const first=sameView&&oldScroll>3&&root.clientHeight?[...root.querySelectorAll("[data-peer]")].find(b=>b.getBoundingClientRect().bottom>top):null;
  const anchorId=first?.dataset.peer,offset=first?first.getBoundingClientRect().top-top:0;
  forgetPictureNodes(root);root.replaceChildren();
  for(const d of list){
    const li=node("li",undefined,"dialog-row"), btn=node("button",undefined,"dialog-open");
    btn.type="button";btn.dataset.peer=d.id;btn.setAttribute("aria-current",String(d.id===peer));
    btn.append(avatar(d),node("strong",d.title));
    const date=d.at?new Date(d.at):null,stamp=dialogStamp(date,now);
    if(stamp){const time=node("time",stamp,"dialog-time");time.dateTime=date.toISOString();time.title=dayFormat.format(date)+" "+dateFormat.format(date);btn.append(time);}
    if(d.unread>0)btn.append(node("small",String(d.unread),"badge"));
    const foundInPreview=!!term&&includePreview&&!titleMatch(d)&&previewMatch(d);
    const pendingStatus=pending.get(d.id)?.status;
    const pendingLabel=pendingStatus==="failed"?"Отправка не подтверждена":pendingStatus==="sending"?"Отправка…":"";
    btn.append(node("span",foundInPreview?"Последнее: "+d.preview:pendingLabel|| (hasDraft(d.id)?draftPreview(d.id):d.preview||"Нет текста"),"dialog-preview"+(!foundInPreview&&pendingLabel?" pending-indicator":hasDraft(d.id)&&!foundInPreview?" draft-indicator":"")));
    if(pendingLabel)btn.setAttribute("aria-description",pendingLabel);

    if(foundInPreview)btn.title=d.preview;
    const star=node("button",dialogFilter==="bookmarks"?"▣":favorites.has(d.id)?"★":"☆","dialog-star");
    star.type="button";
    if(dialogFilter==="bookmarks"){
      star.dataset.openBookmarks=d.id;star.title="Открыть локальные закладки: "+d.title+" ("+bookmarkCounts.get(d.id)+")";
      star.setAttribute("aria-label",star.title);
    }else{
      star.dataset.favorite=d.id;star.setAttribute("aria-pressed",String(favorites.has(d.id)));
      star.title=(favorites.has(d.id)?"Убрать из избранного: ":"В избранное до выхода: ")+d.title;star.setAttribute("aria-label",star.title);
    }
    li.append(btn,star);root.append(li);
  }
  if(!list.length)root.append(node("li",term?"Ничего не найдено":dialogFilter==="unread"?"Нет непрочитанных чатов":dialogFilter==="draft"?"Нет черновиков":dialogFilter==="favorite"?"Нет избранных чатов. Нажмите ☆ рядом с чатом.":dialogFilter==="failed"?"Нет сообщений с неподтверждённой отправкой.":dialogFilter==="bookmarks"?"Нет чатов с локальными закладками.":"Нет недавних диалогов","fine"));
  const buttons=[...root.querySelectorAll("[data-peer]")];
  if(!sameView)root.scrollTop=0;
  else if(anchorId){const next=buttons.find(b=>b.dataset.peer===anchorId);
    if(next)root.scrollTop+=next.getBoundingClientRect().top-root.getBoundingClientRect().top-offset;
    else root.scrollTop=oldScroll;
  }else if(oldScroll<=3)root.scrollTop=0;
  if(focus)(buttons.find(b=>b.dataset.peer===focus)||el("search")).focus({preventScroll:true});
  else if(bookmarkFocus)([...root.querySelectorAll("[data-open-bookmarks]")].find(b=>b.dataset.openBookmarks===bookmarkFocus)||el("dialog-filters").querySelector('[data-filter="bookmarks"]'))?.focus({preventScroll:true});
  else if(starFocus)(Array.from(root.querySelectorAll("[data-favorite]")).find(b=>b.dataset.favorite===starFocus)||el("dialog-filters").querySelector('[data-filter="favorite"]'))?.focus({preventScroll:true});
}
function browserNotifyAvailable(){return browserSession&&!demo&&phase==="linked"&&globalThis.isSecureContext&&typeof globalThis.Notification==="function"&&typeof Notification.requestPermission==="function";}
function paintBrowserNotifications(){
  const b=el("browser-notify"),available=browserNotifyAvailable();
  show("browser-notify",available);b.disabled=!available||browserNotifyBusy||Notification.permission==="denied";
  b.setAttribute("aria-pressed",String(available&&browserNotifyEnabled));
  b.title=browserNotifyEnabled?"Уведомления включены до выхода · только пока вкладка открыта":available&&Notification.permission==="denied"?"Разрешение можно изменить в настройках браузера":"Уведомления без текста и имён · только пока вкладка открыта";
}
function stopBrowserNotifications(){
  browserNotifyEnabled=false;browserNotifyBusy=false;browserUnreadBaseline=null;
  try{browserNotice?.close();}catch{}browserNotice=null;
}
async function toggleBrowserNotifications(){
  if(!browserNotifyAvailable()||browserNotifyBusy||el("privacy-cover").open)return;
  if(browserNotifyEnabled){stopBrowserNotifications();paintBrowserNotifications();notice("Уведомления браузера выключены.");return;}
  const epoch=sessionEpoch;browserNotifyBusy=true;paintBrowserNotifications();
  try{
    const permission=Notification.permission==="granted"?"granted":await Notification.requestPermission();
    if(epoch!==sessionEpoch||!browserNotifyAvailable()||el("privacy-cover").open)return;
    if(permission!=="granted"){notice("Браузер не разрешил уведомления.");return;}
    browserNotifyEnabled=true;browserUnreadBaseline=null;notice("Уведомления включены до выхода. Вкладка должна оставаться открытой.");
  }catch{if(epoch===sessionEpoch)notice("Этот браузер не поддерживает уведомления вкладки.");}
  finally{if(epoch===sessionEpoch){browserNotifyBusy=false;paintBrowserNotifications();}}
}
function observeBrowserUnread(next){
  if(!browserNotifyEnabled||!browserNotifyAvailable())return;
  if(Notification.permission!=="granted"){stopBrowserNotifications();paintBrowserNotifications();return;}
  const old=browserUnreadBaseline;browserUnreadBaseline=new Map(next.map(d=>[d.id,d.unread]));
  if(!old||!document.hidden||!next.some(d=>old.has(d.id)&&d.unread>old.get(d.id)))return;
  try{browserNotice?.close();browserNotice=new Notification("Telegram",{body:"Есть новые непрочитанные сообщения.",tag:"telegram-browser-unread",silent:true});}
  catch{stopBrowserNotifications();paintBrowserNotifications();}
}
async function refreshBrowserUnread(){
  if(!browserNotifyEnabled||!browserNotifyAvailable()||!document.hidden||bg||busy||navigator.onLine===false||Date.now()<blockedUntil||Date.now()-lastList<15000)return;
  const epoch=sessionEpoch;bg=true;
  try{await listDialogs();}
  catch(e){if(epoch===sessionEpoch&&!e.stale&&(e.status===401||e.status===429))handle(e);}
  finally{if(epoch===sessionEpoch)bg=false;}
}
async function listDialogs(){
  const next=checkedDialogs(await api("dialogs"));observeBrowserUnread(next);dialogs=next;lastList=Date.now();renderDialogs();
  if(peer){const current=dialogs.find(d=>d.id===peer);if(current)paintRoomIdentity(current);else paintChatInfo();}
}
function nearLatest(){const rail=el("timeline");return rail.scrollHeight-rail.scrollTop-rail.clientHeight<65;}
function updateScrollDate(){
  const rail=el("timeline"),b=el("scroll-date-button");
  let key="",label="";
  if(peer&&phase==="linked"&&rail.scrollTop>8&&rail.clientHeight>70){
    const top=rail.getBoundingClientRect().top,items=el("messages").querySelectorAll("[data-message-id]");
    let lo=0,hi=items.length;
    while(lo<hi){const mid=(lo+hi)>>1;if(items[mid].getBoundingClientRect().bottom<=top+5)lo=mid+1;else hi=mid;}
    const dateKey=items[lo]?.dataset.dateKey;
    const original=dateKey&&dayButton(dateKey);
    if(original&&original.getBoundingClientRect().bottom<=top+4){key=dateKey;label=original.textContent;}
  }
  if(b.dataset.dateKey!==key||b.textContent!==label){b.dataset.dateKey=key;b.textContent=label;b.setAttribute("aria-label",label?"Перейти к дате: "+label:"Перейти к дате");}
  show("scroll-date",!!key);
}
function returnJumpTarget(){
  if(!returnJump||returnJump.peer!==peer||returnJump.seq!==chatSeq||returnJump.epoch!==sessionEpoch||phase!=="linked"){returnJump=null;return null;}
  const target=messageEntry(returnJump.id);if(!target)returnJump=null;return target||null;
}
function rememberJumpOrigin(){
  if(!peer||phase!=="linked"||el("privacy-cover").open||returnJumpTarget())return;
  const rail=el("timeline"),top=rail.getBoundingClientRect().top;
  const first=[...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.getBoundingClientRect().bottom>top+2);
  if(first)returnJump={peer,seq:chatSeq,epoch:sessionEpoch,id:first.dataset.messageId,offset:first.getBoundingClientRect().top-top};
}
function returnToJumpOrigin(){
  if(el("privacy-cover").open)return;
  const target=returnJumpTarget();if(!target)return;
  const offset=returnJump.offset;returnJump=null;updateJump();
  const rail=el("timeline");rail.scrollTop+=target.getBoundingClientRect().top-rail.getBoundingClientRect().top-offset;
  rail.focus({preventScroll:true});updateJump();
}
function updateJump(){
  const b=el("jump-latest"),rail=el("timeline");
  const distance=rail.scrollHeight-rail.scrollTop-rail.clientHeight;
  // Keep the return-to-end shortcut available even when no newer messages
  // arrived. Hysteresis prevents layout changes from toggling it repeatedly.
  const showJump=!!peer&&rows.length>0&&(historyWindow||unreadWhileBrowsing>0||distance>(b.hidden?160:65));
  const showLater=!!peer&&historyWindow&&historyForward.length>0;
  const previous=returnJumpTarget(),showReturn=!!previous&&Math.abs(previous.getBoundingClientRect().top-rail.getBoundingClientRect().top-returnJump.offset)>22;
  if(previous&&!showReturn)returnJump=null;
  show("jump-return",showReturn);const showResume=paintReadingResume();show("history-nav",showJump||showLater||showReturn||showResume);show("history-later",showLater);show("jump-latest",showJump);
  el("history-later").disabled=loadingLater||returningLatest;
  updateScrollDate();
  b.disabled=returningLatest||loadingLater;b.textContent=returningLatest?"Загружаем последние сообщения…":!historyWindow&&unreadWhileBrowsing?"↓ Новые сообщения: "+unreadWhileBrowsing:"↓ К последним сообщениям";
}
function toLoadedStart(){
  if(!peer||phase!=="linked"||!rows.length||el("privacy-cover").open)return;
  const rail=el("timeline"),first=rail.querySelector("[data-message-id]");if(!first)return;
  rail.scrollTop=0;rail.focus({preventScroll:true});updateJump();
}
async function toLatest(){
  if(readingResume?.peer===peer){readingResume=null;readingPositions.delete(peer);updateJump();}
  stopSearchScan();
  if(historyWindow){
    if(returningLatest)return;
    const seq=chatSeq;returningLatest=true;updateJump();notice();
    try{await fetchHistory("return");}catch(e){handle(e);}finally{if(seq===chatSeq){returningLatest=false;updateJump();}}
    return;
  }
  el("timeline").scrollTop=el("timeline").scrollHeight;unreadWhileBrowsing=0;updateJump();
}
function rememberReadingPosition(id){
  if(!id)return;
  const rail=el("timeline");
  if(!rail.clientHeight||historyState!=="ready")return;
  if(nearLatest()){if(readingResume?.peer!==id)readingPositions.delete(id);return;}
  const top=rail.getBoundingClientRect().top;
  const first=[...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.getBoundingClientRect().bottom>top);
  if(!first)return;
  readingPositions.delete(id);readingPositions.set(id,{mid:first.dataset.messageId,offset:first.getBoundingClientRect().top-top});
  if(readingPositions.size>64)readingPositions.delete(readingPositions.keys().next().value);
}
function readingAnchor(id){
  const entries=[...el("messages").querySelectorAll("[data-message-id]")],exact=entries.find(n=>n.dataset.messageId===id);
  if(exact)return exact;
  // If a message vanished *inside* the current loaded page, resume at the
  // next actual message. Never pretend an unloaded older ID was found.
  const value=Number(id);
  if(!Number.isSafeInteger(value)||value<Number(entries[0]?.dataset.messageId)||value>Number(entries.at(-1)?.dataset.messageId))return null;
  return entries.find(n=>Number(n.dataset.messageId)>value)||null;
}
function anchorOffsetFor(node,offset){return Math.max(offset,10-node.getBoundingClientRect().height);}
function restoreReadingPosition(id){
  const saved=readingPositions.get(id);if(!saved)return;
  const anchor=readingAnchor(saved.mid);
  if(!anchor){
    if(older&&rows.length&&Number(saved.mid)<rows[0].id){readingResume={peer:id,epoch:sessionEpoch,seq:chatSeq,saved};updateJump();}
    else readingPositions.delete(id);
    return;
  }
  const rail=el("timeline");rail.scrollTop+=anchor.getBoundingClientRect().top-rail.getBoundingClientRect().top-anchorOffsetFor(anchor,saved.offset);
  updateJump();
}
function readingResumeCurrent(r){
  return !!r&&readingResume===r&&r.peer===peer&&r.epoch===sessionEpoch&&r.seq===chatSeq&&phase==="linked";
}
function paintReadingResume(){
  const r=readingResume,b=el("resume-reading"),loading=readingResumeTask?.resume===r&&!!r;
  const loaded=readingResumeCurrent(r)&&!!readingAnchor(r.saved.mid);
  const available=readingResumeCurrent(r)&&(loaded||older&&rows.length>0&&Number(r.saved.mid)<rows[0].id);
  show("resume-reading",!!available||loading);show("resume-reading-dismiss",!!available&&!loading);
  b.disabled=!available||loading||el("privacy-cover").open||returningLatest||loadingLater||!!searchScan||bookmarkPage?.session.seq===chatSeq||mediaPage?.seq===chatSeq||datePage?.seq===chatSeq||unreadLoad?.seq===chatSeq||!loaded&&(el("older").disabled||navigator.onLine===false||Date.now()<blockedUntil);
  b.textContent=loading?"Ищем прежнее место…":loaded?"Продолжить чтение":"Продолжить чтение · раньше";b.setAttribute("aria-busy",String(loading));
  return !!available||loading;
}
async function resumeReadingEarlier(){
  const r=readingResume,b=el("resume-reading");paintReadingResume();
  if(!readingResumeCurrent(r)||b.hidden||b.disabled||el("privacy-cover").open)return;
  const task={resume:r,cover:privacyEpoch};readingResumeTask=task;updateJump();
  try{
    if(!readingAnchor(r.saved.mid))await fetchHistory("older");
    if(!readingResumeCurrent(r)||task.cover!==privacyEpoch||el("privacy-cover").open)return;
    const target=readingAnchor(r.saved.mid);
    if(target){
      readingResume=null;rememberJumpOrigin();const rail=el("timeline");
      rail.scrollTop+=target.getBoundingClientRect().top-rail.getBoundingClientRect().top-anchorOffsetFor(target,r.saved.offset);
      if(!document.activeElement?.closest("input,textarea,select,[contenteditable]"))rail.focus({preventScroll:true});
    }else if(!older||Number(r.saved.mid)>=rows[0]?.id){readingResume=null;readingPositions.delete(peer);notice("Прежнее сообщение вне доступной истории.");}
  }catch(e){if(readingResumeCurrent(r)&&task.cover===privacyEpoch&&!el("privacy-cover").open)handle(e);}
  finally{if(readingResumeTask===task){readingResumeTask=null;updateJump();}}
}
function messageText(text){
  const box=node("div",undefined,"message-text");
  // Only explicit HTTP(S) URLs, never HTML or other schemes. Keep exact text
  // and punctuation, and do not fetch previews or load tracking resources.
  const pattern=/https?:\/\/[^\s<>"'\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]+/gi;
  let offset=0;
  for(const match of text.matchAll(pattern)){
    const start=match.index,raw=match[0];
    if(start&&/[\p{L}\p{N}_:/]/u.test(text[start-1]))continue;
    let visible=raw.replace(/[.,!?;:]+$/,"");
    const pairs=[[")","("],["]","["],["}","{"]];
    for(const [end,begin] of pairs){
      while(visible.endsWith(end)&&visible.split(end).length>visible.split(begin).length)visible=visible.slice(0,-1);
    }
    let url;
    try{url=new URL(visible);}catch{continue;}
    if(!["http:","https:"].includes(url.protocol)||!url.hostname||url.username||url.password||visible.includes("\\"))continue;
    box.append(document.createTextNode(text.slice(offset,start)));
    const link=node("a",visible,"message-link");link.href=url.href;link.target="_blank";
    link.rel="noopener noreferrer";link.referrerPolicy="no-referrer";link.title=url.hostname+" · открыть ссылку";
    box.append(link);offset=start+visible.length;
  }
  box.append(document.createTextNode(text.slice(offset)));return box;
}
function selectedUnreadCount(){return dialogs.find(d=>d.id===peer)?.unread??0;}
function unreadBoundary(){
  if(historyWindow)return null;
  const count=selectedUnreadCount(),incoming=rows.filter(m=>!m.out);
  if(!count||!incoming.length)return null;
  return {id:incoming[Math.max(0,incoming.length-count)].id,count,partial:count>incoming.length};
}
function jumpUnread(){
  const target=el("messages").querySelector(".unread-divider");if(!target)return;
  rememberJumpOrigin();const rail=el("timeline");rail.scrollTop+=target.getBoundingClientRect().top-rail.getBoundingClientRect().top-12;if(!document.activeElement?.closest("input,textarea,select,[contenteditable]"))rail.focus({preventScroll:true});updateJump();
}
function paintUnreadMore(){
  const boundary=unreadBoundary(),button=el("unread-more"),loading=!!unreadLoad&&unreadLoad.seq===chatSeq;
  // The gateway returns up to 40 messages per page; leave room in the
  // 240-message latest window so its unread boundary stays meaningful.
  // The newest page can consist entirely of outgoing messages while the
  // server reports unread incoming messages on an earlier page.
  const missingIncoming=!boundary&&!historyWindow&&selectedUnreadCount()>0&&rows.length>0;
  const available=!!peer&&(!!boundary?.partial||missingIncoming)&&older&&rows.length<=200;
  show("unread-more",available);
  button.textContent=loading?"Загрузка…":missingIncoming?"К непрочитанным: загрузить раньше":"Загрузить раньше";
  button.disabled=!available||loading||bookmarkPage?.session.seq===chatSeq||mediaPage?.seq===chatSeq||datePage?.seq===chatSeq||!!searchScan||el("older").disabled||navigator.onLine===false||Date.now()<blockedUntil;
  button.setAttribute("aria-busy",String(loading));
}
async function loadUnreadEarlier(){
  const button=el("unread-more");if(button.hidden||button.disabled||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const task={peer,seq:chatSeq,epoch:sessionEpoch,cover:privacyEpoch};unreadLoad=task;paintUnreadMore();
  try{
    await fetchHistory("older");
    if(unreadLoad===task&&task.peer===peer&&task.seq===chatSeq&&task.epoch===sessionEpoch&&task.cover===privacyEpoch&&!el("privacy-cover").open)jumpUnread();
  }catch(e){if(unreadLoad===task&&task.peer===peer&&task.seq===chatSeq&&task.epoch===sessionEpoch)handle(e);}
  finally{if(unreadLoad===task){unreadLoad=null;paintUnreadMore();}}
}
function paintHistoryState(){
  paintReadingResume();paintUnreadMore();paintMediaMore();paintDayMore();paintBookmarkMore();
  const offline=navigator.onLine===false,waiting=Date.now()<blockedUntil;
  const label=!peer?"Откройте диалог, чтобы увидеть историю.":historyState==="loading"?"Загружаем историю…":historyState==="error"?(offline?"Нет сети. История не загружена.":waiting?"Сервер просит подождать.":"Не удалось загрузить историю."):"Нет сообщений";
  el("blank").textContent=label;show("blank",!rows.length);
  show("retry-history",!!peer&&!rows.length&&historyState==="error");
  el("retry-history").disabled=offline||waiting||historyState==="loading";
}
function sameMessageGroup(previous,m,date,unread){
  if(!previous||unread?.id===m.id||previous.out!==m.out||!date||!localDay(date))return false;
  const earlier=previous.at?new Date(previous.at):null;
  if(!earlier||localDay(earlier)!==localDay(date))return false;
  const gap=date-earlier;
  if(gap<0||gap>120000)return false;
  // Incoming messages are grouped only with a real matching sender ID; names
  // alone are not identities, and missing sender IDs must remain separate.
  return m.out||!!m.sender&&m.sender===previous.sender&&m.sender_name===previous.sender_name;
}
function selectedTextValue(){
  return rows.filter(m=>m.text&&selectedMessages.has(String(m.id))).map(m=>m.text).join("\n\n");
}
function shareSelectedText(){
  if(!selectionMode||selectionBusy||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const value=selectedTextValue();if(!canShareMessage(value))return;
  shareMessageText(value);
}
function setSelectionExtras(open){
  el("selection-bar").classList.toggle("selection-more-open",!!open);el("selection-more").setAttribute("aria-expanded",String(!!open));
}
function paintSelection(){
  const loaded=new Set(rows.filter(m=>m.text).map(m=>String(m.id)));
  for(const id of selectedMessages)if(!loaded.has(id))selectedMessages.delete(id);
  if(!selectionAnchor||!loaded.has(selectionAnchor)||!selectedMessages.has(selectionAnchor)){selectionAnchor=null;rangeArmed=false;}
  const range=el("selection-range");range.disabled=!selectionMode||selectionBusy||!selectionAnchor;range.textContent=rangeArmed?"Выберите конец":"Диапазон";range.setAttribute("aria-pressed",String(rangeArmed));
  show("selection-bar",selectionMode);el("selection-count").textContent="Выбрано: "+selectedMessages.size;el("selection-copy").disabled=!selectionMode||!selectedMessages.size||selectionBusy;el("selection-export").disabled=el("selection-copy").disabled;el("selection-copy-meta").disabled=el("selection-copy").disabled;el("selection-quote").disabled=el("selection-copy").disabled;el("selection-all").disabled=!selectionMode||!loaded.size||selectionBusy;
  const shareAvailable=selectionMode&&selectedMessages.size>0&&canShareMessage(selectedTextValue());show("selection-share",!!shareAvailable);el("selection-share").disabled=!shareAvailable||selectionBusy;
  const all=loaded.size>0&&loaded.size===selectedMessages.size;el("selection-all").textContent=all?"Снять":"Все";el("selection-all").setAttribute("aria-label",all?"Снять все отметки":"Выбрать все загруженные текстовые сообщения");
  el("select-messages").setAttribute("aria-pressed",String(selectionMode));
  for(const b of el("messages").querySelectorAll("[data-select-message]")){
    const selected=selectedMessages.has(b.dataset.selectMessage);b.setAttribute("aria-pressed",String(selected));b.textContent=selected?"☑":"☐";b.closest("[data-message-id]")?.classList.toggle("message-selected",selected);
  }
}
function resetSelection(){setSelectionExtras(false);selectionEpoch++;selectionMode=false;selectionBusy=false;selectionAnchor=null;rangeArmed=false;selectedMessages.clear();paintSelection();}
function setSelection(active){
  if(!peer||phase!=="linked")return;
  if(active){setSelectionExtras(false);selectionEpoch++;selectionMode=true;selectionAnchor=null;rangeArmed=false;selectedMessages.clear();setChatTools(false);}else resetSelection();
  renderMessages({anchor:true});paintSelection();
}
function toggleAllSelected(){
  if(!selectionMode||selectionBusy||!peer||phase!=="linked")return;
  const ids=rows.filter(m=>m.text).map(m=>String(m.id)),all=ids.length>0&&ids.every(id=>selectedMessages.has(id));
  selectedMessages.clear();selectionAnchor=null;rangeArmed=false;if(!all)ids.forEach(id=>selectedMessages.add(id));paintSelection();
}
function chooseSelectedMessage(id,extend=false){
  if(!selectionMode||selectionBusy||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const ids=rows.filter(m=>m.text).map(m=>String(m.id)),i=ids.indexOf(id),anchor=ids.indexOf(selectionAnchor);
  if(i<0)return;
  if((extend||rangeArmed)&&anchor>=0&&selectedMessages.has(selectionAnchor)){
    for(const selected of ids.slice(Math.min(i,anchor),Math.max(i,anchor)+1))selectedMessages.add(selected);
    selectionAnchor=id;
  }else if(selectedMessages.has(id)){selectedMessages.delete(id);selectionAnchor=null;}
  else{selectedMessages.add(id);selectionAnchor=id;}
  rangeArmed=false;paintSelection();
}
function armSelectionRange(){
  if(!selectionMode||selectionBusy||!selectionAnchor||!selectedMessages.has(selectionAnchor)||el("privacy-cover").open)return;
  rangeArmed=!rangeArmed;paintSelection();
}
function messageTranscriptValue(m){
  const date=m.at?new Date(m.at):null,when=localDay(date)?dayFormat.format(date)+" "+dateFormat.format(date):"Дата не указана";
  const name=m.out?"Вы":m.sender_name||"Отправитель не указан";
  return "["+when+"] "+name+"\n"+m.text;
}
function selectedTranscriptValue(){
  return rows.filter(m=>selectedMessages.has(String(m.id))&&m.text).map(messageTranscriptValue).join("\n\n");
}
function exportSelection(){
  if(!selectionMode||selectionBusy||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const value=selectedTranscriptValue();if(!value)return;
  const url=URL.createObjectURL(new Blob([value],{type:"text/plain;charset=utf-8"})),a=node("a");a.href=url;a.download="telegram-selected.txt";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
  notice("Выбранные сообщения переданы браузеру как TXT.");
}
async function copySelection(withMeta=false){
  if(!selectionMode||selectionBusy||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const value=withMeta?selectedTranscriptValue():selectedTextValue();if(!value)return;
  const epoch=selectionEpoch,seq=chatSeq;selectionBusy=true;paintSelection();let ok=false;
  try{
    if(navigator.clipboard?.writeText)try{await navigator.clipboard.writeText(value);ok=true;}catch{}
    if(epoch!==selectionEpoch||seq!==chatSeq||el("privacy-cover").open)return;
    if(!ok)ok=fallbackCopy(value);
    el("copy-status").textContent=ok?"Выбранные сообщения скопированы.":"Буфер обмена недоступен.";
    if(ok){setSelection(false);notice("Выбранные сообщения скопированы.");}else notice("Не удалось скопировать выбранные сообщения.");
  }finally{if(epoch===selectionEpoch){selectionBusy=false;paintSelection();}}
}
function renderMessages({anchor=false,forceBottom=false}={}){
  messagePress=null;
  if(messageMenu&&!rows.some(m=>String(m.id)===messageMenu.id))closeMessageMenu(false);
  const rail=el("timeline"), root=el("messages"), pos=rail.scrollTop, height=rail.scrollHeight;
  const focusedMenu=root.dataset.renderedPeer===peer&&root.contains(document.activeElement)?document.activeElement?.dataset?.messageMenu:null;root.dataset.renderedPeer=peer;
  const wasBottom=height-pos-rail.clientHeight<65;
  const anchorNode=anchor?[...root.querySelectorAll("[data-message-id]")].find(n=>n.getBoundingClientRect().bottom>rail.getBoundingClientRect().top):null;
  const anchorId=anchorNode?.dataset.messageId,anchorOffset=anchorNode?anchorNode.getBoundingClientRect().top-rail.getBoundingClientRect().top:0;
  forgetPictureNodes(root);root.replaceChildren();
  const now=new Date(),unread=unreadBoundary();lastRenderedDay=localDay(now);renderedUnreadCount=selectedUnreadCount();let previousDay="",previousMessage=null,previousEntry=null;
  show("jump-unread",!!unread);el("jump-unread").textContent=unread?"К непрочитанным ("+unread.count+")":"К непрочитанным";
  for(const m of rows){
    const date=m.at?new Date(m.at):null,dateKey=localDay(date);
    if(dateKey&&dateKey!==previousDay){
      const separator=node("li",undefined,"day-divider"),stamp=node("time",calendarLabel(date,now));
      stamp.dateTime=dateKey;stamp.title=dayFormat.format(date);
      const jump=node("button",undefined,"quiet");jump.type="button";jump.dataset.dayJump=dateKey;jump.setAttribute("aria-haspopup","dialog");jump.setAttribute("aria-label","Перейти к дате "+dayFormat.format(date));jump.append(stamp);
      separator.append(jump);root.append(separator);
      previousDay=dateKey;
    }
    if(unread&&m.id===unread.id){
      const label=unread.partial?"Непрочитанных больше, чем загружено":"Непрочитанные сообщения";
      root.append(node("li",label,"unread-divider"));
    }
    const entry=node("li",undefined,m.out?"mine":"");
    entry.dataset.messageId=String(m.id);if(dateKey)entry.dataset.dateKey=dateKey;
    const grouped=sameMessageGroup(previousMessage,m,date,unread);
    if(grouped){entry.classList.add("group-next");previousEntry?.classList.add("group-before");}
    if(m.text&&!m.media&&!/[\r\n]/.test(m.text))entry.classList.add("inline-meta");
    previousMessage=m;previousEntry=entry;
    const attribution=m.out?"Вы":m.sender_name||"";
    const showSender=!!(!m.out&&!grouped&&m.sender_name&&(peer.startsWith("-")||m.sender!==peer));
    if(showSender){
      let hash=0;for(const c of m.sender)hash=(hash*31+c.charCodeAt(0))>>>0;
      const title=node(m.sender?"button":"div",m.sender_name,"message-sender"+(m.sender?" sender-"+hash%6:""));
      if(m.sender){title.type="button";title.dataset.searchAuthorMessage=String(m.id);title.setAttribute("aria-label","Фильтр автора: "+m.sender_name);title.title="Найти загруженные сообщения этого автора";}
      title.dir="auto";entry.append(title);
    }
    if(m.media?.image_id)entry.append(photoPreview(m));
    if(m.text)entry.append(messageText(m.text));
    if(m.media){
      const name=m.media.label||"Вложение";
      if(m.media.download){
        const b=node("button","↓ "+name,"quiet");b.type="button";b.dataset.file=String(m.id);entry.append(b);
        if(audioExtension(name)){const play=node("button","▶ Прослушать","quiet");play.type="button";play.dataset.audio=String(m.id);entry.append(play);}
        else if(videoExtension(name)){const play=node("button","▶ Смотреть","quiet");play.type="button";play.dataset.video=String(m.id);entry.append(play);}
        else if(textExtension(name)){const read=node("button","▤ Открыть текст","quiet");read.type="button";read.dataset.textPreview=String(m.id);entry.append(read);}
        else if(!m.media.label||normalizeChatSearch(m.media.label)==="вложение"){const play=node("button","▶ Проверить медиа","quiet");play.type="button";play.dataset.mediaPreview=String(m.id);entry.append(play);}
      }else entry.append(node("small",name+" · просмотр в Telegram"));
    }
    const time=dateKey?dateFormat.format(date):"";
    const meta=node("div",undefined,"message-meta");
    const stamp=node("small");
    if(attribution&&!showSender)stamp.append(node("span",attribution+(time?" · ":""),"sr-only"));
    if(time&&dateKey){const clock=node("time",time,"message-clock");clock.dateTime=date.toISOString();clock.title=dayFormat.format(date)+" "+dateFormat.format(date);stamp.append(clock);}
    meta.append(stamp);if(messageBookmarks.has(bookmarkKey(String(m.id)))){const mark=node("span","★","message-bookmark-mark");mark.title="Локальная закладка";mark.setAttribute("aria-label","Локальная закладка");meta.append(mark);}
    if(m.text||m.media?.image_id||m.media?.download){
      const menu=node("button","⋯","quiet message-copy");menu.type="button";menu.dataset.messageMenu=String(m.id);
      menu.title="Действия сообщения · ↑ ↓, Home, End";menu.setAttribute("aria-label","Действия сообщения");menu.setAttribute("aria-keyshortcuts","ArrowUp ArrowDown Home End ContextMenu Shift+F10");menu.setAttribute("aria-haspopup","dialog");meta.append(menu);
    }
    if(m.text){
      if(selectionMode){const check=node("button","☐","quiet message-select");check.type="button";check.dataset.selectMessage=String(m.id);check.setAttribute("aria-label","Выбрать текст сообщения");check.setAttribute("aria-pressed","false");check.title="Выбрать сообщение · Shift + щелчок — диапазон";meta.append(check);}
    }
    entry.append(meta);root.append(entry);
  }
  paintHistoryState();show("older",!!peer&&older);
  show("history-limit",!!peer&&historyWindow);
  const nextAnchor=anchorId?readingAnchor(anchorId):null;
  if(nextAnchor)rail.scrollTop+=nextAnchor.getBoundingClientRect().top-rail.getBoundingClientRect().top-anchorOffsetFor(nextAnchor,anchorOffset);
  else rail.scrollTop=anchor?Math.max(0,pos+rail.scrollHeight-height):(forceBottom||wasBottom?rail.scrollHeight:pos);
  if(forceBottom||wasBottom&&!anchor)unreadWhileBrowsing=0;updateJump();
  updateMessageSearch(false);paintPhotoViewer();paintDownloadButtons();paintMediaBrowser();paintChatInfo();paintDayPicker();paintSelection();paintBookmarks();
  if(focusedMenu&&!document.querySelector("dialog[open]")&&!el("privacy-cover").open)(messageEntry(focusedMenu)?.querySelector("[data-message-menu]")||rail).focus({preventScroll:true});
}
function fallbackCopy(text,parent=document.body){
  if(el("privacy-cover").open)return false;
  const helper=node("textarea",undefined,"clipboard-helper"),focused=document.activeElement;
  helper.value=text;helper.readOnly=true;helper.setAttribute("aria-hidden","true");
  parent.append(helper);helper.focus({preventScroll:true});helper.select();
  try{return document.execCommand("copy")===true;}
  catch{return false;}
  finally{helper.remove();if(focused?.isConnected)focused.focus({preventScroll:true});}
}
async function copyMessage(button,withMeta=false,fragment=""){
  if(phase!=="linked"||!peer||el("privacy-cover").open)return;
  const m=rows.find(row=>String(row.id)===button.dataset.copy);
  if(!m?.text||fragment&&!m.text.includes(fragment))return;
  const value=fragment|| (withMeta?messageTranscriptValue(m):m.text),success=fragment?"Фрагмент скопирован.":withMeta?"Сообщение с датой и автором скопировано.":"Текст скопирован.";
  const epoch=sessionEpoch,seq=chatSeq,coverEpoch=privacyEpoch;let copied=false;
  button.disabled=true;
  try{
    if(navigator.clipboard?.writeText){
      try{await navigator.clipboard.writeText(value);copied=true;}catch{}
    }
    if(epoch!==sessionEpoch||seq!==chatSeq||coverEpoch!==privacyEpoch||el("privacy-cover").open)return;
    if(!copied)copied=fallbackCopy(value);
    if(copied){
      el("copy-status").textContent=success;notice(success);button.textContent="✓";
      button.title="Скопировано";button.setAttribute("aria-label","Текст скопирован");
      setTimeout(()=>{if(button.isConnected){button.textContent="⧉";button.title="Копировать";button.setAttribute("aria-label","Копировать текст сообщения");}},1500);
    }else{
      notice("Буфер обмена недоступен. Выделите текст сообщения вручную.");
    }
  }finally{if(button.isConnected)button.disabled=false;}
}
let messageMenu=null,messagePress=null,messageClickGuard=null;
const messageMenuMedia=[[".photo-preview","▣ Открыть фото"],["[data-file]","↓ Скачать"],["[data-audio]","▶ Прослушать"],["[data-video]","▶ Смотреть"],["[data-text-preview]","▤ Открыть текст"],["[data-media-preview]","▶ Проверить медиа"]];
function messageEntry(id){return [...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.dataset.messageId===id);}
function closeMessageMenu(restore=true){
  const id=messageMenu?.id;messageMenu=null;messagePress=null;
  const dialog=el("message-actions");if(dialog.open)dialog.close();el("message-actions-list").replaceChildren();
  if(restore&&id)messageEntry(id)?.querySelector("[data-message-menu]")?.focus({preventScroll:true});
}
function canShareMessage(text){
  if(!text||typeof navigator.share!=="function")return false;
  try{return typeof navigator.canShare!=="function"||navigator.canShare({text});}catch{return false;}
}
function shareMessageText(text){
  if(!canShareMessage(text)||el("privacy-cover").open)return;
  const epoch=sessionEpoch,seq=chatSeq,coverEpoch=privacyEpoch;
  try{
    const task=navigator.share({text});
    Promise.resolve(task).catch(e=>{if(epoch===sessionEpoch&&seq===chatSeq&&coverEpoch===privacyEpoch&&!el("privacy-cover").open&&e?.name!=="AbortError")notice("Не удалось открыть системное меню. Можно скопировать текст.");});
  }catch(e){if(epoch===sessionEpoch&&seq===chatSeq&&coverEpoch===privacyEpoch&&!el("privacy-cover").open&&e?.name!=="AbortError")notice("Не удалось открыть системное меню. Можно скопировать текст.");}
}
function messageUrls(id){
  const entry=messageEntry(id);if(!entry)return [];
  return [...new Set([...entry.querySelectorAll(".message-link")].map(a=>a.href).filter(href=>href.startsWith("http://")||href.startsWith("https://")))];
}
async function copyMessageUrls(id){
  if(!peer||phase!=="linked"||el("privacy-cover").open)return;
  const links=messageUrls(id);if(!links.length)return;
  const epoch=sessionEpoch,seq=chatSeq,coverEpoch=privacyEpoch,value=links.join("\n");
  const current=()=>epoch===sessionEpoch&&seq===chatSeq&&coverEpoch===privacyEpoch&&!el("privacy-cover").open&&JSON.stringify(messageUrls(id))===JSON.stringify(links);
  let copied=false;
  if(navigator.clipboard?.writeText)try{await navigator.clipboard.writeText(value);copied=true;}catch{}
  if(!current())return;
  if(!copied)copied=fallbackCopy(value);
  const status=copied?(links.length===1?"Ссылка скопирована.":"Скопировано ссылок: "+links.length):"Буфер обмена недоступен.";
  el("copy-status").textContent=status;notice(status);
}
function messageSelectedFragment(id){
  const body=messageEntry(id)?.querySelector(".message-text"),selection=getSelection();
  if(!body||!selection||selection.rangeCount!==1||selection.isCollapsed)return "";
  const range=selection.getRangeAt(0);
  if(!body.contains(range.startContainer)||!body.contains(range.endContainer))return "";
  const text=range.toString(),source=rows.find(m=>String(m.id)===id)?.text;
  return text.trim()&&source?.includes(text)&&text!==source?text:"";
}
function openMessageMenu(id){
  if(!peer||phase!=="linked"||el("privacy-cover").open)return;
  const m=rows.find(row=>String(row.id)===id),entry=messageEntry(id);if(!m||!entry)return;
  const fragment=messageSelectedFragment(id);closeMessageMenu(false);const root=el("message-actions-list");
  const action=(kind,label)=>{const b=node("button",label,"quiet");b.type="button";b.dataset.messageAction=kind;root.append(b);return b;};
  action("bookmark",messageBookmarks.has(bookmarkKey(id))?"☆ Убрать закладку":"★ Закладка до выхода");
  if(authorKey(m))action("author","Сообщения этого автора");
  if(m.text){action("copy","⧉ Копировать текст");action("copy-meta","⧉ Копировать с датой и автором");if(fragment)action("copy-fragment","⧉ Копировать выделенное");const links=messageUrls(id);if(links.length)action("copy-urls",links.length===1?"⧉ Копировать ссылку":"⧉ Копировать ссылки ("+links.length+")");action("quote","❝ Вставить цитату текстом");if(fragment)action("quote-fragment","❝ Цитата выделенного");action("select","☐ Выбрать сообщение");if(canShareMessage(m.text))action("share","↗ Поделиться текстом");}
  for(const [selector,label] of messageMenuMedia){const b=entry.querySelector(selector);if(b&&!b.disabled)action(selector,label);}
  if(!root.childElementCount){notice("Вложение пока недоступно.");return;}
  messageMenu={id,epoch:sessionEpoch,seq:chatSeq,fragment,source:fragment?m.text:""};el("message-actions").showModal();root.firstElementChild.focus();
}
function formatPlainQuote(m){
  const author=m.out?"Вы":String(m.sender_name||"").replace(/[\r\n]+/g," ").trim();
  return (author?author+":\n":"")+m.text.replace(/\r\n?/g,"\n").split("\n").map(line=>"> "+line).join("\n");
}
function insertPlainQuotes(messages){
  if(!peer||phase!=="linked"||el("privacy-cover").open||!messages.length)return false;
  if(busy){notice("Дождитесь завершения отправки и повторите вставку цитаты.");return false;}
  const f=el("write"),p=f.selectionEnd??f.value.length,left=f.value.slice(0,p);
  const quote=messages.map(formatPlainQuote).join("\n\n");
  const block=(left&&!left.endsWith("\n")?"\n\n":"")+quote+"\n\n";
  if(f.value.length+block.length>f.maxLength){notice("Цитата не помещается в сообщение. Скопируйте нужную часть текста.");return false;}
  applyDraftInsertion(f,block,p,p);f.focus({preventScroll:true});f.setSelectionRange(p+block.length,p+block.length);return true;
}
function insertPlainQuote(m){return insertPlainQuotes([m]);}
function quoteSelection(){
  if(!selectionMode||selectionBusy||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const items=rows.filter(m=>selectedMessages.has(String(m.id))&&m.text);
  if(items.length&&insertPlainQuotes(items)){setSelection(false);el("write").focus({preventScroll:true});}
}
function messageMenuAction(e){
  const b=e.target.closest("[data-message-action]"),saved=messageMenu;if(!b||!saved)return;
  const {id,epoch,seq}=saved,kind=b.dataset.messageAction;
  if(epoch!==sessionEpoch||seq!==chatSeq||!peer||phase!=="linked"){closeMessageMenu(false);return;}
  const m=rows.find(row=>String(row.id)===id);
  if(!m){closeMessageMenu(false);return;}
  if(kind==="author"&&authorKey(m)){closeMessageMenu(false);searchMessageAuthor(id);return;}
  if(kind==="bookmark"){closeMessageMenu(false);toggleBookmark(id);renderMessages({anchor:true});messageEntry(id)?.querySelector("[data-message-menu]")?.focus({preventScroll:true});return;}
  if((kind==="copy"||kind==="copy-meta")&&m.text){b.dataset.copy=id;closeMessageMenu();void copyMessage(b,kind==="copy-meta");return;}
  if(kind==="copy-fragment"){
    closeMessageMenu();
    if(saved.fragment&&saved.source===m.text&&!el("privacy-cover").open){b.dataset.copy=id;void copyMessage(b,false,saved.fragment);}
    else notice("Выделенный фрагмент изменился. Выберите его ещё раз.");
    return;
  }
  if(kind==="copy-urls"){closeMessageMenu();void copyMessageUrls(id);return;}
  if(kind==="quote"&&m.text){closeMessageMenu(false);insertPlainQuote(m);return;}
  if(kind==="quote-fragment"){
    closeMessageMenu(false);
    if(saved.fragment&&saved.source===m.text&&!el("privacy-cover").open)insertPlainQuote({...m,text:saved.fragment});
    else notice("Выделенный фрагмент изменился. Выберите его ещё раз.");return;
  }
  if(kind==="share"&&m.text){closeMessageMenu();shareMessageText(m.text);return;}
  if(kind==="select"&&m.text){closeMessageMenu();if(!selectionMode)setSelection(true);selectedMessages.add(id);selectionAnchor=id;rangeArmed=false;paintSelection();messageEntry(id)?.querySelector("[data-select-message]")?.focus({preventScroll:true});return;}
  const valid=messageMenuMedia.some(([selector])=>selector===kind),target=valid&&messageEntry(id)?.querySelector(kind);
  closeMessageMenu();if(target&&!target.disabled)target.click();
}
let bookmarkClearUndo=null;
function bookmarkKey(id){return JSON.stringify([peer,id]);}
function chatBookmarks(){return [...messageBookmarks.values()].filter(x=>x.peer===peer);}
function toggleBookmark(id){
  if(!peer||phase!=="linked"||!rows.some(m=>String(m.id)===id)||el("privacy-cover").open)return;
  const key=bookmarkKey(id);
  if(messageBookmarks.has(key))messageBookmarks.delete(key);
  else{messageBookmarks.set(key,{peer,id});if(messageBookmarks.size>64)messageBookmarks.delete(messageBookmarks.keys().next().value);}
  renderDialogs();
}
function closeBookmarks(restore=true){
  bookmarkSession=null;bookmarkRenderKey="";bookmarkClearUndo=null;el("bookmarks-clear").textContent="Очистить закладки этого чата";
  if(el("message-bookmarks").open)el("message-bookmarks").close();
  el("bookmarks-list").replaceChildren();el("bookmarks-status").textContent="";el("bookmarks-query").value="";el("bookmarks-load-status").textContent="";paintBookmarkMore();
  if(restore&&peer)el("room-name").focus({preventScroll:true});
}
function paintBookmarkMore(){
  const b=el("bookmarks-load-older"),latest=el("bookmarks-load-latest"),loading=bookmarkPage?.session.seq===chatSeq;
  const open=el("message-bookmarks").open&&bookmarkSession?.peer===peer;
  const missingEarlier=rows.length&&chatBookmarks().some(x=>Number(x.id)<rows[0].id);
  const missingLater=rows.length&&chatBookmarks().some(x=>Number(x.id)>rows.at(-1).id);
  const available=!!open&&!!missingEarlier&&older,latestAvailable=!!open&&!!missingLater&&historyWindow;
  const blocked=loading||returningLatest||loadingLater||unreadLoad?.seq===chatSeq||mediaPage?.seq===chatSeq||datePage?.seq===chatSeq||!!searchScan||el("older").disabled||navigator.onLine===false||Date.now()<blockedUntil;
  show("bookmarks-load-older",!!open&&(available||loading&&bookmarkPage.kind==="older"));
  show("bookmarks-load-latest",!!open&&(latestAvailable||loading&&bookmarkPage.kind==="return"));
  b.disabled=!available||blocked;latest.disabled=!latestAvailable||blocked;
  b.textContent=loading&&bookmarkPage.kind==="older"?"Загружаем историю…":rows.length>200?"Перейти в более раннюю историю":"Загрузить более ранние закладки";
  b.title=rows.length>200?"Окно истории сдвинется; закладки останутся.":"";
  latest.textContent=loading&&bookmarkPage.kind==="return"?"Загружаем последние сообщения…":"К последним закладкам";
  latest.title="Загрузить последние сообщения; окно истории сменится, закладки останутся.";
  b.setAttribute("aria-busy",String(loading&&bookmarkPage.kind==="older"));latest.setAttribute("aria-busy",String(loading&&bookmarkPage.kind==="return"));
}
async function loadBookmarkEarlier(kind="older"){
  const b=el(kind==="return"?"bookmarks-load-latest":"bookmarks-load-older"),session=bookmarkSession;
  if(!["older","return"].includes(kind)||b.hidden||b.disabled||!session||phase!=="linked"||el("privacy-cover").open)return;
  const task={session,kind};bookmarkPage=task;paintHistoryState();el("bookmarks-load-status").textContent="";
  const current=()=>bookmarkPage===task&&bookmarkSession===session&&session.peer===peer&&session.seq===chatSeq&&session.epoch===sessionEpoch&&el("message-bookmarks").open&&!el("privacy-cover").open;
  try{
    await fetchHistory(kind);
    if(current())el("bookmarks-load-status").textContent=(kind==="return"?"Последние":"Предыдущие")+" сообщения загружены. Закладки обновлены.";
  }catch(e){
    if(current()){
      if(e.status===401)handle(e);
      else{if(e.status===429&&e.retry)blockedUntil=Date.now()+e.retry*1000;el("bookmarks-load-status").textContent="Не удалось загрузить сообщения. Повторите попытку.";paintSync();}
    }
  }finally{if(bookmarkPage===task){bookmarkPage=null;paintHistoryState();}}
}
function paintBookmarks(){
  if(!el("message-bookmarks").open)return;
  if(!bookmarkSession||bookmarkSession.peer!==peer||bookmarkSession.seq!==chatSeq||bookmarkSession.epoch!==sessionEpoch||phase!=="linked"){closeBookmarks(false);return;}
  paintBookmarkMore();const q=normalizeChatSearch(el("bookmarks-query").value),ids=new Set(chatBookmarks().map(x=>x.id)),loaded=rows.filter(m=>ids.has(String(m.id))).reverse();
  const filtered=loaded.filter(m=>!q||[m.text,m.media?.label,m.sender_name,m.out?"Вы":""].some(value=>typeof value==="string"&&normalizeChatSearch(value).includes(q)));
  const items=filtered.map(m=>{const date=m.at?new Date(m.at):null,chars=Array.from(m.text||m.media?.label||(m.media?.image_id?"Фото":"Вложение")),snippet=q?messageResultSnippet(m,q):{text:chars.slice(0,100).join("")+(chars.length>100?"…":""),hitStart:-1,hitEnd:-1};return {id:String(m.id),meta:[m.out?"Вы":m.sender_name||"",localDay(date)?dayFormat.format(date)+" "+dateFormat.format(date):""].filter(Boolean).join(" · "),...snippet};});
  const loadedIds=new Set(loaded.map(item=>String(item.id))),missing=q?[]:[...ids].filter(id=>!loadedIds.has(id));
  const undo=bookmarkClearUndo?.session===bookmarkSession&&!ids.size?bookmarkClearUndo:null;
  const key=JSON.stringify([q,loaded.length,ids.size,items,missing,undo?.items.length||0]);if(key===bookmarkRenderKey)return;bookmarkRenderKey=key;
  const root=el("bookmarks-list"),focused=document.activeElement?.dataset?.bookmarkMessage,removeFocus=document.activeElement?.dataset?.removeBookmark;root.replaceChildren();
  el("bookmarks-status").textContent=(q?"Найдено "+items.length+" · ":"")+"Загружено "+loaded.length+" из "+ids.size+" закладок";
  el("bookmarks-clear").disabled=!ids.size&&!undo;el("bookmarks-clear").textContent=undo?"Вернуть закладки ("+undo.items.length+")":"Очистить закладки этого чата";
  const appendRow=(id,main)=>{
    const li=node("li",undefined,"bookmark-row"),remove=node("button","×","quiet bookmark-remove");
    remove.type="button";remove.dataset.removeBookmark=id;remove.setAttribute("aria-label","Убрать локальную закладку · сообщение "+id);remove.title="Убрать локальную закладку";
    li.append(main,remove);root.append(li);
  };
  for(const item of items){
    const b=node("button",undefined,"quiet");b.type="button";b.dataset.bookmarkMessage=item.id;b.append(node("small",item.meta),renderResultSnippet(item));appendRow(item.id,b);
  }
  for(const id of missing){
    const label=node("span",undefined,"bookmark-unloaded");label.append(node("strong","Сообщение вне загруженной истории"),node("small","ID "+id));appendRow(id,label);
  }
  if(q&&!items.length)root.append(node("li","В загруженных закладках ничего не найдено.","fine"));
  if(focused)([...root.querySelectorAll("[data-bookmark-message]")].find(b=>b.dataset.bookmarkMessage===focused)||el("bookmarks-close")).focus({preventScroll:true});
  else if(removeFocus)([...root.querySelectorAll("[data-remove-bookmark]")].find(b=>b.dataset.removeBookmark===removeFocus)||root.querySelector("[data-remove-bookmark]")||el("bookmarks-close")).focus({preventScroll:true});
}
function openBookmarks(){
  if(!peer||phase!=="linked"||el("privacy-cover").open||!chatBookmarks().length)return;
  closeChatInfo(false);bookmarkSession={peer,seq:chatSeq,epoch:sessionEpoch};bookmarkRenderKey="";el("bookmarks-query").value="";el("message-bookmarks").showModal();paintBookmarks();el("bookmarks-close").focus();
}
function chooseBookmark(e){
  const remove=e.target.closest("[data-remove-bookmark]");
  if(remove){
    const id=remove.dataset.removeBookmark;
    if(!el("message-bookmarks").open||!bookmarkSession||bookmarkSession.peer!==peer||bookmarkSession.seq!==chatSeq||bookmarkSession.epoch!==sessionEpoch||phase!=="linked"||el("privacy-cover").open||!messageBookmarks.has(bookmarkKey(id)))return;
    messageBookmarks.delete(bookmarkKey(id));renderDialogs();renderMessages({anchor:true});paintBookmarks();return;
  }
  const id=e.target.closest("[data-bookmark-message]")?.dataset.bookmarkMessage;
  if(!id||!bookmarkSession||bookmarkSession.peer!==peer||bookmarkSession.seq!==chatSeq||bookmarkSession.epoch!==sessionEpoch||!messageBookmarks.has(bookmarkKey(id))||!rows.some(m=>String(m.id)===id))return;
  closeBookmarks(false);jumpToMediaMessage(id);messageEntry(id)?.querySelector("[data-message-menu]")?.focus({preventScroll:true});
}
function clearChatBookmarks(){
  if(!bookmarkSession||bookmarkSession.peer!==peer||bookmarkSession.seq!==chatSeq||bookmarkSession.epoch!==sessionEpoch||phase!=="linked"||!el("message-bookmarks").open||el("privacy-cover").open)return;
  const items=chatBookmarks(),undo=bookmarkClearUndo;
  if(undo?.session===bookmarkSession&&!items.length){
    if(messageBookmarks.size+undo.items.length>64){notice("Не хватает места для восстановления закладок.");return;}
    for(const x of undo.items)messageBookmarks.set(bookmarkKey(x.id),x);
    bookmarkClearUndo=null;
  }else if(items.length){
    bookmarkClearUndo={session:bookmarkSession,items};for(const x of items)messageBookmarks.delete(bookmarkKey(x.id));
  }else return;
  renderDialogs();renderMessages({anchor:true});paintBookmarks();
}
function mediaRecords(){
  const entries=new Map(Array.from(el("messages").querySelectorAll("[data-message-id]")).map(n=>[n.dataset.messageId,n]));
  return rows.map(m=>{
    const categories=[],links=entries.get(String(m.id))?.querySelectorAll(".message-link");
    if(m.media?.image_id)categories.push("photo");else if(m.media){
      categories.push("file");
      if(audioExtension(m.media.label))categories.push("audio");
      else if(videoExtension(m.media.label))categories.push("video");
    }
    if(links?.length)categories.push("link");
    const key=m.media?.image_id?"photo:"+peer+":"+m.id+":"+m.media.image_id:"";
    const photoState=!key?"":pictureCache.get(key)?"ready":pictureCache.has(key)?"unavailable":pictureJobs.has(key)?"loading":"missing";
    const label=m.media?.label||(m.media?.image_id?"Фото":m.media?"Вложение":links?.[0]?.textContent||"");
    const date=m.at?new Date(m.at):null;
    return {id:String(m.id),categories,label,photoKey:photoState==="ready"?key:"",photoState,links:Array.from(links||[],n=>({href:n.href,label:n.textContent})),download:!!m.media?.download,preview:m.media?.download?(audioExtension(label)?"audio":videoExtension(label)?"video":textExtension(label)?"text-preview":!m.media.label||normalizeChatSearch(m.media.label)==="вложение"?"media-preview":""):"",day:localDay(date)?dayFormat.format(date):"",month:localDay(date)?localDay(date).slice(0,-3):"unknown",monthLabel:localDay(date)?mediaMonthFormat.format(date):"Без даты",searchText:[label,m.text,m.sender_name,...Array.from(links||[],n=>n.textContent)].filter(Boolean).join(" ")};
  }).filter(item=>item.categories.length).reverse();
}
function paintMediaMonths(records){
  const select=el("media-month"),counts=new Map();
  for(const item of records){
    const row=counts.get(item.month)||{label:item.monthLabel,count:0};row.count++;counts.set(item.month,row);
  }
  const monthKeys=[...counts.keys()].sort((a,b)=>a==="unknown"?1:b==="unknown"?-1:b.localeCompare(a));
  const options=[["all","Все месяцы"],...monthKeys.map(key=>[key,counts.get(key).label+" ("+counts.get(key).count+")"])];
  const previous=select.value;
  if(JSON.stringify([...select.options].map(o=>[o.value,o.textContent]))!==JSON.stringify(options)){
    select.replaceChildren(...options.map(([key,label])=>{const o=node("option",label);o.value=key;return o;}));
  }
  select.value=options.some(([key])=>key===previous)?previous:"all";
  select.disabled=options.length<2;
  return select.value;
}
function paintMediaMore(){
  const button=el("media-load-older"),loading=mediaPage?.seq===chatSeq;
  const available=el("media-browser").open&&!!peer&&older&&rows.length<=200;
  show("media-load-older",available);
  button.disabled=!available||loading||bookmarkPage?.session.seq===chatSeq||unreadLoad?.seq===chatSeq||datePage?.seq===chatSeq||!!searchScan||el("older").disabled||navigator.onLine===false||Date.now()<blockedUntil;
  button.textContent=loading?"Загружаем историю…":"Загрузить предыдущие сообщения";
  button.setAttribute("aria-busy",String(!!loading));
}
async function loadMediaEarlier(){
  const button=el("media-load-older");
  if(button.hidden||button.disabled||phase!=="linked"||!peer||el("privacy-cover").open)return;
  const task={peer,seq:chatSeq,epoch:sessionEpoch};mediaPage=task;paintMediaMore();el("media-load-status").textContent="";
  try{await fetchHistory("older");}
  catch(e){
    if(mediaPage===task&&task.peer===peer&&task.seq===chatSeq&&task.epoch===sessionEpoch){
      if(e.status===401)handle(e);
      else{if(e.status===429&&e.retry)blockedUntil=Date.now()+e.retry*1000;
        if(el("media-browser").open)el("media-load-status").textContent="Не удалось загрузить предыдущие сообщения. Повторите попытку.";
        paintSync();
      }
    }
  }finally{
    if(mediaPage===task){mediaPage=null;paintMediaMore();paintUnreadMore();}
  }
}
function catalogVisibleLinks(){
  if(!el("media-browser").open||mediaFilter!=="link"||el("privacy-cover").open)return [];
  return [...new Set([...el("media-list").querySelectorAll("a[data-catalog-link]")].map(a=>a.href).filter(href=>href.startsWith("http://")||href.startsWith("https://")))];
}
function paintMediaBulkCopy(){
  const b=el("media-copy-all-links"),links=catalogVisibleLinks(),busy=mediaBulkCopy?.copyEpoch===mediaCopyEpoch;
  show("media-copy-all-links",links.length>0);b.disabled=!links.length||busy;
  b.textContent="Копировать ссылки ("+links.length+")";b.setAttribute("aria-busy",String(!!busy));
}
async function copyCatalogLinks(){
  const b=el("media-copy-all-links");if(b.hidden||b.disabled||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const links=catalogVisibleLinks();if(!links.length)return;
  const task={epoch:sessionEpoch,seq:chatSeq,copyEpoch:mediaCopyEpoch},value=links.join("\n");
  mediaBulkCopy=task;paintMediaBulkCopy();let ok=false;
  const current=()=>mediaBulkCopy===task&&task.epoch===sessionEpoch&&task.seq===chatSeq&&task.copyEpoch===mediaCopyEpoch&&el("media-browser").open&&!el("privacy-cover").open&&JSON.stringify(catalogVisibleLinks())===JSON.stringify(links);
  try{
    if(navigator.clipboard?.writeText)try{await navigator.clipboard.writeText(value);ok=true;}catch{}
    if(!current())return;
    if(!ok)ok=fallbackCopy(value,el("media-browser"));
    mediaCopyStatus(ok?"Скопировано ссылок: "+links.length:"Буфер обмена недоступен. Можно копировать ссылки по одной.");
  }finally{
    if(mediaBulkCopy===task){mediaBulkCopy=null;paintMediaBulkCopy();}
  }
}
function catalogPhotoBatchCandidates(){
  if(!el("media-browser").open||mediaFilter!=="photo"||el("privacy-cover").open)return [];
  return [...el("media-list").querySelectorAll('[data-catalog-action="photo-load"]')].filter(b=>!b.disabled).slice(0,6);
}
function paintMediaPhotoBatch(){
  const button=el("media-load-photo-batch"),count=catalogPhotoBatchCandidates().length;
  const loading=el("media-browser").open&&mediaFilter==="photo"&&!!el("media-list").querySelector('[data-catalog-action="photo-load"][aria-busy="true"]');
  show("media-load-photo-batch",count>1||loading);button.disabled=count<2||loading||navigator.onLine===false;
  button.textContent=loading?"Загружаем превью…":"Загрузить превью ("+count+")";button.setAttribute("aria-busy",String(loading));
}
function loadCatalogPhotoBatch(){
  const button=el("media-load-photo-batch");
  if(button.hidden||button.disabled||!peer||phase!=="linked"||el("privacy-cover").open)return;
  const records=new Map(mediaRecords().map(m=>[m.id,m]));
  const candidates=catalogPhotoBatchCandidates().map(b=>b.dataset.catalogId);
  for(const id of candidates){
    const target=messageEntry(id)?.querySelector(".photo-preview");if(records.get(id)?.photoState==="missing"&&target)queuePicture(target);
  }
  paintMediaBrowser();
}
function paintMediaBrowser(){
  if(!el("media-browser").open)return;
  paintMediaMore();const term=normalizeChatSearch(el("media-query").value);
  const records=mediaRecords(),month=paintMediaMonths(records);
  const items=records.filter(item=>(month==="all"||item.month===month)&&(!term||term.split(/\s+/).every(word=>normalizeChatSearch(item.searchText).includes(word))));
  const matches=items.filter(item=>mediaFilter==="all"||item.categories.includes(mediaFilter)),order=el("media-order").value;
  if(order==="oldest")matches.reverse();
  const key=JSON.stringify([mediaFilter,term,month,order,items,!!downloadTask,navigator.onLine]);if(key===mediaRenderKey){paintMediaBulkCopy();paintMediaPhotoBatch();return;}mediaRenderKey=key;
  for(const b of el("media-filters").querySelectorAll("[data-media-filter]")){
    const f=b.dataset.mediaFilter, count=f==="all"?items.length:items.filter(item=>item.categories.includes(f)).length;
    const name={all:"Все",photo:"Фото",file:"Файлы",link:"Ссылки",audio:"Аудио",video:"Видео"}[f];
    b.textContent=name+" ("+count+")";b.setAttribute("aria-pressed",String(f===mediaFilter));
  }
  el("media-count").textContent=matches.length+" · только в загруженной истории";
  const root=el("media-list"),focused=document.activeElement?.dataset?.mediaMessage,activeAction=document.activeElement?.dataset?.catalogAction,activeId=document.activeElement?.dataset?.catalogId,activeLink=document.activeElement?.dataset?.catalogLink,activeCopyLink=document.activeElement?.dataset?.catalogCopyLink;root.replaceChildren();
  root.classList.toggle("photo-grid",mediaFilter==="photo");
  for(const item of matches){
    const li=node("li"),b=node("button",undefined,"quiet");
    b.type="button";b.dataset.mediaMessage=item.id;
    const type=item.categories.map(x=>({photo:"Фото",file:"Вложение",link:"Ссылка",audio:"Аудио",video:"Видео"})[x]).join(" · ");
    if(mediaFilter==="photo"&&!item.photoKey){
      const preview=node("span",undefined,"catalog-photo");
      preview.append(node("span",item.photoState==="unavailable"?"Превью недоступно":item.photoState==="loading"?"Загружаем превью…":"Фото ещё не загружено","catalog-photo-fallback"));b.append(preview);
    }
    b.append(node("strong",item.label||type),node("small",[type,item.day].filter(Boolean).join(" · ")));
    li.append(b);
    if(mediaFilter==="photo"&&!item.photoKey&&item.photoState!=="unavailable"){
      const actions=node("div",undefined,"catalog-actions"),load=node("button",item.photoState==="loading"?"Загрузка…":"Загрузить превью","quiet");
      load.type="button";load.dataset.catalogAction="photo-load";load.dataset.catalogId=item.id;load.disabled=item.photoState==="loading"||navigator.onLine===false;
      load.setAttribute("aria-label","Загрузить превью "+item.label);load.setAttribute("aria-busy",String(item.photoState==="loading"));actions.append(load);li.append(actions);
    }
    if(item.photoKey){
      const actions=node("div",undefined,"catalog-actions"),photo=node("button","▣ Открыть фото","quiet");
      photo.type="button";photo.dataset.catalogAction="photo";photo.dataset.catalogId=item.id;
      photo.setAttribute("aria-label","Открыть фото "+item.label);actions.append(photo);
      if(mediaFilter==="photo"){
        const url=pictureCache.get(item.photoKey);
        if(url){const img=node("img");img.src=url;img.alt="";img.loading="lazy";img.decoding="async";photo.replaceChildren(img);photo.classList.add("catalog-photo");}
        b.setAttribute("aria-label","К сообщению: "+item.label);li.prepend(actions);
      }else li.append(actions);
    }
    if(item.download){
      const actions=node("div",undefined,"catalog-actions");
      const action=(kind,label)=>{const button=node("button",label,"quiet");button.type="button";button.dataset.catalogAction=kind;button.dataset.catalogId=item.id;button.disabled=!!downloadTask;button.setAttribute("aria-label",label+" "+item.label);actions.append(button);};
      if(item.preview)action(item.preview,item.preview==="audio"?"▶ Прослушать":item.preview==="video"?"▶ Смотреть":item.preview==="text-preview"?"▤ Открыть текст":"▶ Проверить");
      action("file","↓ Скачать");li.append(actions);
    }
    if(item.links.length){
      const actions=node("div",undefined,"catalog-links");
      for(const [i,entry] of item.links.entries()){
        const link=node("a",entry.label,"catalog-link");link.href=entry.href;link.target="_blank";
        link.rel="noopener noreferrer";link.referrerPolicy="no-referrer";link.title=entry.href;
        const key=item.id+":"+i,row=node("div",undefined,"catalog-link-row");
        link.dataset.catalogLink=key;link.setAttribute("aria-label","Открыть ссылку "+entry.href);
        const copy=node("button","⧉","quiet catalog-copy-link");copy.type="button";copy.dataset.catalogCopyLink=key;
        copy.setAttribute("aria-label","Копировать ссылку "+entry.href);copy.title="Копировать ссылку";
        row.append(link,copy);actions.append(row);
      }
      li.append(actions);
    }
    root.append(li);
  }
  if(!matches.length)root.append(node("li",term||month!=="all"?"В загруженных вложениях ничего не найдено.":"В загруженной истории ничего нет.","fine"));
  paintMediaBulkCopy();paintMediaPhotoBatch();
  if(focused||activeAction||activeLink||activeCopyLink)([...root.querySelectorAll("[data-media-message],[data-catalog-action],[data-catalog-link],[data-catalog-copy-link]")].find(b=>!b.disabled&&(focused?b.dataset.mediaMessage===focused:activeLink?b.dataset.catalogLink===activeLink:activeCopyLink?b.dataset.catalogCopyLink===activeCopyLink:b.dataset.catalogAction===activeAction&&b.dataset.catalogId===activeId))||el("media-query")).focus({preventScroll:true});
}
let dayPickerPeer="",dayPickerKey="",dayPickerOrigin="";
function loadedDays(){
  const days=new Map();
  for(const m of rows){const d=m.at?new Date(m.at):null,key=localDay(d);if(!key)continue;
    const prior=days.get(key);if(prior)prior.count++;else days.set(key,{key,label:dayFormat.format(d),count:1});}
  return [...days.values()].sort((a,b)=>b.key.localeCompare(a.key));
}
function dayButton(key){return [...el("messages").querySelectorAll("[data-day-jump]")].find(b=>b.dataset.dayJump===key);}
function closeDayPicker(restore=true){
  const origin=dayPickerOrigin;dayPickerPeer="";dayPickerKey="";dayPickerOrigin="";
  const dialog=el("day-picker");if(dialog.open)dialog.close();el("day-picker-list").replaceChildren();el("day-load-status").textContent="";paintDayMore();
  if(restore&&peer)(!el("scroll-date").hidden&&el("scroll-date-button").dataset.dateKey===origin?el("scroll-date-button"):dayButton(origin)||el("room-name")).focus({preventScroll:true});
}
function paintDayMore(){
  const b=el("day-load-older"),loading=datePage?.seq===chatSeq;
  const available=el("day-picker").open&&dayPickerPeer===peer&&!!peer&&older&&rows.length<=200;
  show("day-load-older",available);
  b.disabled=!available||loading||unreadLoad?.seq===chatSeq||mediaPage?.seq===chatSeq||!!searchScan||el("older").disabled||navigator.onLine===false||Date.now()<blockedUntil;
  b.textContent=loading?"Загружаем даты…":"Загрузить более ранние даты";
  b.setAttribute("aria-busy",String(!!loading));
}
async function loadDayEarlier(){
  const b=el("day-load-older");
  if(b.hidden||b.disabled||!peer||phase!=="linked"||el("privacy-cover").open||dayPickerPeer!==peer)return;
  const task={peer,seq:chatSeq,epoch:sessionEpoch};datePage=task;paintDayMore();el("day-load-status").textContent="";
  try{await fetchHistory("older");}
  catch(e){
    if(datePage===task&&task.peer===peer&&task.seq===chatSeq&&task.epoch===sessionEpoch){
      if(e.status===401)handle(e);
      else{if(e.status===429&&e.retry)blockedUntil=Date.now()+e.retry*1000;
        if(el("day-picker").open&&dayPickerPeer===peer)el("day-load-status").textContent="Не удалось загрузить более ранние даты. Повторите попытку.";
        paintSync();
      }
    }
  }finally{if(datePage===task){datePage=null;paintDayMore();paintUnreadMore();paintMediaMore();}}
}
function paintDayPicker(){
  if(!el("day-picker").open)return;
  if(!peer||dayPickerPeer!==peer||phase!=="linked"){closeDayPicker(false);return;}
  paintDayMore();const days=loadedDays(),key=JSON.stringify(days);if(key===dayPickerKey)return;dayPickerKey=key;
  const root=el("day-picker-list"),focused=document.activeElement?.dataset?.pickDay;root.replaceChildren();
  for(const item of days){
    const b=node("button",undefined,"quiet");b.type="button";b.dataset.pickDay=item.key;
    b.append(node("strong",item.label),node("small","Сообщений: "+item.count));root.append(b);
  }
  if(!days.length)root.append(node("p","Нет загруженных дат.","fine"));
  if(focused)([...root.querySelectorAll("[data-pick-day]")].find(b=>b.dataset.pickDay===focused)||el("day-picker-close")).focus({preventScroll:true});
}
function openDayPicker(origin=""){
  if(!peer||phase!=="linked"||el("privacy-cover").open||!loadedDays().length)return;
  dayPickerPeer=peer;dayPickerOrigin=origin;dayPickerKey="";el("day-picker").showModal();paintDayPicker();
  ([...el("day-picker-list").querySelectorAll("[data-pick-day]")].find(b=>b.dataset.pickDay===origin)||el("day-picker-list").firstElementChild||el("day-picker-close")).focus();
}
function jumpToDay(key){
  if(dayPickerPeer!==peer||!peer||phase!=="linked"){closeDayPicker(false);return;}
  const target=dayButton(key);closeDayPicker(false);if(!target)return;
  rememberJumpOrigin();const rail=el("timeline");target.focus({preventScroll:true});rail.scrollTop+=target.getBoundingClientRect().top-rail.getBoundingClientRect().top-8;updateJump();
}
let chatInfoPeer="",chatInfoStatsKey="",revealDialogOnBack=null;
function paintChatInfo(){
  if(!el("chat-info").open)return;
  if(!peer||chatInfoPeer!==peer||phase!=="linked"){closeChatInfo(false);return;}
  const d=dialogs.find(x=>x.id===peer),name=el("room-name").textContent;
  el("chat-info-name").textContent=name;
  const favorite=el("chat-info-favorite"),starred=favorites.has(peer);favorite.disabled=!d;favorite.setAttribute("aria-pressed",String(starred));favorite.textContent=starred?"★ Убрать из избранного":"☆ В избранное до выхода";
  el("chat-info-reveal").disabled=!d;
  const date=d?.at?new Date(d.at):null;
  el("chat-info-last").textContent=localDay(date)?"Последнее сообщение: "+dayFormat.format(date)+" "+dateFormat.format(date):"";
  const records=mediaRecords(),counts=[["Сообщений загружено",rows.length],["Фото",records.filter(m=>m.categories.includes("photo")).length,"photo"],["Файлы",records.filter(m=>m.categories.includes("file")).length,"file"],["Ссылки",records.reduce((sum,m)=>sum+m.links.length,0),"link"],["Аудио",records.filter(m=>m.categories.includes("audio")).length,"audio"],["Видео",records.filter(m=>m.categories.includes("video")).length,"video"]];
  if(d)counts.unshift(["Непрочитанных",d.unread]);
  const bookmarked=chatBookmarks().length;show("chat-info-bookmarks",bookmarked>0);el("chat-info-bookmarks").textContent="Локальные закладки ("+bookmarked+")";el("chat-info-date").disabled=!loadedDays().length;el("chat-info-start").disabled=!rows.length;el("chat-info-end").disabled=!rows.length||returningLatest||loadingLater;el("chat-info-prev").disabled=!adjacentChatId(-1);el("chat-info-next").disabled=!adjacentChatId(1);el("chat-info-unread-prev").disabled=!nextUnreadChatId(-1);el("chat-info-unread-next").disabled=!nextUnreadChatId();const root=el("chat-info-stats"),key=JSON.stringify(counts);
  if(key===chatInfoStatsKey)return;chatInfoStatsKey=key;
  const focused=document.activeElement?.dataset?.chatMediaKind;root.replaceChildren();
  for(const [label,count,kind] of counts){
    const dd=node("dd");
    if(kind){const b=node("button",String(count),"quiet chat-media-count");b.type="button";b.dataset.chatMediaKind=kind;b.setAttribute("aria-label",label+": "+count+" · открыть загруженные");dd.append(b);}
    else dd.textContent=String(count);
    root.append(node("dt",label),dd);
  }
  if(focused)([...root.querySelectorAll("[data-chat-media-kind]")].find(b=>b.dataset.chatMediaKind===focused)||el("chat-info-close")).focus({preventScroll:true});
}
function favoriteChatFromInfo(){
  if(!el("chat-info").open||chatInfoPeer!==peer||phase!=="linked"||el("privacy-cover").open||!dialogs.some(d=>d.id===peer))return;
  if(favorites.has(peer))favorites.delete(peer);else favorites.add(peer);
  renderDialogs();paintChatInfo();
}
function revealChatInList(){
  if(!el("chat-info").open||chatInfoPeer!==peer||phase!=="linked"||el("privacy-cover").open||!dialogs.some(d=>d.id===peer))return;
  revealDialogOnBack={id:peer,epoch:sessionEpoch};
  closeChatInfo(false);dialogFilter="all";el("dialog-kind").value="all";el("search").value="";closeRecentSearches();renderDialogs();navigateBack();
}
function closeChatInfo(restore=true){
  const dialog=el("chat-info");chatInfoPeer="";chatInfoStatsKey="";if(dialog.open)dialog.close();
  el("chat-info-name").textContent="";el("chat-info-last").textContent="";el("chat-info-stats").replaceChildren();
  if(restore&&peer)el("room-name").focus({preventScroll:true});
}
function openChatInfo(){
  if(!peer||phase!=="linked"||el("privacy-cover").open)return;
  chatInfoPeer=peer;const dialog=el("chat-info");if(!dialog.open)dialog.showModal();
  paintChatInfo();el("chat-info-close").focus();
}
function mediaCopyStatus(value){el("media-copy-status").textContent=value;show("media-copy-status",!!value);}
async function copyCatalogLink(button){
  if(!el("media-browser").open||!peer||phase!=="linked"||button.disabled)return;
  const key=button.dataset.catalogCopyLink,split=key?.split(":");if(!split||split.length!==2)return;
  const [id,index]=split,item=mediaRecords().find(m=>m.id===id),link=item?.links[Number(index)];
  const anchor=[...el("media-list").querySelectorAll("[data-catalog-link]")].find(a=>a.dataset.catalogLink===key);
  if(!link||!anchor||anchor.href!==link.href)return;
  const href=anchor.href,epoch=sessionEpoch,seq=chatSeq,copyEpoch=mediaCopyEpoch;button.disabled=true;let ok=false;
  try{
    if(navigator.clipboard?.writeText)try{await navigator.clipboard.writeText(href);ok=true;}catch{}
    if(epoch!==sessionEpoch||seq!==chatSeq||copyEpoch!==mediaCopyEpoch||!el("media-browser").open)return;
    if(!ok)ok=fallbackCopy(href,el("media-browser"));
    mediaCopyStatus(ok?"Ссылка скопирована.":"Буфер обмена недоступен. Можно открыть ссылку и скопировать адрес браузера.");
  }finally{if(button.isConnected)button.disabled=false;}
}
function closeMediaBrowser(restoreFocus=true){
  mediaCopyEpoch++;const dialog=el("media-browser");if(dialog.open)dialog.close();
  el("media-list").replaceChildren();paintMediaBulkCopy();paintMediaPhotoBatch();el("media-list").classList.remove("photo-grid");el("media-count").textContent="Только загруженная история.";el("media-load-status").textContent="";paintMediaMore();mediaCopyStatus("");
  mediaFilter="all";mediaRenderKey="";el("media-query").value="";el("media-month").replaceChildren();el("media-order").value="newest";
  if(restoreFocus&&peer)el("chat-media").focus({preventScroll:true});
}
function openMediaBrowser(filter="all"){
  if(!peer||phase!=="linked"||el("privacy-cover").open)return;
  const dialog=el("media-browser");if(!dialog.open)dialog.showModal();
  mediaFilter=["all","photo","file","link","audio","video"].includes(filter)?filter:"all";mediaRenderKey="";el("media-query").value="";el("media-month").replaceChildren();el("media-order").value="newest";mediaCopyStatus("");paintMediaBrowser();el("media-browser-close").focus();
}
function returnViewerCatalog(kind){
  const s=kind==="photo"?photoCatalogReturn:kind==="audio"?audioCatalogReturn:textCatalogReturn;
  if(!s||s.epoch!==sessionEpoch||s.seq!==chatSeq||s.peer!==peer||phase!=="linked"||!el(kind+"-viewer").open||el("privacy-cover").open)return;
  const id=viewerMessageId(kind)||s.id;
  if(kind==="photo")closePhotoViewer(false);else if(kind==="audio")closeAudioViewer(false);else closeTextViewer(false);openMediaBrowser(s.filter);
  el("media-query").value=s.query;el("media-month").value=s.month;el("media-order").value=s.order||"newest";paintMediaBrowser();
  const buttons=[...el("media-list").querySelectorAll(kind==="photo"?'[data-catalog-action="photo"]':kind==="audio"?'[data-catalog-action="audio"],[data-catalog-action="video"],[data-catalog-action="media-preview"]':'[data-catalog-action="text-preview"]')];
  const target=buttons.find(b=>b.dataset.catalogId===id)||buttons.find(b=>b.dataset.catalogId===s.id);
  if(target){target.scrollIntoView({block:"nearest"});target.focus({preventScroll:true});}
}
function viewerMessageId(kind){
  if(!peer||phase!=="linked")return "";
  const id=kind==="photo"?String(rows.find(m=>m.media?.image_id&&"photo:"+peer+":"+m.id+":"+m.media.image_id===viewerKey)?.id||""):kind==="audio"?audioMid:textMid;
  return id&&messageEntry(id)?id:"";
}
function paintViewerJumps(){
  for(const kind of ["photo","audio","text"])el(kind+"-jump-message").disabled=!viewerMessageId(kind)||el("privacy-cover").open;
}
function jumpFromViewer(kind){
  const id=viewerMessageId(kind),button=el(kind+"-jump-message");
  if(!id||button.disabled||!el(kind+"-viewer").open||el("privacy-cover").open)return;
  if(kind==="photo")closePhotoViewer(false);else if(kind==="audio")closeAudioViewer(false);else closeTextViewer(false);
  const target=jumpToMediaMessage(id);
  target?.querySelector(kind==="photo"?".photo-preview":kind==="audio"?"[data-audio],[data-video],[data-media-preview]":"[data-text-preview]")?.focus({preventScroll:true});
  paintViewerJumps();
}
function jumpToMediaMessage(id){
  closeMediaBrowser();
  const rail=el("timeline"),target=Array.from(el("messages").querySelectorAll("[data-message-id]")).find(n=>n.dataset.messageId===id);
  if(!target)return;
  rememberJumpOrigin();const r=rail.getBoundingClientRect(),t=target.getBoundingClientRect();
  rail.scrollTop+=t.top-r.top-(rail.clientHeight-t.height)/2;updateJump();
  target.classList.add("media-jump");setTimeout(()=>target.classList.remove("media-jump"),1800);return target;
}
function jumpToMatch(){
  if(messageMatch===null)return;
  const rail=el("timeline"),target=Array.from(el("messages").children).find(n=>n.dataset.messageId===messageMatch);
  if(!target)return;
  rememberJumpOrigin();const r=rail.getBoundingClientRect(),t=target.getBoundingClientRect();
  rail.scrollTop+=t.top-r.top-(rail.clientHeight-t.height)/2;updateJump();
}
function paintSearchScan(active){
  paintUnreadMore();
  const available=active&&(older||!!searchScan);
  for(const id of ["search-older","message-results-earlier"]){
    const button=el(id);show(id,available&&(id==="search-older"||el("message-results").open));
    button.textContent=searchScan?"Остановить":"Искать раньше";
    button.disabled=!searchScan&&(!older||bookmarkPage?.session.seq===chatSeq||unreadLoad?.seq===chatSeq||mediaPage?.seq===chatSeq||datePage?.seq===chatSeq||navigator.onLine===false||Date.now()<blockedUntil);
    button.setAttribute("aria-busy",String(!!searchScan));
  }
  el("message-results-progress").textContent=el("message-results").open?(searchScan?"Ищем раньше… "+searchScan.pages+" / 5":searchScanResult):"";
}
function stopSearchScan(){
  if(!searchScan)return;
  searchScan=null;searchScanResult="";updateMessageSearch(false);
}
async function searchEarlier(source="chat"){
  if(searchScan){stopSearchScan();return;}
  const term=normalizeChatSearch(el("message-query").value),kind=el("message-kind").value,author=el("message-author").value,day=el("message-date").value;
  if((!term&&kind==="all"&&author==="all"&&day==="all")||!peer||!older||phase!=="linked"||el("privacy-cover").open||bookmarkPage?.session.seq===chatSeq||unreadLoad?.seq===chatSeq||mediaPage?.seq===chatSeq||datePage?.seq===chatSeq||navigator.onLine===false||Date.now()<blockedUntil)return;
  const scan={source,seq:chatSeq,term,kind,author,day,pages:0};searchScan=scan;searchScanResult="";updateMessageSearch(false);
  try{
    for(let i=0;i<5&&older&&searchScan===scan&&chatSeq===scan.seq;i++){
      const first=rows[0]?.id;
      await fetchHistory("older");if(searchScan!==scan||chatSeq!==scan.seq)return;
      scan.pages++;updateMessageSearch(false);
      const found=messageMatches.filter(id=>Number(id)<first).at(-1);
      if(found){messageMatch=found;searchScanResult="Найдено раньше.";updateMessageSearch(true);return;}
      if(rows[0]?.id===first)break;
    }
    if(searchScan===scan)searchScanResult=older?"За "+scan.pages+" страниц совпадений нет. Можно искать дальше.":"Достигнуто начало истории.";
  }catch(e){if(searchScan===scan&&chatSeq===scan.seq){searchScanResult="Поиск прервался. Повторите попытку.";handle(e);}}
  finally{if(searchScan===scan){searchScan=null;updateMessageSearch(false);}}
}
function highlightCurrentMessage(query){
  const root=el("messages");
  for(const mark of root.querySelectorAll("mark.message-search-hit")){const parent=mark.parentNode;mark.replaceWith(document.createTextNode(mark.textContent));parent?.normalize();}
  if(!query||!messageMatch)return;
  const current=[...root.querySelectorAll("[data-message-id]")].find(n=>n.dataset.messageId===messageMatch),body=current?.querySelector(".message-text");if(!body)return;
  // Match the same NFC/case/ё folding as the search list, including a
  // decomposed accent or a phrase spanning an existing literal URL.
  const parts=[],walker=document.createTreeWalker(body,NodeFilter.SHOW_TEXT);
  while(walker.nextNode())parts.push(walker.currentNode);
  const text=body.textContent,folded=text.normalize("NFC").toLocaleLowerCase("ru").replace(/ё/g,"е");
  if(!folded.includes(query))return;
  let offsets=null;
  if(folded.length!==text.length||/[\uD800-\uDFFF]|\p{M}/u.test(text)){
    const chars=resultSegmenter?Array.from(resultSegmenter.segment(text),x=>x.segment):Array.from(text.matchAll(/\P{M}\p{M}*|\p{M}+/gu),x=>x[0]);
    offsets=[{fold:0,raw:0}];
    for(const ch of chars){const prev=offsets.at(-1);offsets.push({fold:prev.fold+ch.normalize("NFC").toLocaleLowerCase("ru").replace(/ё/g,"е").length,raw:prev.raw+ch.length});}
    if(offsets.at(-1).fold!==folded.length)return;
  }
  const ranges=[];let cursor=0,g=0;
  while(cursor<folded.length){
    const i=folded.indexOf(query,cursor);if(i<0)break;cursor=i+query.length;
    let start=i,end=cursor;
    if(offsets){while(g+1<offsets.length&&offsets[g+1].fold<=i)g++;start=offsets[g].raw;let j=g+1;while(j<offsets.length&&offsets[j].fold<cursor)j++;end=offsets[Math.min(j,offsets.length-1)].raw;}
    const last=ranges.at(-1);if(last&&start<last[1])last[1]=Math.max(last[1],end);else ranges.push([start,end]);
  }
  // Split only text nodes; keep original anchors, URLs, attributes and text.
  let offset=0;
  for(const part of parts){
    const value=part.nodeValue,endOffset=offset+value.length;
    const matches=ranges.filter(([a,b])=>a<endOffset&&b>offset);
    if(matches.length){const fragment=document.createDocumentFragment();let start=0;
      for(const [a,b] of matches){const x=Math.max(0,a-offset),y=Math.min(value.length,b-offset);fragment.append(document.createTextNode(value.slice(start,x)),node("mark",value.slice(x,y),"message-search-hit"));start=y;}
      fragment.append(document.createTextNode(value.slice(start)));part.replaceWith(fragment);
    }
    offset=endOffset;
  }
}
function closeMessageResults(restore=true){
  messageResultSession=null;messageResultKey="";
  if(el("message-results").open)el("message-results").close();
  el("message-results-list").replaceChildren();el("message-results-progress").textContent="";show("message-results-earlier",false);
  if(searchScan?.source==="results")stopSearchScan();
  if(restore&&peer&&!el("message-search").hidden&&!el("message-results-open").disabled)el("message-results-open").focus({preventScroll:true});
}
const resultSegmenter=typeof Intl.Segmenter==="function"?new Intl.Segmenter("ru",{granularity:"grapheme"}):null;
function messageResultSnippet(m,q){
  const field=(q&&[m.text,m.media?.label,m.sender_name].find(x=>typeof x==="string"&&normalizeChatSearch(x).includes(q)))||m.text||m.media?.label||m.sender_name||(m.media?.image_id?"Фото":m.media?"Вложение":"");
  const folded=field.normalize("NFC").toLocaleLowerCase("ru").replace(/ё/g,"е");
  // Common Cyrillic/Latin text maps directly to UTF-16 offsets. Avoid
  // allocating per-character segments for every ordinary search result.
  if(folded.length===field.length&&!/[\uD800-\uDFFF]/.test(field)&&!/\p{M}/u.test(field)){
    const index=q?folded.indexOf(q):-1,start=Math.max(0,index-50),end=Math.min(field.length,start+160),prefix=start?"…":"";
    return {text:prefix+field.slice(start,end)+(end<field.length?"…":""),hitStart:index<0?-1:prefix.length+index-start,hitEnd:index<0?-1:prefix.length+Math.min(end,index+q.length)-start};
  }
  const chars=resultSegmenter?Array.from(resultSegmenter.segment(field),x=>x.segment):Array.from(field.matchAll(/\P{M}\p{M}*|\p{M}+/gu),x=>x[0]);
  // Normalize for matching, but retain original grapheme boundaries for the
  // snippet, including decomposed accents and multi-codepoint emoji.
  const offsets=[0];let normalized="";
  if(q)for(const ch of chars){normalized+=ch.normalize("NFC").toLocaleLowerCase("ru").replace(/ё/g,"е");offsets.push(normalized.length);}
  const index=q?normalized.indexOf(q):-1,first=index<0?-1:offsets.findIndex((n,i)=>i>0&&n>index)-1;
  let last=first;
  if(first>=0){last=offsets.findIndex(n=>n>=index+q.length);if(last<0)last=chars.length;}
  const start=Math.max(0,first-50),end=Math.min(chars.length,start+160),prefix=(start?"…":"");
  const text=prefix+chars.slice(start,end).join("")+(chars.length>end?"…":"");
  if(first<0||first>=end)return {text,hitStart:-1,hitEnd:-1};
  const hitStart=prefix.length+chars.slice(start,first).join("").length,hitEnd=hitStart+chars.slice(first,Math.min(last,end)).join("").length;
  return {text,hitStart,hitEnd};
}
function renderResultSnippet(item){
  const span=node("span");
  if(item.hitStart<0||item.hitEnd<=item.hitStart){span.textContent=item.text;return span;}
  span.append(document.createTextNode(item.text.slice(0,item.hitStart)),node("mark",item.text.slice(item.hitStart,item.hitEnd),"message-search-hit"),document.createTextNode(item.text.slice(item.hitEnd)));return span;
}
function matchedTextIds(){
  const matches=new Set(messageMatches);
  return rows.filter(m=>m.text&&matches.has(String(m.id))).map(m=>String(m.id));
}
function selectMatchedMessages(){
  const s=messageResultSession,b=el("message-results-select");
  if(!el("message-results").open||b.disabled||!s||s.peer!==peer||s.seq!==chatSeq||s.epoch!==sessionEpoch||phase!=="linked"||selectionBusy||el("privacy-cover").open)return;
  const ids=matchedTextIds();if(!ids.length)return;
  closeMessageResults(false);if(!selectionMode)setSelection(true);
  ids.forEach(id=>selectedMessages.add(id));paintSelection();
  el("selection-copy").focus({preventScroll:true});
}
function paintMessageResults(){
  if(!el("message-results").open)return;
  const s=messageResultSession;
  if(!s||s.peer!==peer||s.seq!==chatSeq||s.epoch!==sessionEpoch||phase!=="linked"||el("message-search").hidden){closeMessageResults(false);return;}
  const q=normalizeChatSearch(el("message-query").value),byId=new Map(rows.map(m=>[String(m.id),m]));
  const list=messageMatches.slice().reverse().map(id=>byId.get(id)).filter(Boolean).map(m=>{const date=m.at?new Date(m.at):null;return {id:String(m.id),author:m.out?"Вы":m.sender_name||"",date:localDay(date)?dayFormat.format(date)+" "+dateFormat.format(date):"",...messageResultSnippet(m,q)};});
  const selectable=matchedTextIds(),button=el("message-results-select");button.textContent=(selectionMode?"Добавить найденные":"Выбрать найденные")+" ("+selectable.length+")";button.disabled=!selectable.length||selectionBusy;
  const key=JSON.stringify([q,el("message-kind").value,el("message-author").value,el("message-date").value,messageMatch,list]);if(key===messageResultKey)return;messageResultKey=key;
  const root=el("message-results-list"),focus=document.activeElement?.dataset?.searchResult;root.replaceChildren();
  el("message-results-status").textContent="Только загруженная история · "+list.length;
  for(const item of list){const li=node("li"),b=node("button",undefined,"quiet");b.type="button";b.dataset.searchResult=item.id;b.setAttribute("aria-current",String(item.id===messageMatch));const meta=node("small",[item.author,item.date].filter(Boolean).join(" · "));b.append(meta,renderResultSnippet(item));li.append(b);root.append(li);}
  if(focus)([...root.querySelectorAll("[data-search-result]")].find(b=>b.dataset.searchResult===focus)||el("message-results-close")).focus({preventScroll:true});
}
function openMessageResults(){
  if(!peer||phase!=="linked"||el("message-search").hidden||!messageMatches.length||el("privacy-cover").open)return;
  messageResultSession={peer,seq:chatSeq,epoch:sessionEpoch};messageResultKey="";el("message-results").showModal();paintSearchScan(true);paintMessageResults();
  (el("message-results-list").querySelector('[aria-current="true"]')||el("message-results-close")).focus();
}
function chooseMessageResult(e){
  const id=e.target.closest("[data-search-result]")?.dataset.searchResult,s=messageResultSession;
  if(!id||!s||s.peer!==peer||s.seq!==chatSeq||s.epoch!==sessionEpoch||phase!=="linked"||!messageMatches.includes(id)||!rows.some(m=>String(m.id)===id))return;
  closeMessageResults(false);messageMatch=id;updateMessageSearch(true);
  // Selecting a result puts keyboard focus on the actual message action,
  // not back on the search toolbar far from the reading position.
  (messageEntry(id)?.querySelector("[data-message-menu]")||el("timeline")).focus({preventScroll:true});
}
function searchMessageAuthor(id){
  if(!peer||phase!=="linked"||el("privacy-cover").open)return;
  const m=rows.find(row=>String(row.id)===id),key=m&&authorKey(m);
  if(!key)return;
  if(el("message-search").hidden)openMessageSearch();
  paintSearchAuthors();const field=el("message-author");
  if(![...field.options].some(o=>o.value===key))return;
  field.value=key;setMessageFiltersOpen(true);searchScan=null;searchScanResult="";messageMatch=id;updateMessageSearch(true);el("message-query").focus({preventScroll:true});
}
function authorKey(m){return m.out?"self":m.sender?"id:"+m.sender:"";}
function paintSearchAuthors(){
  const field=el("message-author"),selected=field.value||"all",byId=new Map();
  for(let i=rows.length-1;i>=0;i--){const m=rows[i],key=authorKey(m);if(!key)continue;
    const name=m.out?"Вы":String(m.sender_name||"").trim();
    if(!byId.has(key)||!byId.get(key))byId.set(key,name);
  }
  const names=new Map();for(const name of byId.values())if(name)names.set(name,(names.get(name)||0)+1);
  const entries=[["all","Все авторы"]];
  for(const [id,name] of byId)entries.push([id,id==="self"?"Вы":name?(names.get(name)>1?name+" · ID "+id.slice(3):name):"ID "+id.slice(3)]);
  if(selected!=="all"&&!byId.has(selected))entries.push([selected,selected==="self"?"Вы · нет в загруженной истории":"Выбранный автор · ID "+selected.slice(3)]);
  const key=JSON.stringify(entries);
  if(key!==authorOptionsKey){authorOptionsKey=key;field.replaceChildren();for(const [value,label] of entries){const opt=node("option",label);opt.value=value;field.append(opt);}field.value=selected;}
  show("message-author",entries.length>1);
}
function paintSearchDates(){
  const f=el("message-date"),selected=f.value||"all",days=loadedDays(),entries=[["all","Все даты"],...days.map(d=>[d.key,d.label])];
  if(selected!=="all"&&!days.some(d=>d.key===selected))entries.push([selected,selected+" · нет в выборке"]);
  const key=JSON.stringify(entries);
  if(key!==dateOptionsKey){dateOptionsKey=key;f.replaceChildren();for(const [value,label] of entries){const o=node("option",label);o.value=value;f.append(o);}f.value=selected;}
  show("message-date",days.length>1||selected!=="all");
}
function setMessageFiltersOpen(open){
  el("message-search").classList.toggle("message-filters-open",!!open);el("message-filter-toggle").setAttribute("aria-expanded",String(!!open));
}
function resetMessageFilters(){
  const button=el("message-filter-reset");
  if(button.hidden||button.disabled||!peer||phase!=="linked"||el("privacy-cover").open||el("message-search").hidden)return;
  searchScan=null;searchScanResult="";
  for(const id of ["message-kind","message-author","message-date"])el(id).value="all";
  // Keep the text and current result if it still matches the broader search.
  updateMessageSearch(false);el("message-query").focus({preventScroll:true});
}
function updateMessageSearch(move=false){
  const q=normalizeChatSearch(el("message-query").value),kind=el("message-kind").value;
  if(!el("message-search").hidden){paintSearchAuthors();paintSearchDates();}
  const author=el("message-author").value,day=el("message-date").value;
  const filters=Number(kind!=="all")+Number(author!=="all")+Number(day!=="all"),active=!el("message-search").hidden&&(!!q||filters>0);
  const reset=el("message-filter-reset");show("message-filter-reset",!el("message-search").hidden&&filters>0);
  reset.disabled=!active||!filters;reset.textContent="Сбросить ("+filters+")";el("message-filter-toggle").textContent=filters?"Фильтры ("+filters+")":"Фильтры";
  const allowed=active&&kind!=="all"?new Set(mediaRecords().filter(r=>r.categories.includes(kind)).map(r=>r.id)):null;
  messageMatches=active?rows.filter(m=>(day==="all"||localDay(m.at?new Date(m.at):null)===day)&&(author==="all"||authorKey(m)===author)&&(!allowed||allowed.has(String(m.id)))&&(!q||[m.text,m.media?.label,m.sender_name].some(x=>typeof x==="string"&&normalizeChatSearch(x).includes(q)))).map(m=>String(m.id)):[];
  if(!messageMatches.includes(messageMatch))messageMatch=messageMatches.at(-1)??null;
  for(const n of el("messages").children){
    n.classList.toggle("message-match",messageMatches.includes(n.dataset.messageId));
    n.classList.toggle("message-match-current",messageMatch!==null&&n.dataset.messageId===messageMatch);
  }
  highlightCurrentMessage(active?q:"");
  const index=messageMatches.indexOf(messageMatch);
  el("message-prev").disabled=index<=0;
  el("message-next").disabled=index<0||index===messageMatches.length-1;
  el("message-search-count").textContent=!active?"Поиск только в загруженной истории.":index<0?"В загруженной истории не найдено.":(index+1)+" из "+messageMatches.length+" · загруженная история";
  if(searchScan)el("message-search-count").textContent="Ищем раньше… "+searchScan.pages+" / 5";
  else if(active&&searchScanResult)el("message-search-count").textContent+=" · "+searchScanResult;
  paintSearchScan(active);el("message-results-open").disabled=!active||!messageMatches.length;paintMessageResults();
  if(move)jumpToMatch();
}
function stepMessageSearch(delta){
  const index=messageMatches.indexOf(messageMatch)+delta;
  if(index<0||index>=messageMatches.length)return;
  messageMatch=messageMatches[index];updateMessageSearch(true);
}
function closeMessageSearch(restoreFocus=false){
  setMessageFiltersOpen(false);closeMessageResults(false);
  searchScan=null;searchScanResult="";
  show("message-search",false);el("find-message").setAttribute("aria-expanded","false");
  el("message-query").value="";el("message-kind").value="all";authorOptionsKey="";const authors=el("message-author"),initial=node("option","Все авторы");initial.value="all";authors.replaceChildren(initial);show("message-author",false);dateOptionsKey="";const dates=el("message-date"),allDates=node("option","Все даты");allDates.value="all";dates.replaceChildren(allDates);show("message-date",false);messageMatch=null;updateMessageSearch(false);
  if(restoreFocus&&peer)el("find-message").focus();
}
function openMessageSearch(){
  if(!peer)return;
  show("message-search",true);el("find-message").setAttribute("aria-expanded","true");el("message-query").focus();
  updateMessageSearch(false);
}
function mergeRows(items,preferOlder=false){
  const map=new Map(rows.map(m=>[m.id,m]));
  for(const m of items)map.set(m.id,m);
  const merged=Array.from(map.values()).sort((a,b)=>a.id-b.id);
  if(preferOlder&&merged.length>240){
    historyWindow=true;
    const tail=rows.at(-1)?.id;
    if(Number.isSafeInteger(tail+1)&&merged[239]?.id<tail){
      historyForward.push(tail+1);if(historyForward.length>64)historyForward.shift();
    }
  }
  rows=preferOlder?merged.slice(0,240):merged.slice(-240);
}
function cancelHistory(){
  historyController?.abort();historyController=null;
  historyTail=Promise.resolve();
}
function fetchHistory(kind="latest"){
  const seq=chatSeq,id=peer;
  if(!id)return Promise.resolve();
  // Every response for a selected dialogue is applied in request order. A
  // post-send refresh must wait for, not reuse, a pre-send snapshot.
  const run=historyTail.catch(()=>{}).then(()=>readHistory(kind,seq,id));
  historyTail=run;return run;
}
async function readHistory(kind,seq,id){
  if(seq!==chatSeq||id!==peer)return;
  const first=kind==="older"&&rows.length?rows[0].id:kind==="newer"?historyForward.at(-1)||0:0;
  if(kind==="newer"&&!first)return;
  if(kind==="latest"&&historyWindow)return;
  if(!rows.length&&historyState!=="ready"){historyState="loading";paintHistoryState();}
  const controller=new AbortController();historyController=controller;
  const timer=setTimeout(()=>controller.abort(),28000);
  let data;
  try{data=checkedHistory(await api(route(id)+"/history"+(first?"?before="+first:""),"GET",undefined,controller.signal));}
  catch(e){if(seq!==chatSeq||id!==peer)return;if(!rows.length){historyState="error";paintHistoryState();}throw e;}
  finally{clearTimeout(timer);if(historyController===controller)historyController=null;}
  if(seq!==chatSeq||id!==peer)return;
  historyState="ready";paintHistoryState();
  const previous=JSON.stringify(rows),previousOlder=older,wasBottom=nearLatest(),lastId=rows.at(-1)?.id;
  if(kind==="return"){rows=[];historyWindow=false;historyForward=[];unreadWhileBrowsing=0;}
  if(kind==="open"||kind==="return"||kind==="older"||!rows.length)older=data.older;
  if(kind==="older"&&!data.messages.some(m=>m.id<first))older=false;
  if(kind==="latest" && rows.length && data.messages.length){
    const firstRecent=data.messages[0].id,lastRecent=data.messages.at(-1).id,have=new Set(data.messages.map(x=>x.id));
    rows=rows.filter(m=>m.id<firstRecent||m.id>lastRecent||have.has(m.id));
  }
  if(kind==="latest"&&!wasBottom&&lastId!==undefined){
    const seen=new Set(rows.map(m=>m.id));unreadWhileBrowsing+=data.messages.filter(m=>m.id>lastId&&!m.out&&!seen.has(m.id)).length;
  }
  if(kind==="newer"){
    historyForward.pop();
    const next=data.messages.filter(m=>m.id>lastId&&m.id<first);
    if(next.length){const firstNew=next[0].id;mergeRows(next);older=true;
      renderMessages();
      const target=[...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.dataset.messageId===String(firstNew));
      if(target){const rail=el("timeline");rail.scrollTop+=target.getBoundingClientRect().top-rail.getBoundingClientRect().top-12;}
    }else updateJump();
    return;
  }
  mergeRows(kind==="older"?data.messages.filter(m=>m.id<first):data.messages,kind==="older");
  if(kind==="latest"&&previous===JSON.stringify(rows)&&previousOlder===older&&lastRenderedDay===localDay(new Date())&&renderedUnreadCount===selectedUnreadCount()){updateJump();return;}
  renderMessages({anchor:kind==="older"||kind==="latest"&&!wasBottom,forceBottom:kind==="open"||kind==="return"});
  if(kind==="open")restoreReadingPosition(id);
}
let privacyAuto=false;
function setupPrivacy(){
  try{privacyAuto=localStorage.getItem("max-ui-privacy-auto")==="1";}catch{}
  el("privacy-auto").checked=privacyAuto;
  el("privacy-auto").addEventListener("change",()=>{
    privacyAuto=el("privacy-auto").checked;
    try{if(privacyAuto)localStorage.setItem("max-ui-privacy-auto","1");else localStorage.removeItem("max-ui-privacy-auto");}catch{}
  });
}
const emojiChoices=[["🙂","Улыбка"],["😀","Радость"],["😂","Смех"],["😍","Влюблённость"],["🥰","Объятия"],["😎","Очки"],["😉","Подмигивание"],["🤔","Размышление"],["😢","Грусть"],["😅","Неловкость"],["😮","Удивление"],["😴","Сон"],["👍","Палец вверх"],["👎","Палец вниз"],["👏","Аплодисменты"],["🙌","Ура"],["🙏","Спасибо"],["👋","Привет"],["❤️","Сердце"],["💙","Синее сердце"],["🔥","Огонь"],["🎉","Праздник"],["✨","Искры"],["💯","Сто"],["✅","Готово"],["⭐","Звезда"],["🎁","Подарок"],["☕","Кофе"],["🐶","Собака"],["🌲","Ёлка"],["🤣","Хохот"],["😊","Добрая улыбка"],["😇","Ангел"],["😋","Вкусно"],["😡","Злость"],["😭","Плач"],["😱","Испуг"],["🤩","Восторг"],["🤝","Рукопожатие"],["💪","Сила"],["✌️","Победа"],["💚","Зелёное сердце"],["💜","Фиолетовое сердце"],["💔","Разбитое сердце"],["🌟","Сияющая звезда"],["🌞","Солнце"],["🌙","Луна"],["🌧️","Дождь"],["🌈","Радуга"],["🍕","Пицца"],["🍉","Арбуз"],["🍎","Яблоко"],["🎂","Торт"],["🥳","Вечеринка"],["🚗","Машина"],["✈️","Самолёт"],["🏠","Дом"],["🐈","Кошка"],["🐇","Кролик"],["🌷","Тюльпан"]];
const recentEmoji=[];
function paintRecentEmoji(){
  const root=el("emoji-recent-grid"),focused=document.activeElement?.dataset?.recentEmoji;
  show("emoji-recent",recentEmoji.length>0&&!el("emoji-query").value.trim());root.replaceChildren();
  for(const value of recentEmoji){
    const label=emojiChoices.find(e=>e[0]===value)?.[1];if(!label)continue;
    const b=node("button",value,"quiet");b.type="button";b.dataset.recentEmoji=value;b.setAttribute("aria-label","Недавний эмодзи: "+label);b.title=label;
    root.append(b);
  }
  if(focused)([...root.querySelectorAll("[data-recent-emoji]")].find(b=>b.dataset.recentEmoji===focused)||el("emoji-grid").firstElementChild)?.focus({preventScroll:true});
}
function filterEmoji(){
  const q=normalizeChatSearch(el("emoji-query").value),choices=el("emoji-grid").querySelectorAll("[data-emoji]");
  let count=0;
  for(const b of choices){b.hidden=!!q&&!normalizeChatSearch(b.textContent+" "+b.getAttribute("aria-label")).includes(q);if(!b.hidden)count++;}
  el("emoji-search-count").textContent=q?(count?"Найдено: "+count:"Эмодзи не найдено."):"";
  show("emoji-recent",recentEmoji.length>0&&!q);
}
function rememberEmoji(value){
  const i=recentEmoji.indexOf(value);if(i>=0)recentEmoji.splice(i,1);
  recentEmoji.unshift(value);if(recentEmoji.length>8)recentEmoji.length=8;paintRecentEmoji();
}
function validEmojiSession(s){return s&&s.peer===peer&&s.epoch===sessionEpoch&&s.seq===chatSeq&&phase==="linked"&&!el("privacy-cover").open;}
function closeEmojiPicker(restore=true){
  const s=emojiSession;emojiSession=null;
  const dialog=el("emoji-picker");if(dialog.open)dialog.close();el("emoji-query").value="";filterEmoji();el("emoji-status").textContent="";
  if(restore&&validEmojiSession(s)){const f=el("write");f.focus({preventScroll:true});f.setSelectionRange(s.start,s.end);}
}
function openEmojiPicker(){
  if(!peer||phase!=="linked"||busy||el("privacy-cover").open||el("emoji-picker").open)return;
  const f=el("write");emojiSession={peer,epoch:sessionEpoch,seq:chatSeq,start:f.selectionStart,end:f.selectionEnd};
  el("emoji-status").textContent="";el("emoji-query").value="";filterEmoji();paintRecentEmoji();el("emoji-picker").showModal();el("emoji-grid").firstElementChild.focus();
}
function insertEmoji(value){
  const s=emojiSession;if(!validEmojiSession(s)){closeEmojiPicker(false);return;}
  if(!el("emoji-picker").open||!emojiChoices.some(e=>e[0]===value))return;
  const f=el("write");
  if(f.value.length-(s.end-s.start)+value.length>f.maxLength){el("emoji-status").textContent="Достигнут лимит сообщения.";return;}
  applyDraftInsertion(f,value,s.start,s.end);s.start=s.end=f.selectionEnd;el("emoji-status").textContent="";rememberEmoji(value);
}
function hideScreen(){
  if(phase!=="linked"||el("privacy-cover").open)return;
  draftRestoreGuard=null;composerComposing=false;privacyEpoch++;selectionEpoch++;selectionBusy=false;rangeArmed=false;returnJump=null;updateJump();paintSelection();
  // Browser-native text selection is separate from our message selection
  // mode. Dismiss it and any pending touch menu before masking the screen.
  getSelection()?.removeAllRanges();cancelMessagePress();
  draftClearUndo=null;draftInsertUndo=null;paintDraftClear();paintDraftInsertUndo();closeGlobalMessageSearch(false);closePendingReview(false);closeBookmarks(false);closeMessageResults(false);closeEmojiPicker(false);closeDayPicker(false);closeChatInfo(false);closeMessageMenu(false);closeMediaBrowser(false);closePhotoViewer(false);closeAudioViewer(false);closeTextViewer(false);
  if(downloadTask)cancelDownload("Загрузка остановлена: экран скрыт.");else if(downloadRetry||!el("download-details").hidden){downloadRetry=null;downloadNotice("");}
  document.body.classList.add("privacy-hidden");
  el("privacy-cover").showModal();el("show-screen").focus();
}
// Prevent native Copy/Cut from exposing a stale selected fragment while
// the privacy cover is active; do not modify the clipboard itself.
for(const type of ["copy","cut"])document.addEventListener(type,e=>{
  if(el("privacy-cover").open)e.preventDefault();
},true);
function showScreen(){
  const cover=el("privacy-cover");if(cover.open)cover.close();document.body.classList.remove("privacy-hidden");
  paintRetryPending();if(!el("hide-screen").hidden)el("hide-screen").focus({preventScroll:true});else el("link").focus({preventScroll:true});
}
function setChatTools(open){
  el("app").classList.toggle("tools-open",!!open);
  el("chat-tools").setAttribute("aria-expanded",String(!!open));
}
function compactChat(open){
  el("app").classList.toggle("compact-chat",!!open);setChatTools(false);
  show("chat-tools",open);
}
function hasBrowserChatMarker(){return globalThis.history.state?.telegramChatView===true;}
function pushBrowserChatMarker(){
  if(!browserSession||hasBrowserChatMarker())return;
  try{globalThis.history.pushState({telegramChatView:true},"",location.pathname+location.search);}catch{}
}
function clearBrowserChatMarker(){
  if(hasBrowserChatMarker())try{globalThis.history.replaceState(null,"",location.pathname+location.search);}catch{}
}
function navigateBack(){
  if(browserSession&&hasBrowserChatMarker()&&!browserBackPending){
    browserBackPending=true;
    try{globalThis.history.back();setTimeout(()=>{if(browserBackPending){browserBackPending=false;back(true);}},500);return;}catch{browserBackPending=false;}
  }
  if(!browserBackPending)back(true);
}
window.addEventListener("popstate",()=>{
  if(!browserSession)return;
  browserBackPending=false;
  if(!hasBrowserChatMarker()&&peer)back(true);
  else if(hasBrowserChatMarker()&&!peer)clearBrowserChatMarker();
});
async function select(id,keyboard=false){
  if(phase!=="linked"||browserBackPending)return;
  const d=dialogs.find(x=>x.id===id);if(!d)return;
  if(normalizeChatSearch(el("search").value))rememberRecentSearch(id);closeRecentSearches();
  if(peer===id){if(keyboard)el("room-name").focus({preventScroll:true});return;}
  draftRestoreGuard=null;composerComposing=false;
  if(!peer)rememberHiddenDialogAnchor();
  if(peer){rememberDraftPosition(peer);rememberReadingPosition(peer);}
  readingResume=null;readingResumeTask=null;
  el("copy-status").textContent="";resetSelection();closeGlobalMessageSearch(false);closePendingReview(false);closeBookmarks(false);closeEmojiPicker(false);closeDayPicker(false);closeChatInfo(false);closeMessageMenu(false);closeMediaBrowser(false);cancelDownload();closePhotoViewer(false);closeAudioViewer(false);closeTextViewer(false);closeMessageSearch();cancelHistory();peer=id;chatSeq++;rows=[];older=false;historyWindow=false;returningLatest=false;loadingLater=false;historyForward=[];historyState="loading";unreadWhileBrowsing=0;notice();
  pushBrowserChatMarker();paintRoomIdentity(d);el("write").value=drafts.get(id)||"";
  show("find-message",true);show("chat-media",true);show("select-messages",true);show("composer",true);compactChat(true);el("workspace").classList.add("show-chat");composerState();renderDialogs();renderMessages();restoreDraftPosition(id);
  if(keyboard)el("room-name").focus({preventScroll:true});
  try{await fetchHistory("open");}catch(e){handle(e);}
}
function back(restoreFocus=false){
  draftRestoreGuard=null;composerComposing=false;browserBackPending=false;clearBrowserChatMarker();
  const previous=peer;
  if(peer){rememberDraftPosition(peer);rememberReadingPosition(peer);}
  readingResume=null;readingResumeTask=null;
  el("copy-status").textContent="";resetSelection();closeGlobalMessageSearch(false);closePendingReview(false);closeBookmarks(false);closeEmojiPicker(false);closeDayPicker(false);closeChatInfo(false);closeMessageMenu(false);closeMediaBrowser(false);cancelDownload();closePhotoViewer(false);closeAudioViewer(false);closeTextViewer(false);closeMessageSearch();show("find-message",false);show("chat-media",false);show("select-messages",false);compactChat(false);cancelHistory();peer="";chatSeq++;rows=[];older=false;historyWindow=false;returningLatest=false;loadingLater=false;historyForward=[];historyState="idle";unreadWhileBrowsing=0;
  el("workspace").classList.remove("show-chat");paintRoomIdentity(null);show("composer",false);composerState();renderMessages();renderDialogs();restoreHiddenDialogAnchor();
  const reveal=revealDialogOnBack;revealDialogOnBack=null;
  if(reveal&&reveal.epoch===sessionEpoch&&reveal.id===previous&&phase==="linked"&&!el("privacy-cover").open){
    focusSearchOnBack=false;const target=dialogButtons().find(b=>b.dataset.peer===reveal.id);target?.scrollIntoView({block:"center"});(target||el("search")).focus({preventScroll:true});
  }else if(focusSearchOnBack){focusSearchOnBack=false;if(phase==="linked")el("search").focus({preventScroll:true});}
  else if(restoreFocus&&phase==="linked"){
    (dialogButtons().find(b=>b.dataset.peer===previous)||el("search")).focus({preventScroll:true});
  }
}
function reset(){revealDialogOnBack=null;hiddenDialogAnchor=null;dialogs=[];recentSearchIds.length=0;closeRecentSearches();favorites.clear();dialogFilter="all";back();readingPositions.clear();clearPictures();drafts.clear();draftPositions.clear();pending.clear();pendingOlder.clear();playbackPositions.clear();mediaRates={audio:1,video:1};recentEmoji.length=0;paintRecentEmoji();messageBookmarks.clear();el("write").value="";el("search").value="";el("dialog-kind").value="all";el("search-preview").checked=false;el("favorite-first").checked=false;el("unread-first").checked=false;el("enter-send").checked=false;el("draft-preview").checked=false;paintSendShortcut();show("list-option-panel",false);el("list-options").setAttribute("aria-expanded","false");composerState();renderDialogs();}
async function showNotifications(){
  if(demo||browserSession||phase!=="linked")return;
  const p=await api("telegram/notifications");
  lastPref=Date.now();notifying=p.enabled;show("notify",p.available);
  el("notify").setAttribute("aria-pressed",String(p.enabled));
  el("notify").title=p.last==="error"?"Последнее уведомление MAX не принял. Проверьте настройки бота.":p.enabled?"Уведомления в MAX включены":"Уведомления в MAX выключены";
}
function paintConnectionCheck(){
  const button=el("check-connection"),visible=booted&&(phase==="qr"||phase==="other");
  show("check-connection",visible);
  button.disabled=!visible||busy||bg||navigator.onLine===false||Date.now()<blockedUntil;
  button.setAttribute("aria-busy",String(visible&&bg));
}
function paintSync(){
  paintConnectionCheck();paintHistoryState();paintRetryPending();paintDownloadRetry();paintBrowserNotifications();if(el("global-message-search").open)paintGlobalMessageSearch();
  const linked=phase==="linked";
  show("sync-bar",linked);
  if(!linked)return;
  const offline=navigator.onLine===false,wait=Date.now()<blockedUntil;
  let label=lastSync?"Обновлено в "+dateFormat.format(new Date(lastSync)):"Загрузка чатов…";
  if(offline)label=lastSync?"Нет сети · показаны предыдущие данные":"Нет сети";
  else if(wait)label="Сервер просит подождать";
  else if(bg&&(syncManual||!lastSync))label="Обновляем чаты…";
  else if(syncProblem)label=lastSync?"Не удалось обновить · показаны предыдущие данные":"Не удалось загрузить чаты";
  if(el("sync-label").textContent!==label)el("sync-label").textContent=label;
  el("sync-label").classList.toggle("sync-error",offline||syncProblem||wait);
  el("sync-bar").classList.toggle("sync-alert",offline||syncProblem||wait);
  el("refresh-chats").disabled=offline||wait||bg;
  el("refresh-chats").setAttribute("aria-busy",String(bg));
}
async function refreshLinked(force=false,initial=false){
  paintSync();
  if(!booted||phase!=="linked"||bg||(!initial&&busy)||navigator.onLine===false||Date.now()<blockedUntil)return;
  const epoch=sessionEpoch;
  bg=true;syncManual=force;paintSync();
  try{
    let updated=false;
    if(force||Date.now()-lastList>14000){await listDialogs();updated=true;}
    if(epoch!==sessionEpoch)return;
    if(peer){await fetchHistory();updated=true;}
    if(epoch!==sessionEpoch)return;
    if(updated){lastSync=Date.now();syncProblem=false;}
    if(!demo&&!browserSession&&Date.now()-lastPref>45000){
      try{await showNotifications();}catch(e){if(e.status===401||e.status===429)throw e;}
    }
  }catch(e){
    if(epoch!==sessionEpoch||e.stale)return;
    if(e.status===401){handle(e);return;}
    if(e.status===409){
      // The API uses 409 both for a revoked Telegram link and other
      // conflicts. Check status instead of discarding a valid account.
      try{
        const state=await api("telegram/status");
        if(epoch!==sessionEpoch)return;
        if(state.phase!=="linked"){
          gate(state);notice("Telegram отключён. Подключите аккаунт снова.");return;
        }
      }catch(statusError){
        if(epoch!==sessionEpoch||statusError.stale)return;
        if(statusError.status===401){handle(statusError);return;}
        if(statusError.status===429&&statusError.retry)blockedUntil=Date.now()+statusError.retry*1000;
      }
    }
    if(e.status===429&&e.retry)blockedUntil=Date.now()+e.retry*1000;
    syncProblem=true;
  }finally{
    if(epoch===sessionEpoch){bg=false;syncManual=false;paintSync();}
  }
}
async function refreshState(){
  const rev=loginStateRev,state=await api("telegram/status");
  if(rev!==loginStateRev)return;
  const before=phase;gate(state);
  if(state.phase==="linked"&&before!=="linked")await refreshLinked(true,true);
}
async function boot(){
  if(booting)return;booting=true;
  try{
  notice();show("retry-load",false);if(el("direct-load"))show("direct-load",false);el("link").disabled=true;
  show("open-in-max",false);show("open-web-max",false);show("browser-entry-help",false);show("open-browser-client",false);show("standalone-status",false);show("browser-auth-panel",false);
  const init=launchData();
  try{
    await configureApi();
    const mode=await api("mode");if(typeof mode.demo!=="boolean")throw malformedData();demo=mode.demo;standaloneEnabled=mode.browser_login===true;
    browserMode=!access&&!demo&&!init&&standaloneEnabled&&apiOrigin===location.origin;
    if(access){browserSession=false;await api("web/session");}
    else if(!demo&&!init){
      if(apiOrigin!==location.origin){showMaxLaunch();return;}
      try{const v=await api("web/session");browserSession=v.browser===true;}catch(e){if(e.status===401){if(browserMode)showBrowserEntry();else showMaxLaunch();return;}throw e;}
    }else{
      browserSession=false;
      const auth=await api("auth","POST",{init_data:demo?"":init});
      if(typeof auth.access!=="string"||!auth.access)throw new Error("Сервер не выдал сеанс.");
      access=auth.access;accessOrigin=apiOrigin;
    }
    if(init && location.hash)try{historyReplace();}catch{}
    if(browserSession&&!peer)clearBrowserChatMarker();
    booted=true;paintClientMode(demo?"demo":browserSession?"browser":"max");
    await refreshState();
  }catch(e){
    if(e.stale)return;
    if(e.status===401)invalidateAuth();
    booted=false;el("link").disabled=true;el("link").textContent="Вход недоступен";
    show("retry-load",true);
    if(el("direct-load"))show("direct-load",apiOrigin!==location.origin&&!access);
    handle(e);
  }
  }finally{booting=false;}
}
function historyReplace(){globalThis.history.replaceState(null,"",location.pathname+location.search);}
el("browser-auth-panel").addEventListener("submit",async e=>{
  e.preventDefault();if(busy||!browserMode||!standaloneEnabled||apiOrigin!==location.origin)return;
  const input=el("browser-key"),key=input.value;input.value="";
  if(key.length<32){notice("Проверьте ключ доступа.");return;}
  const submit=el("browser-auth-panel").querySelector("button[type=submit]");
  busy=true;notice();submit.disabled=true;
  try{await api("browser/auth","POST",{key});await boot();}
  catch(err){handle(err);}finally{busy=false;submit.disabled=false;}
});
el("retry-load").addEventListener("click",()=>void boot());
el("direct-load")?.addEventListener("click",()=>{
  if(apiOrigin===location.origin)return;
  if(access)return;
  const data=launchData(),launch=new URLSearchParams();
  if(data)launch.set("WebAppData",data);
  if(!launch.get("WebAppData")){notice("Закройте приложение и откройте его заново из MAX.");return;}
  const target=new URL(apiOrigin);target.hash=launch.toString();location.replace(target.href);
});
el("link").addEventListener("click",async()=>{
  if(busy||!booted)return;loginStateRev++;busy=true;paintConnectionCheck();notice();el("link").disabled=true;
  try{gate(await api("telegram/qr","POST"));if(phase==="linked")await refreshLinked(true,true);}
  catch(e){handle(e);}
  finally{busy=false;el("link").disabled=!booted||phase==="other";paintConnectionCheck();}
});
el("password-panel").addEventListener("submit",async e=>{
  e.preventDefault();if(busy)return;loginStateRev++;busy=true;paintConnectionCheck();notice();
  const input=el("password"), password=input.value;input.value="";
  try{gate(await api("telegram/password","POST",{password}));if(phase==="linked")await refreshLinked(true,true);}
  catch(err){handle(err);}finally{busy=false;paintConnectionCheck();}
});
el("cancel").addEventListener("click",async()=>{
  if(busy)return;loginStateRev++;busy=true;paintConnectionCheck();
  try{gate(await api("telegram/cancel","POST"));notice();}catch(e){handle(e);}finally{busy=false;paintConnectionCheck();}
});
el("browser-notify").addEventListener("click",()=>void toggleBrowserNotifications());
el("notify").addEventListener("click",async()=>{
  if(busy||demo||browserSession||phase!=="linked")return;
  const enable=!notifying;
  if(enable&&!confirm("Бот MAX будет присылать только «В Telegram есть новое сообщение», без авторов, чатов и текста. Включить?"))return;
  busy=true;
  try{
    await api("telegram/notifications","POST",{enabled:enable});
    await showNotifications();
    notice(enable?"Уведомления включены. Проверьте, что чат бота MAX открыт.":"Уведомления выключены.");
  }catch(e){handle(e);}finally{busy=false;}
});
el("unlink").addEventListener("click",async()=>{
  if(busy||!confirm("Отозвать Telegram-сеанс этого мини-аппа? Остальные устройства сохранятся."))return;
  busy=true;
  try{await api("telegram/logout","POST");invalidateAuth();el("link").disabled=true;if(browserSession){showBrowserEntry();notice("Сеанс отключён.");}else notice("Сеанс отключён. Для входа снова откройте мини‑апп из MAX.");}
  catch(e){handle(e);}finally{busy=false;}
});
function dialogButtons(){return Array.from(el("dialogs").querySelectorAll("[data-peer]"));}
function visibleRecentButtons(){return el("recent-search-panel").hidden?[]:[...el("recent-search-list").querySelectorAll("[data-recent-peer]")];}
function adjacentChatId(step){
  if(!peer||phase!=="linked"||browserBackPending)return null;
  const ids=dialogButtons().map(b=>b.dataset.peer),i=ids.indexOf(peer);
  return i<0?null:ids[i+step]||null;
}
function nextUnreadChatId(step=1){
  if(!peer||phase!=="linked"||browserBackPending||el("privacy-cover").open)return null;
  const ids=dialogButtons().map(b=>b.dataset.peer),i=ids.indexOf(peer);
  if(i<0)return null;
  const unreadIds=new Set(dialogs.filter(d=>d.unread>0).map(d=>d.id));
  return (step<0?ids.slice(0,i).reverse():ids.slice(i+1)).find(id=>unreadIds.has(id))||null;
}
function moveNextUnreadChat(step=1){
  const id=nextUnreadChatId(step);if(!id)return;
  closeChatInfo(false);void select(id,true);
}
function moveAdjacentChat(step){
  const id=adjacentChatId(step);if(!id)return;
  closeChatInfo(false);void select(id,true);
}
let focusSearchOnBack=false;
function handleDesktopKeys(e){
  if(phase!=="linked"||e.defaultPrevented||e.repeat||e.isComposing||e.keyCode===229||document.querySelector("dialog[open]"))return;
  const key=e.key.toLowerCase(),primary=e.ctrlKey||e.metaKey;
  if(primary&&!e.altKey&&!e.shiftKey&&peer&&rows.length&&["home","end"].includes(key)&&e.target.closest("#timeline,.room")&&!e.target.closest("input,textarea,select,[contenteditable]")){
    e.preventDefault();if(key==="home")toLoadedStart();else if(!returningLatest&&!loadingLater)void toLatest();
  }else if(primary&&!e.altKey&&!e.shiftKey&&key==="k"){
    e.preventDefault();
    if(peer&&matchMedia("(max-width:640px)").matches){focusSearchOnBack=true;navigateBack();}
    else el("search").focus({preventScroll:true});
  }else if(primary&&!e.altKey&&e.shiftKey&&key==="f"&&peer){
    e.preventDefault();if(el("message-search").hidden)openMessageSearch();else el("message-query").focus();
  }else if(!primary&&e.altKey&&!e.shiftKey&&["arrowup","arrowdown"].includes(key)&&peer&&!e.target.closest("input,textarea,select,[contenteditable]")){
    const step=key==="arrowup"?-1:1;
    if(adjacentChatId(step)){e.preventDefault();moveAdjacentChat(step);}
  }else if(!primary&&e.altKey&&e.shiftKey&&["arrowup","arrowdown"].includes(key)&&peer&&!e.target.closest("input,textarea,select,[contenteditable]")){
    const step=key==="arrowup"?-1:1;if(nextUnreadChatId(step)){e.preventDefault();moveNextUnreadChat(step);}
  }else if(!primary&&e.altKey&&e.shiftKey&&key==="h"){
    e.preventDefault();hideScreen();
  }
}
document.addEventListener("keydown",handleDesktopKeys);
function focusDialog(button){if(button){button.focus();button.scrollIntoView({block:"nearest"});}}
function resultListKeys(e,root,selector,queryId=""){
  if(e.defaultPrevented||e.isComposing||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||el("privacy-cover").open)return;
  const current=e.target.closest(selector);
  if(!current||!root.contains(current)||!["ArrowUp","ArrowDown","Home","End"].includes(e.key))return;
  const list=[...root.querySelectorAll(selector)].filter(b=>!b.disabled),i=list.indexOf(current);
  if(i<0)return;
  // Match dialog-list navigation: Up from the first search hit returns
  // to the query, without closing the result view or changing filters.
  if(i===0&&e.key==="ArrowUp"&&queryId){
    const input=el(queryId);
    if(input?.getClientRects().length){e.preventDefault();input.focus({preventScroll:true});return;}
  }
  const next=e.key==="Home"?list[0]:e.key==="End"?list.at(-1):list[Math.max(0,Math.min(list.length-1,i+(e.key==="ArrowUp"?-1:1)))];
  e.preventDefault();focusDialog(next);
}

async function openDialogBookmarks(id){
  if(phase!=="linked"||el("privacy-cover").open||!dialogs.some(d=>d.id===id)||![...messageBookmarks.values()].some(x=>x.peer===id))return;
  const epoch=sessionEpoch,coverEpoch=privacyEpoch,task=select(id,true),seq=chatSeq;await task;
  if(epoch===sessionEpoch&&coverEpoch===privacyEpoch&&seq===chatSeq&&peer===id&&phase==="linked"&&!el("privacy-cover").open)openBookmarks();
}
el("dialogs").addEventListener("click",e=>{
  const bookmarks=e.target.closest("[data-open-bookmarks]");if(bookmarks){void openDialogBookmarks(bookmarks.dataset.openBookmarks);return;}
  const star=e.target.closest("[data-favorite]");
  if(star){const id=star.dataset.favorite;if(!dialogs.some(d=>d.id===id))return;
    if(favorites.has(id))favorites.delete(id);else favorites.add(id);renderDialogs();return;}
  const btn=e.target.closest("[data-peer]");if(btn)void select(btn.dataset.peer,e.detail===0);
});
el("dialogs").addEventListener("keydown",e=>{
  if(e.isComposing||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey)return;
  const b=e.target.closest("[data-peer]");if(!b)return;
  const list=dialogButtons(),i=list.indexOf(b);
  if(e.key==="ArrowDown"){e.preventDefault();focusDialog(list[Math.min(i+1,list.length-1)]);}
  else if(e.key==="ArrowUp"){e.preventDefault();if(i===0){const recent=visibleRecentButtons().at(-1);if(recent)focusDialog(recent);else el("search").focus();}else focusDialog(list[i-1]);}
  else if(e.key==="Home"){e.preventDefault();focusDialog(list[0]);}
  else if(e.key==="End"){e.preventDefault();focusDialog(list.at(-1));}
  else if(e.key==="Escape"){e.preventDefault();el("search").focus();}
});
el("global-message-open").addEventListener("click",openGlobalMessageSearch);
el("global-message-close").addEventListener("click",()=>closeGlobalMessageSearch());
el("global-message-form").addEventListener("submit",e=>{e.preventDefault();void runGlobalMessageSearch();});
el("global-message-query").addEventListener("input",()=>stopGlobalMessageSearch(true));
el("global-message-scope").addEventListener("change",()=>stopGlobalMessageSearch(true));
el("global-result-chat").addEventListener("change",paintGlobalMessageSearch);
el("global-message-query").addEventListener("keydown",e=>{if(e.key==="ArrowDown"&&!e.isComposing&&e.keyCode!==229&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.shiftKey){const first=el("global-message-results").querySelector("[data-global-result]");if(first){e.preventDefault();focusDialog(first);}}});
el("global-message-search").addEventListener("cancel",e=>{e.preventDefault();closeGlobalMessageSearch();});
el("global-message-search").addEventListener("click",e=>{if(e.target===el("global-message-search"))closeGlobalMessageSearch();});
el("global-message-results").addEventListener("click",e=>void chooseGlobalMessage(e));
el("global-message-results").addEventListener("keydown",e=>resultListKeys(e,el("global-message-results"),"[data-global-result]","global-message-query"));
el("list-options").addEventListener("click",()=>{
  const open=el("list-option-panel").hidden;show("list-option-panel",open);el("list-options").setAttribute("aria-expanded",String(open));
});
el("list-option-panel").addEventListener("keydown",e=>{if(e.key==="Escape"&&!e.isComposing){e.preventDefault();show("list-option-panel",false);el("list-options").setAttribute("aria-expanded","false");el("list-options").focus();}});
el("search").addEventListener("focus",()=>{recentSearchOpen=true;paintRecentSearches();});
el("recent-search-close").addEventListener("click",()=>{closeRecentSearches();el("search").focus({preventScroll:true});recentSearchOpen=false;paintRecentSearches();});
el("recent-search-clear").addEventListener("click",()=>{recentSearchIds.length=0;closeRecentSearches();el("search").focus({preventScroll:true});});
el("recent-search-list").addEventListener("click",e=>{const b=e.target.closest("[data-recent-peer]");if(!b||!dialogs.some(d=>d.id===b.dataset.recentPeer))return;rememberRecentSearch(b.dataset.recentPeer);void select(b.dataset.recentPeer,e.detail===0);});
el("recent-search-list").addEventListener("keydown",e=>{
  if(e.defaultPrevented||e.isComposing||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||el("privacy-cover").open)return;
  const list=visibleRecentButtons(),current=e.target.closest("[data-recent-peer]");
  if(e.key==="ArrowDown"&&current&&current===list.at(-1)&&dialogButtons().length){e.preventDefault();focusDialog(dialogButtons()[0]);return;}
  resultListKeys(e,el("recent-search-list"),"[data-recent-peer]","search");
});
el("recent-search-panel").addEventListener("keydown",e=>{if(e.key==="Escape"&&!e.isComposing){e.preventDefault();closeRecentSearches();el("search").focus({preventScroll:true});recentSearchOpen=false;paintRecentSearches();}});
el("search").addEventListener("input",()=>{recentSearchOpen=true;renderDialogs();});el("dialog-kind").addEventListener("change",()=>{closeRecentSearches();renderDialogs();});el("search-preview").addEventListener("change",renderDialogs);el("favorite-first").addEventListener("change",renderDialogs);el("unread-first").addEventListener("change",renderDialogs);el("enter-send").addEventListener("change",()=>{paintSendShortcut();renderDialogs();});el("draft-preview").addEventListener("change",renderDialogs);
el("search").addEventListener("keydown",e=>{
  if(e.isComposing||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey)return;
  const list=dialogButtons(),recent=visibleRecentButtons();
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){
    e.preventDefault();focusDialog(e.key==="ArrowDown"?recent[0]||list[0]:list.at(-1)||recent.at(-1));
  }else if(e.key==="Enter"){
    e.preventDefault();if(!e.repeat){if(recent.length)recent[0].click();else if(list.length)void select(list[0].dataset.peer,true);}
  }else if(e.key==="Escape"&&el("search").value){
    e.preventDefault();el("search").value="";recentSearchOpen=true;renderDialogs();
  }else if(e.key==="Escape"&&!el("recent-search-panel").hidden){
    e.preventDefault();closeRecentSearches();
  }
});
el("dialog-filters").addEventListener("click",e=>{
  const b=e.target.closest("[data-filter]");if(!b)return;
  dialogFilter=b.dataset.filter;closeRecentSearches();renderDialogs();
});
el("back").addEventListener("click",navigateBack);
el("chat-tools").addEventListener("click",()=>setChatTools(!el("app").classList.contains("tools-open")));
el("banner-close").addEventListener("click",()=>notice());
el("jump-latest").addEventListener("click",toLatest);
el("jump-return").addEventListener("click",returnToJumpOrigin);
el("resume-reading").addEventListener("click",()=>void resumeReadingEarlier());
el("resume-reading-dismiss").addEventListener("click",()=>{if(readingResumeCurrent(readingResume)&&!readingResumeTask&&!el("privacy-cover").open){readingPositions.delete(peer);readingResume=null;updateJump();el("timeline").focus({preventScroll:true});}});
el("history-later").addEventListener("click",async()=>{
  if(!historyWindow||!historyForward.length||loadingLater||returningLatest)return;
  stopSearchScan();const seq=chatSeq;loadingLater=true;updateJump();notice();
  try{await fetchHistory("newer");}catch(e){handle(e);}
  finally{if(seq===chatSeq){loadingLater=false;updateJump();}}
});
el("jump-unread").addEventListener("click",jumpUnread);
el("unread-more").addEventListener("click",()=>void loadUnreadEarlier());
el("scroll-date-button").addEventListener("click",()=>{const key=el("scroll-date-button").dataset.dateKey;if(key)openDayPicker(key);});
el("day-load-older").addEventListener("click",()=>void loadDayEarlier());
el("day-picker-close").addEventListener("click",()=>closeDayPicker());
el("day-picker").addEventListener("cancel",e=>{e.preventDefault();closeDayPicker();});
el("day-picker").addEventListener("click",e=>{if(e.target===el("day-picker"))closeDayPicker();});
el("day-picker-list").addEventListener("click",e=>{const b=e.target.closest("[data-pick-day]");if(b)jumpToDay(b.dataset.pickDay);});
el("chat-info-prev").addEventListener("click",()=>moveAdjacentChat(-1));
el("chat-info-next").addEventListener("click",()=>moveAdjacentChat(1));
el("chat-info-unread-prev").addEventListener("click",()=>moveNextUnreadChat(-1));
el("chat-info-unread-next").addEventListener("click",()=>moveNextUnreadChat());
el("chat-info-bookmarks").addEventListener("click",openBookmarks);
el("bookmarks-close").addEventListener("click",()=>closeBookmarks());
el("message-bookmarks").addEventListener("cancel",e=>{e.preventDefault();closeBookmarks();});
el("message-bookmarks").addEventListener("click",e=>{if(e.target===el("message-bookmarks"))closeBookmarks();});
el("bookmarks-list").addEventListener("click",chooseBookmark);
el("bookmarks-list").addEventListener("keydown",e=>resultListKeys(e,el("bookmarks-list"),"[data-bookmark-message]","bookmarks-query"));
el("bookmarks-query").addEventListener("input",paintBookmarks);
el("bookmarks-query").addEventListener("keydown",e=>{
  if(e.defaultPrevented||e.isComposing||e.repeat||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||!el("message-bookmarks").open||el("privacy-cover").open)return;
  const results=el("bookmarks-list").querySelectorAll("[data-bookmark-message]");
  if(e.key==="ArrowDown"&&results.length){e.preventDefault();focusDialog(results[0]);}
  else if(e.key==="Enter"&&results.length===1){e.preventDefault();results[0].click();}
});
el("bookmarks-clear").addEventListener("click",clearChatBookmarks);
el("bookmarks-load-older").addEventListener("click",()=>void loadBookmarkEarlier());
el("bookmarks-load-latest").addEventListener("click",()=>void loadBookmarkEarlier("return"));
el("chat-info-date").addEventListener("click",()=>{closeChatInfo(false);openDayPicker();});
el("chat-info-start").addEventListener("click",()=>{closeChatInfo(false);toLoadedStart();});
el("chat-info-end").addEventListener("click",()=>{closeChatInfo(false);el("timeline").focus({preventScroll:true});void toLatest();});
el("room-name").addEventListener("click",openChatInfo);
el("room-avatar").addEventListener("click",openChatInfo);
el("chat-info-close").addEventListener("click",()=>closeChatInfo());
el("chat-info-favorite").addEventListener("click",favoriteChatFromInfo);
el("chat-info-reveal").addEventListener("click",revealChatInList);
el("chat-info").addEventListener("cancel",e=>{e.preventDefault();closeChatInfo();});
el("chat-info").addEventListener("click",e=>{if(e.target===el("chat-info"))closeChatInfo();});
el("chat-info-search").addEventListener("click",()=>{closeChatInfo(false);openMessageSearch();});
el("chat-info-global-search").addEventListener("click",()=>{if(!el("chat-info").open||chatInfoPeer!==peer||el("privacy-cover").open)return;closeChatInfo(false);openGlobalMessageSearch(true);});
el("chat-info-media").addEventListener("click",()=>{closeChatInfo(false);openMediaBrowser();});
el("chat-info-stats").addEventListener("click",e=>{
  const button=e.target.closest("[data-chat-media-kind]");
  if(!button||!el("chat-info").open||chatInfoPeer!==peer||phase!=="linked"||el("privacy-cover").open)return;
  const kind=button.dataset.chatMediaKind;closeChatInfo(false);openMediaBrowser(kind);
});
el("message-filter-toggle").addEventListener("click",()=>setMessageFiltersOpen(!el("message-search").classList.contains("message-filters-open")));
el("message-filter-reset").addEventListener("click",resetMessageFilters);
el("message-results-open").addEventListener("click",openMessageResults);
el("message-results-close").addEventListener("click",()=>closeMessageResults());
el("message-results").addEventListener("cancel",e=>{e.preventDefault();closeMessageResults();});
el("message-results").addEventListener("click",e=>{if(e.target===el("message-results"))closeMessageResults();});
el("message-results-select").addEventListener("click",selectMatchedMessages);
el("message-results-earlier").addEventListener("click",()=>{const b=el("message-results-earlier");if(el("message-results").open&&!b.hidden&&!b.disabled)void searchEarlier("results");});
el("message-results-list").addEventListener("click",chooseMessageResult);
el("message-results-list").addEventListener("keydown",e=>resultListKeys(e,el("message-results-list"),"[data-search-result]"));
el("find-message").addEventListener("click",()=>el("message-search").hidden?openMessageSearch():closeMessageSearch(true));
for(const [id,event] of [["message-query","input"],["message-kind","change"],["message-author","change"],["message-date","change"]])el(id).addEventListener(event,()=>{searchScan=null;searchScanResult="";messageMatch=null;updateMessageSearch(true);});
el("search-older").addEventListener("click",()=>void searchEarlier());
el("message-prev").addEventListener("click",()=>stepMessageSearch(-1));
el("message-next").addEventListener("click",()=>stepMessageSearch(1));
el("message-close").addEventListener("click",()=>closeMessageSearch(true));
el("message-query").addEventListener("keydown",e=>{
  if(e.isComposing||e.keyCode===229||e.repeat)return;
  if(e.key==="Escape"){e.preventDefault();closeMessageSearch(true);}
  if(e.key==="Enter"){e.preventDefault();stepMessageSearch(e.shiftKey?1:-1);}
});
el("timeline").addEventListener("scroll",()=>{if(unreadWhileBrowsing&&nearLatest())unreadWhileBrowsing=0;updateJump();},{passive:true});
el("retry-history").addEventListener("click",async()=>{
  if(!peer||historyState!=="error"||el("retry-history").disabled)return;
  historyState="loading";paintHistoryState();notice();
  try{await fetchHistory("open");}catch(e){handle(e);}
});
el("older").addEventListener("click",async()=>{
  const b=el("older");if(b.disabled||searchScan||bookmarkPage?.session.seq===chatSeq||unreadLoad?.seq===chatSeq||mediaPage?.seq===chatSeq||datePage?.seq===chatSeq)return;b.disabled=true;paintUnreadMore();
  try{await fetchHistory("older");}catch(e){handle(e);}finally{b.disabled=false;paintUnreadMore();}
});
for(const [value,label] of emojiChoices){const b=document.createElement("button");b.type="button";b.className="quiet";b.textContent=value;b.dataset.emoji=value;b.setAttribute("aria-label",label);b.title=label;b.addEventListener("click",()=>insertEmoji(value));el("emoji-grid").append(b);}
el("emoji-query").addEventListener("input",filterEmoji);
el("emoji-query").addEventListener("keydown",e=>{
  if(!validEmojiSession(emojiSession)||!el("emoji-picker").open||e.defaultPrevented||e.isComposing||e.repeat||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;
  const results=el("emoji-grid").querySelectorAll("[data-emoji]:not([hidden])");
  if(e.key==="ArrowDown"&&results.length){e.preventDefault();focusDialog(results[0]);}
  else if(e.key==="Enter"&&results.length===1){e.preventDefault();results[0].click();}
});
el("emoji-recent-grid").addEventListener("click",e=>{const b=e.target.closest("[data-recent-emoji]");if(b)insertEmoji(b.dataset.recentEmoji);});
el("emoji-open").addEventListener("click",openEmojiPicker);
el("emoji-close").addEventListener("click",()=>closeEmojiPicker());
el("emoji-picker").addEventListener("cancel",e=>{e.preventDefault();closeEmojiPicker();});
el("emoji-picker").addEventListener("click",e=>{if(e.target===el("emoji-picker"))closeEmojiPicker();});
el("draft-clear").addEventListener("click",clearOrRestoreDraft);
el("draft-undo-insert").addEventListener("click",undoDraftInsertion);
el("write").addEventListener("input",e=>{if(e.isTrusted)draftInsertUndo=null;composerState();});
// Some virtual keyboards dispatch the confirmation Enter without
// isComposing/keyCode 229. Track the actual composition lifecycle too.
// Older embedded Chromium may clear the unfocused textarea selection
// after a chat-switch click. Repair only that deferred native change,
// never focus the field or override a user's later edit/tap.
document.addEventListener("selectionchange",e=>{
  const g=draftRestoreGuard,f=el("write");
  if(!g||e.target!==f)return;
  draftRestoreGuard=null;
  if(g.id!==peer||g.seq!==chatSeq||g.epoch!==sessionEpoch||f.value!==g.text||document.activeElement===f||el("privacy-cover").open)return;
  if(f.selectionStart!==g.start||f.selectionEnd!==g.end||f.selectionDirection!==g.direction){f.setSelectionRange(g.start,g.end,g.direction);f.scrollTop=g.scroll;}
},true);
for(const type of ["focus","input"])el("write").addEventListener(type,()=>{draftRestoreGuard=null;});
el("write").addEventListener("compositionstart",()=>{composerComposing=true;});
el("write").addEventListener("compositionend",()=>{composerComposing=false;});
el("write").addEventListener("blur",()=>{composerComposing=false;});
el("write").addEventListener("keydown",e=>{
  if(composerComposing||e.defaultPrevented||e.key!=="Enter"||e.altKey||e.shiftKey||e.isComposing||e.keyCode===229)return;
  const explicit=e.ctrlKey||e.metaKey;if(!explicit&&!sendOnPlainEnter())return;
  e.preventDefault();
  if(!e.repeat&&!el("send").disabled)el("composer").requestSubmit(el("send"));
});
window.addEventListener("resize",fitViewport);
window.visualViewport?.addEventListener("resize",fitViewport);
async function sendComposerText(retry=false){
  if(!peer||busy||phase!=="linked"||el("privacy-cover").open||!retry&&composerComposing)return;
  const epoch=sessionEpoch,id=peer,prior=pending.get(id);
  if(retry&&(prior?.status!=="failed"||navigator.onLine===false||Date.now()<blockedUntil))return;
  const text=retry?prior.text:el("write").value;
  if(!text.trim()||text.length>4096||(!retry&&pendingFull(id,text)))return;
  if(!retry&&prior?.status==="failed"&&prior.text!==text)queuePriorPending(id,prior);
  busy=true;notice();
  const requestId=prior?.text===text?prior.key:crypto.randomUUID();
  pending.set(id,{text,key:requestId,status:"sending"});composerState();
  try{
    await api(route(id)+"/send","POST",{text,request_id:requestId});
    completePending(id);
    if(!retry&&drafts.get(id)===text){drafts.delete(id);draftPositions.delete(id);}
    if(!retry&&peer===id&&el("write").value===text)el("write").value="";
    composerState();
    if(peer===id){
      try{await fetchHistory(historyWindow?"return":"latest");}catch(err){handle(err);}
    }
  }catch(err){
    if(epoch===sessionEpoch&&!err.stale){
      pending.set(id,{text,key:requestId,status:"failed"});
      if(peer===id)handle(err);else if(err.status===401)handle(err);
    }
  }finally{
    if(epoch===sessionEpoch){busy=false;composerState();}
  }
}
el("composer").addEventListener("submit",e=>{e.preventDefault();void sendComposerText();});
el("review-pending-send").addEventListener("click",openPendingReview);
el("pending-review-close").addEventListener("click",()=>closePendingReview());
el("pending-review-retry").addEventListener("click",retryReviewedPending);
el("pending-review-dismiss").addEventListener("click",dismissReviewedPending);
el("pending-review-prev").addEventListener("click",()=>stepPendingReview(-1));
el("pending-review-next").addEventListener("click",()=>stepPendingReview(1));
el("pending-review").addEventListener("cancel",e=>{e.preventDefault();closePendingReview();});
el("pending-review").addEventListener("click",e=>{if(e.target===el("pending-review"))closePendingReview();});
el("retry-pending-send").addEventListener("click",()=>{const b=el("retry-pending-send");if(!b.hidden&&!b.disabled)void sendComposerText(true);});
el("chat-media").addEventListener("click",openMediaBrowser);
el("media-browser-close").addEventListener("click",()=>closeMediaBrowser());
el("media-browser").addEventListener("cancel",e=>{e.preventDefault();closeMediaBrowser();});
el("media-browser").addEventListener("click",e=>{if(e.target===el("media-browser"))closeMediaBrowser();});
el("media-copy-all-links").addEventListener("click",()=>void copyCatalogLinks());
el("media-load-photo-batch").addEventListener("click",loadCatalogPhotoBatch);
el("media-load-older").addEventListener("click",()=>void loadMediaEarlier());
for(const id of ["media-month","media-order"])el(id).addEventListener("change",()=>{mediaCopyEpoch++;mediaCopyStatus("");paintMediaBrowser();});
el("media-list").addEventListener("keydown",e=>resultListKeys(e,el("media-list"),"[data-media-message]","media-query"));
el("media-query").addEventListener("keydown",e=>{
  if(e.defaultPrevented||e.isComposing||e.repeat||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||!el("media-browser").open||el("privacy-cover").open)return;
  const results=el("media-list").querySelectorAll("[data-media-message]");
  if(e.key==="ArrowDown"&&results.length){e.preventDefault();focusDialog(results[0]);}
  else if(e.key==="Enter"&&results.length===1){e.preventDefault();results[0].click();}
});
el("media-query").addEventListener("input",()=>{mediaCopyEpoch++;mediaCopyStatus("");paintMediaBrowser();});
el("media-filters").addEventListener("click",e=>{const b=e.target.closest("[data-media-filter]");if(!b)return;mediaCopyEpoch++;mediaCopyStatus("");mediaFilter=b.dataset.mediaFilter;paintMediaBrowser();});
el("media-list").addEventListener("click",e=>{
  const copy=e.target.closest("[data-catalog-copy-link]");if(copy){void copyCatalogLink(copy);return;}
  const action=e.target.closest("[data-catalog-action]");
  if(action){
    if(action.disabled||!peer||phase!=="linked")return;
    const kind=action.dataset.catalogAction;
    if(kind==="photo-load"){
      if(!el("media-browser").open||el("privacy-cover").open||navigator.onLine===false)return;
      const item=mediaRecords().find(m=>m.id===action.dataset.catalogId),target=messageEntry(action.dataset.catalogId)?.querySelector(".photo-preview");
      if(item?.photoState!=="missing"||!target)return;
      queuePicture(target);paintMediaBrowser();return;
    }
    if(kind==="photo"){
      const item=mediaRecords().find(m=>m.id===action.dataset.catalogId);
      if(!item?.photoKey||!pictureCache.get(item.photoKey))return;
      const records=new Map(mediaRecords().map(m=>[m.id,m.photoKey]));
      const photoKeys=[...el("media-list").querySelectorAll('[data-catalog-action="photo"]')].map(b=>records.get(b.dataset.catalogId)).filter(Boolean);
      const catalog={epoch:sessionEpoch,seq:chatSeq,peer,id:item.id,filter:mediaFilter,query:el("media-query").value,month:el("media-month").value,order:el("media-order").value,photoKeys};
      jumpToMediaMessage(item.id);openPhotoViewer(item.photoKey,catalog);return;
    }
    if(downloadTask||!["file","audio","video","media-preview","text-preview"].includes(kind))return;
    const id=action.dataset.catalogId,entry=[...el("messages").querySelectorAll("[data-message-id]")].find(n=>n.dataset.messageId===id);
    const target=entry?.querySelector("[data-"+kind+"]");if(!target||target.disabled)return;
    const mediaIds=[...new Set([...el("media-list").querySelectorAll('[data-catalog-action="audio"],[data-catalog-action="video"],[data-catalog-action="media-preview"]')].map(b=>b.dataset.catalogId))];
    const catalog=kind==="file"?null:{epoch:sessionEpoch,seq:chatSeq,peer,id,filter:mediaFilter,query:el("media-query").value,month:el("media-month").value,order:el("media-order").value,mediaIds};
    jumpToMediaMessage(id);target.focus({preventScroll:true});void downloadAttachment(target,catalog);return;
  }
  const b=e.target.closest("[data-media-message]");if(b){const target=jumpToMediaMessage(b.dataset.mediaMessage);if(target)(target.querySelector("[data-message-menu]")||el("timeline")).focus({preventScroll:true});}
});
function clearPhotoPan(){
  const stage=el("photo-stage"),p=photoPan;photoPan=null;stage.classList.remove("panning");
  if(p&&stage.hasPointerCapture?.(p.id))try{stage.releasePointerCapture(p.id);}catch{}
}
function startPhotoPan(e){
  const stage=el("photo-stage");
  if(!viewerKey||!el("photo-viewer").open||el("privacy-cover").open||!stage.classList.contains("zoomed")||e.pointerType!=="mouse"||e.button!==0)return false;
  photoPan={id:e.pointerId,key:viewerKey,x:e.clientX,y:e.clientY,left:stage.scrollLeft,top:stage.scrollTop,moved:false};
  return true;
}
function movePhotoPan(e){
  const p=photoPan,stage=el("photo-stage");
  if(!p||e.pointerId!==p.id||p.key!==viewerKey)return false;
  if(!(e.buttons&1)){clearPhotoPan();return false;}
  const dx=e.clientX-p.x,dy=e.clientY-p.y;
  if(!p.moved&&Math.hypot(dx,dy)<5)return true;
  if(!p.moved){p.moved=true;stage.classList.add("panning");try{stage.setPointerCapture(e.pointerId);}catch{}}
  stage.scrollLeft=p.left-dx;stage.scrollTop=p.top-dy;e.preventDefault();return true;
}
function zoomPhotoAt(x,y){
  if(!viewerKey||!el("photo-viewer").open||el("privacy-cover").open)return;
  const stage=el("photo-stage"),rect=stage.getBoundingClientRect();
  setPhotoZoom(!stage.classList.contains("zoomed"),{x:Math.max(0,Math.min(rect.width,x-rect.left)),y:Math.max(0,Math.min(rect.height,y-rect.top))});
}
// The two-finger gesture changes only the local preview's 1×/2× mode.
 // Preserve one-finger scroll/pan and all page zoom outside the viewer.
 function photoTouchDistance(a,b){return Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);}
 el("photo-stage").addEventListener("touchstart",e=>{
   if(!viewerKey||!el("photo-viewer").open||el("privacy-cover").open||e.touches.length!==2)return;
   const a=e.touches[0],b=e.touches[1],gap=photoTouchDistance(a,b);
   if(gap<12)return;
   photoSwipe=null;photoTap=null;photoPinch={key:viewerKey,gap,zoomed:el("photo-stage").classList.contains("zoomed"),done:false};
   if(e.cancelable)e.preventDefault();
 },{passive:false});
 el("photo-stage").addEventListener("touchmove",e=>{
   const p=photoPinch;
   if(!p||p.key!==viewerKey||e.touches.length!==2||!el("photo-viewer").open||el("privacy-cover").open)return;
   if(e.cancelable)e.preventDefault();
   if(p.done)return;
   const a=e.touches[0],b=e.touches[1],ratio=photoTouchDistance(a,b)/p.gap;
   if((!p.zoomed&&ratio>=1.25)||(p.zoomed&&ratio<=.8)){
     p.done=true;photoTouchZoomAt=Date.now();zoomPhotoAt((a.clientX+b.clientX)/2,(a.clientY+b.clientY)/2);
   }
 },{passive:false});
 for(const event of ["touchend","touchcancel"])el("photo-stage").addEventListener(event,e=>{
   if(photoPinch&&(event==="touchcancel"||!e.touches.length)){photoPinch=null;photoSwipe=null;photoTap=null;}
 },{passive:true});
 el("photo-stage").addEventListener("pointerdown",e=>{
  if(photoPinch){photoSwipe=null;photoTap=null;return;}
  if(startPhotoPan(e))return;
  if(!el("photo-viewer").open||e.pointerType!=="touch"||!e.isPrimary){photoSwipe=null;photoTap=null;return;}
  photoSwipe={id:e.pointerId,x:e.clientX,y:e.clientY,key:viewerKey,at:Date.now(),moved:false,zoomed:el("photo-stage").classList.contains("zoomed")};
});
el("photo-stage").addEventListener("pointermove",e=>{
  if(movePhotoPan(e))return;
  if(photoSwipe&&photoSwipe.id===e.pointerId&&Math.hypot(e.clientX-photoSwipe.x,e.clientY-photoSwipe.y)>10){photoSwipe.moved=true;photoTap=null;}
});
el("photo-stage").addEventListener("pointercancel",()=>{clearPhotoPan();photoSwipe=null;photoTap=null;});
el("photo-stage").addEventListener("lostpointercapture",clearPhotoPan);
el("photo-stage").addEventListener("pointerleave",()=>{if(photoPan&&!photoPan.moved)clearPhotoPan();});
el("photo-stage").addEventListener("pointerup",e=>{
  if(photoPan?.id===e.pointerId){clearPhotoPan();return;}
  const gesture=photoSwipe;photoSwipe=null;
  if(!gesture||gesture.id!==e.pointerId||gesture.key!==viewerKey||!el("photo-viewer").open||Date.now()-gesture.at>1000){photoTap=null;return;}
  const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y,now=Date.now();
  if(!gesture.moved&&Math.hypot(dx,dy)<=10&&now-gesture.at<300){
    const previous=photoTap;
    if(previous&&previous.key===viewerKey&&previous.zoomed===gesture.zoomed&&now-previous.at<350&&Math.hypot(previous.x-e.clientX,previous.y-e.clientY)<=30){
      photoTouchZoomAt=now;zoomPhotoAt(e.clientX,e.clientY);return;
    }
    photoTap={key:viewerKey,zoomed:gesture.zoomed,x:e.clientX,y:e.clientY,at:now};return;
  }
  photoTap=null;
  if(!gesture.zoomed&&!el("photo-stage").classList.contains("zoomed")&&Math.abs(dx)>=45&&Math.abs(dx)>Math.abs(dy)*1.5)stepPhotoViewer(dx<0?1:-1);
});
el("photo-stage").addEventListener("dblclick",e=>{
  // A touch double tap may also emit a compatibility dblclick.
  if(Date.now()-photoTouchZoomAt<500)return;
  e.preventDefault();zoomPhotoAt(e.clientX,e.clientY);
});
el("photo-save-preview").addEventListener("click",savePhotoPreview);
el("photo-viewer-file").addEventListener("click",downloadPhotoFile);
for(const kind of ["photo","audio","text"])el(kind+"-jump-message").addEventListener("click",()=>jumpFromViewer(kind));
for(const kind of ["photo","audio","text"])el(kind+"-back-catalog").addEventListener("click",()=>returnViewerCatalog(kind));
el("photo-viewer-close").addEventListener("click",()=>closePhotoViewer());
el("photo-zoom").addEventListener("click",()=>setPhotoZoom(!el("photo-stage").classList.contains("zoomed")));
el("photo-rotate").addEventListener("click",()=>{if(viewerKey&&el("photo-viewer").open&&!el("privacy-cover").open)setPhotoRotation(photoRotation+90);});
el("photo-viewer-prev").addEventListener("click",()=>stepPhotoViewer(-1));
el("photo-viewer-next").addEventListener("click",()=>stepPhotoViewer(1));
el("photo-viewer").addEventListener("cancel",e=>{e.preventDefault();closePhotoViewer();});
el("photo-viewer").addEventListener("click",e=>{if(e.target===el("photo-viewer"))closePhotoViewer();});
document.addEventListener("keydown",e=>{
  if(!el("photo-viewer").open)return;
  if(el("photo-stage").classList.contains("zoomed")&&document.activeElement===el("photo-stage"))return;
  if(e.key==="ArrowLeft"){e.preventDefault();stepPhotoViewer(-1);}
  if(e.key==="ArrowRight"){e.preventDefault();stepPhotoViewer(1);}
});
el("audio-viewer").addEventListener("keydown",e=>{
  if(e.defaultPrevented||e.repeat||e.isComposing||e.keyCode===229||e.ctrlKey||e.metaKey||e.shiftKey||!el("audio-viewer").open||el("privacy-cover").open||!audioMid||e.target.closest("input,textarea,select,audio,video,[contenteditable]"))return;
  let action=null;
  if(!e.altKey&&e.key==="ArrowLeft")action="media-back";
  if(!e.altKey&&e.key==="ArrowRight")action="media-forward";
  if(e.altKey&&e.key==="ArrowUp")action="media-prev-item";
  if(e.altKey&&e.key==="ArrowDown")action="media-next-item";
  const button=action&&el(action);
  if(!button||button.disabled)return;
  e.preventDefault();button.click();
});
el("media-prev-item").addEventListener("click",()=>switchMediaItem(-1));
el("media-next-item").addEventListener("click",()=>switchMediaItem(1));
el("media-back").addEventListener("click",()=>seekMedia(-10));
el("media-forward").addEventListener("click",()=>seekMedia(10));
el("media-rate").addEventListener("change",()=>{const p=activeMediaPlayer(),v=el("media-rate").value;if(p&&mediaRateChoices.includes(v)){mediaRates[p.id==="video-player"?"video":"audio"]=Number(v);p.playbackRate=Number(v);}});
for(const id of ["audio-player","video-player"])for(const event of ["loadedmetadata","durationchange","ratechange","emptied"])el(id).addEventListener(event,()=>{updateMediaControls();if(event==="loadedmetadata"||event==="durationchange")restoreMediaPosition(el(id));});
el("media-download-original").addEventListener("click",downloadMediaOriginal);
el("audio-close").addEventListener("click",()=>closeAudioViewer());
el("audio-viewer").addEventListener("cancel",e=>{e.preventDefault();closeAudioViewer();});
el("audio-viewer").addEventListener("click",e=>{if(e.target===el("audio-viewer"))closeAudioViewer();});
for(const id of ["audio-player","video-player"])el(id).addEventListener("error",()=>{if(audioUrl&&!el(id).hidden)el("audio-status").textContent="Браузер не поддерживает этот медиафайл. Можно скачать его отдельно.";});
el("text-line-form").addEventListener("submit",e=>{e.preventDefault();jumpTextLine();});
el("text-find").addEventListener("input",findText);
el("text-find").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing){e.preventDefault();stepTextHit(e.shiftKey?-1:1);}});
el("text-prev").addEventListener("click",()=>stepTextHit(-1));
el("text-next").addEventListener("click",()=>stepTextHit(1));
el("text-wrap").addEventListener("click",()=>{if(!textMid)return;setTextWrap(el("text-wrap").getAttribute("aria-pressed")!=="true");if(textHits.length||textLineRange)paintTextHit(true);});
el("text-download").addEventListener("click",downloadTextOriginal);
el("text-copy").addEventListener("click",()=>void copyTextFile());
el("text-copy-fragment").addEventListener("pointerdown",e=>{if(!el("text-copy-fragment").disabled)e.preventDefault();});
el("text-copy-fragment").addEventListener("click",()=>void copyTextFile(true));
el("select-messages").addEventListener("click",()=>setSelection(!selectionMode));
el("selection-close").addEventListener("click",()=>setSelection(false));
el("selection-all").addEventListener("click",toggleAllSelected);
el("selection-range").addEventListener("click",armSelectionRange);
el("selection-export").addEventListener("click",exportSelection);
el("selection-more").addEventListener("click",()=>{if(selectionMode)setSelectionExtras(!el("selection-bar").classList.contains("selection-more-open"));});
el("selection-copy").addEventListener("click",()=>void copySelection());
el("selection-copy-meta").addEventListener("click",()=>void copySelection(true));
el("selection-quote").addEventListener("click",quoteSelection);
el("selection-share").addEventListener("click",shareSelectedText);
el("hide-screen").addEventListener("click",hideScreen);
el("show-screen").addEventListener("click",showScreen);
el("privacy-cover").addEventListener("cancel",e=>{e.preventDefault();});
el("privacy-cover").addEventListener("close",()=>{if(!el("privacy-cover").open)document.body.classList.remove("privacy-hidden");});
el("text-viewer-close").addEventListener("click",()=>closeTextViewer());
el("text-viewer").addEventListener("cancel",e=>{e.preventDefault();closeTextViewer();});
el("text-viewer").addEventListener("click",e=>{if(e.target===el("text-viewer"))closeTextViewer();});
el("message-actions-close").addEventListener("click",()=>closeMessageMenu());
el("message-actions").addEventListener("cancel",e=>{e.preventDefault();closeMessageMenu();});
el("message-actions").addEventListener("click",e=>{if(e.target===el("message-actions"))closeMessageMenu();});
el("message-actions-list").addEventListener("click",messageMenuAction);
function cancelMessagePress(){messagePress=null;}
el("messages").addEventListener("pointerdown",e=>{
  if(e.pointerType!=="touch"){cancelMessagePress();return;}
  if(!e.isPrimary||e.target.closest("a,button,input,textarea")||getSelection()?.toString()||el("message-actions").open){cancelMessagePress();return;}
  const entry=e.target.closest("[data-message-id]");
  if(!entry?.querySelector("[data-message-menu]")){cancelMessagePress();return;}
  messagePress={pointerId:e.pointerId,id:entry.dataset.messageId,x:e.clientX,y:e.clientY,at:performance.now(),epoch:sessionEpoch,seq:chatSeq};
});
document.addEventListener("pointerdown",e=>{if(e.pointerType==="touch"&&!e.isPrimary)cancelMessagePress();},{capture:true,passive:true});
document.addEventListener("pointermove",e=>{
  const p=messagePress;if(p?.pointerId===e.pointerId&&Math.hypot(e.clientX-p.x,e.clientY-p.y)>10)cancelMessagePress();
},{passive:true});
document.addEventListener("pointercancel",cancelMessagePress,{passive:true});
el("timeline").addEventListener("scroll",cancelMessagePress,{passive:true});
document.addEventListener("selectionchange",()=>{if(getSelection()?.toString())cancelMessagePress();if(el("text-viewer").open)paintTextCopyControls();});
document.addEventListener("pointerup",e=>{
  const p=messagePress;cancelMessagePress();
  if(!p||e.pointerType!=="touch"||p.pointerId!==e.pointerId||p.epoch!==sessionEpoch||p.seq!==chatSeq||performance.now()-p.at<550||
    Math.hypot(e.clientX-p.x,e.clientY-p.y)>10||getSelection()?.toString()||el("privacy-cover").open)return;
  const entry=e.target.closest("[data-message-id]");if(entry?.dataset.messageId!==p.id)return;
  messageClickGuard={x:e.clientX,y:e.clientY,until:performance.now()+250};
  openMessageMenu(p.id);
},{passive:true});
document.addEventListener("click",e=>{
  const guard=messageClickGuard;messageClickGuard=null;
  if(guard&&performance.now()<guard.until&&e.detail>0&&Math.hypot(e.clientX-guard.x,e.clientY-guard.y)<18&&e.target.closest("#message-actions,#messages")){
    e.preventDefault();e.stopImmediatePropagation();
  }
},true);
el("messages").addEventListener("pointerdown",e=>{
  const menu=e.target.closest("[data-message-menu]");
  if(menu&&e.button===0&&messageSelectedFragment(menu.dataset.messageMenu))e.preventDefault();
});
el("messages").addEventListener("contextmenu",e=>{
  const entry=e.target.closest("[data-message-id]");
  if(!entry||e.target.closest("a,button,input,textarea")||getSelection()?.toString())return;
  if(!entry.querySelector("[data-message-menu]"))return;
  if(e.pointerType==="touch"||messagePress){
    if(messagePress&&performance.now()-messagePress.at>=450)e.preventDefault();
    return;
  }
  e.preventDefault();openMessageMenu(entry.dataset.messageId);
});
el("messages").addEventListener("keydown",e=>{
  const menu=e.target.closest("[data-message-menu]");
  if(!menu||e.defaultPrevented||e.isComposing||e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||!peer||phase!=="linked"||el("privacy-cover").open)return;
  if(e.key==="ContextMenu"||e.shiftKey&&e.key==="F10"){e.preventDefault();openMessageMenu(menu.dataset.messageMenu);return;}
  if(e.shiftKey)return;
  if(e.key==="Escape"){e.preventDefault();el("timeline").focus({preventScroll:true});return;}
  if(!["ArrowUp","ArrowDown","Home","End"].includes(e.key))return;
  const buttons=[...el("messages").querySelectorAll("[data-message-menu]")],i=buttons.indexOf(menu);
  if(i<0)return;e.preventDefault();
  const next=e.key==="Home"?buttons[0]:e.key==="End"?buttons.at(-1):buttons[Math.max(0,Math.min(buttons.length-1,i+(e.key==="ArrowUp"?-1:1)))];
  focusDialog(next);
});
el("messages").addEventListener("click",async(e)=>{
  const sender=e.target.closest("[data-search-author-message]");if(sender){searchMessageAuthor(sender.dataset.searchAuthorMessage);return;}
  const day=e.target.closest("[data-day-jump]");if(day){openDayPicker(day.dataset.dayJump);return;}
  const menu=e.target.closest("[data-message-menu]");if(menu){openMessageMenu(menu.dataset.messageMenu);return;}
  const choice=e.target.closest("[data-select-message]");if(choice){
    chooseSelectedMessage(choice.dataset.selectMessage,e.shiftKey);return;
  }
  const photo=e.target.closest(".photo-preview");if(photo&&!photo.disabled){openPhotoViewer(photo.dataset.pictureKey);return;}
  const b=e.target.closest("[data-file],[data-audio],[data-video],[data-media-preview],[data-text-preview]");if(b)await downloadAttachment(b);
});
async function downloadAttachment(b,catalog=null){
  if(!b||!b.isConnected||!peer||b.disabled||downloadTask||phase!=="linked"||el("privacy-cover").open)return;
  const task={epoch:sessionEpoch,origin:apiOrigin,id:peer,seq:chatSeq,mid:b.dataset.file||b.dataset.audio||b.dataset.video||b.dataset.mediaPreview||b.dataset.textPreview,audio:!!b.dataset.audio,video:!!b.dataset.video,generic:!!b.dataset.mediaPreview,text:!!b.dataset.textPreview,catalog,controller:new AbortController()};
  downloadRetry=null;downloadTask=task;paintDownloadButtons();downloadNotice("Загрузка вложения…",true);
  armDownloadIdle(task);task.totalTimer=setTimeout(()=>{if(downloadTask===task)cancelDownload("Превышено общее время загрузки (3 минуты). Повторите попытку.",true);},180000);
  try{
    const headers=access&&accessOrigin===apiOrigin?{Authorization:"Bearer "+access}:{};
    const r=await fetch(apiUrl(route(task.id)+"/file/"+encodeURIComponent(task.mid)),{headers,credentials:apiCredentials(),cache:"no-store",signal:task.controller.signal});
    checkDownload(task);
    if(!r.ok){const err=new Error("Не удалось скачать вложение.");err.status=r.status;err.retry=r.status===429?Math.max(1,Number(r.headers.get("Retry-After"))||15):0;throw err;}
    const blob=await boundedFile(r,task);checkDownload(task);
    const entry=rows.find(m=>String(m.id)===task.mid),name=downloadFilename(r.headers.get("Content-Disposition"),entry?.media?.label);
    if(task.text){await openTextViewer(blob,name,task);downloadNotice("");return;}
    if(task.audio||task.video||task.generic){
      const mime=task.generic?await genericMediaMime(blob,name):task.audio?await audioMime(blob,audioExtension(name)||audioExtension(entry?.media?.label)):await videoMime(blob,videoExtension(name)||videoExtension(entry?.media?.label));checkDownload(task);
      if(!mime)throw new Error(task.generic?"Не удалось определить поддерживаемый медиаформат. Можно скачать вложение.":task.video?"Неподдерживаемый видеофайл. Попробуйте скачать вложение.":"Неподдерживаемый аудиофайл. Попробуйте скачать вложение.");
      openAudioViewer(blob,mime,name==="telegram.bin"?(mime.startsWith("video/")?"Видеовложение":"Аудиовложение"):name,task.mid,name,task.catalog);downloadNotice("");return;
    }
    const url=URL.createObjectURL(blob),a=node("a");
    a.href=url;a.download=name;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
    downloadNotice("Файл передан браузеру.",false,{name,size:blob.size});
  }catch(err){
    if(downloadTask===task&&!err.stale){
      task.controller.abort();
      if(err.retry)blockedUntil=Date.now()+err.retry*1000;
      if(err instanceof TypeError||err.status===408||err.status===429||err.status>=500)rememberDownloadRetry(task);
      downloadNotice(err.message||"Не удалось скачать вложение.");
      if(err.status===401)handle(err);else if(err.retry)paintSync();
    }
  }finally{
    clearDownloadTimers(task);if(downloadTask===task){downloadTask=null;paintDownloadButtons();show("download-cancel",false);}
  }
}
el("download-dismiss").addEventListener("click",dismissDownloadNotice);
el("download-retry").addEventListener("click",retryDownload);
el("download-cancel").addEventListener("click",()=>cancelDownload("Загрузка отменена."));
el("refresh-chats").addEventListener("click",()=>void refreshLinked(true));
async function checkConnection(){
  if(!booted||busy||bg||document.hidden||Date.now()<blockedUntil||navigator.onLine===false||!(phase==="qr"||phase==="other"))return;
  const epoch=sessionEpoch,rev=loginStateRev;bg=true;paintConnectionCheck();
  try{await refreshState();}
  catch(e){if(epoch===sessionEpoch&&rev===loginStateRev)handle(e);}
  finally{if(epoch===sessionEpoch){bg=false;paintSync();if(phase==="linked"&&!lastSync)void refreshLinked(true,true);}}
}
el("check-connection").addEventListener("click",()=>void checkConnection());
window.addEventListener("offline",()=>{paintSync();paintMediaBrowser();});
window.addEventListener("online",()=>{paintSync();paintMediaBrowser();if(phase==="linked"){void refreshLinked(true);void processPictures();}else void checkConnection();});
document.addEventListener("visibilitychange",()=>{if(document.hidden){cancelMessagePress();if(privacyAuto&&phase==="linked")hideScreen();return;}if(!document.hidden){if(phase==="qr")paintQrClock();if(phase==="linked")void refreshLinked(true);else void checkConnection();}});
setInterval(async()=>{
  if(phase==="linked"){paintSync();if(!document.hidden)await refreshLinked();else await refreshBrowserUnread();return;}
  paintConnectionCheck();await checkConnection();
},4000);
setupTheme();setupTextSize();setupPrivacy();fitViewport();void boot();
