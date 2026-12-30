/**
 * OSINT Panel 4.2 home workspace.
 * Keeps navigation/API integration while adding searchable categories and local favorites.
 */
const API="/api";
const GRAPH_EMBED_PARAMS=new URLSearchParams(location.search);
const GRAPH_EMBED_MODE=GRAPH_EMBED_PARAMS.get("graph_embed")==="1";
const GRAPH_EMBED_COMPANY_ID=GRAPH_EMBED_PARAMS.get("company_id")||"unknown";
const GRAPH_EMBED_LAYOUT_KEY="osint-panel-company-graph-layout-v1:"+GRAPH_EMBED_COMPANY_ID;
if(GRAPH_EMBED_MODE){
 document.documentElement.classList.add("graph-embed-mode");
 const embedStyle=document.createElement("style");
 embedStyle.textContent=`
 html.graph-embed-mode,html.graph-embed-mode body{width:100%!important;height:100%!important;min-height:0!important;margin:0!important;padding:0!important;background:#070e1a!important;overflow:hidden!important;scrollbar-width:none!important}
 html.graph-embed-mode body::-webkit-scrollbar,html.graph-embed-mode *::-webkit-scrollbar{display:none!important;width:0!important;height:0!important}
 html.graph-embed-mode .dashboard-shell,html.graph-embed-mode .dashboard-main{display:block!important;width:100%!important;height:100%!important;min-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important}
 html.graph-embed-mode .topbar,html.graph-embed-mode #main-content>:not(#investigation-graph-panel){display:none!important}
 html.graph-embed-mode #main-content{display:block!important;width:100%!important;height:100%!important;min-height:0!important;margin:0!important;padding:0!important;max-width:none!important;overflow:hidden!important}
 html.graph-embed-mode #investigation-graph-panel{display:flex!important;flex-direction:column!important;gap:0!important;margin:0!important;padding:8px!important;width:100%!important;height:100%!important;max-width:none!important;min-height:0!important;border:0!important;border-radius:0!important;box-shadow:none!important;overflow:hidden!important}
 html.graph-embed-mode:not(.company-graph-mounted) #investigation-graph-panel{visibility:hidden!important}
 html.graph-embed-mode .graph-heading{flex:0 0 auto;padding:4px 8px 8px!important}
 html.graph-embed-mode .graph-toolbar{flex:0 0 auto;padding:5px 8px!important;gap:6px!important}
 html.graph-embed-mode .graph-canvas-wrap{flex:1 1 auto!important;height:auto!important;min-height:0!important;max-height:none!important;overflow:hidden!important}
 html.graph-embed-mode .graph-workspace-bottom-toggle,html.graph-embed-mode .graph-workspace-bottom,html.graph-embed-mode .graph-bottomline,html.graph-embed-mode .graph-conflict-summary{display:none!important}
 html.graph-embed-mode #graph-save-investigation,html.graph-embed-mode #graph-add-node,html.graph-embed-mode #graph-link-nodes,html.graph-embed-mode #graph-find-path,html.graph-embed-mode #graph-check-conflicts,html.graph-embed-mode #graph-open-timeline,html.graph-embed-mode .graph-export-menu,html.graph-embed-mode #graph-clear-button,html.graph-embed-mode #graph-import-button,html.graph-embed-mode .graph-investigation-controls{display:none!important}
 `;
 document.head.append(embedStyle);
}
let graphReplayReadOnly=false;
function graphReplayWriteBlocked(){
 if(!graphReplayReadOnly)return false;
 const status=document.getElementById("graph-import-status");
 if(status)status.textContent="Архивный снимок доступен только для чтения. Вернитесь к общей карте, чтобы вносить изменения.";
 return true;
}
const TAB_ICONS={
 "domain-tools":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg>',
 "username-tools":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
 "ai-agent":'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5a3 3 0 1 0-6 0 4 4 0 0 0-2 6 4 4 0 0 0 1 6 4 4 0 1 0 7 1z"/><path d="M12 5a3 3 0 1 1 6 0 4 4 0 0 1 2 6 4 4 0 0 1-1 6 4 4 0 1 1-7 1z"/></svg>',
 history:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
 settings:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19 13.5a7 7 0 0 0 0-3l2-1.5-2-3.5-2.4 1a7 7 0 0 0-2.6-1.5L13.5 2h-4L9 5a7 7 0 0 0-2.6 1.5L4 5.5 2 9l2 1.5a7 7 0 0 0 0 3L2 15l2 3.5 2.4-1A7 7 0 0 0 9 19l.5 3h4l.5-3a7 7 0 0 0 2.6-1.5l2.4 1 2-3.5z"/></svg>'
};
const DOMAIN_TOOLS_IDS=["theharvester","domain-search","shodan","subfinder","dnsx"];
const USERNAME_TOOLS_IDS=["sherlock","maigret","social-analyzer","blackbird"];
const HUB_CARDS=[
 {id:"domain-tools",href:"/domain/",title:"Анализ доменов",desc:"WHOIS, DNS, поддомены и открытая инфраструктура.",category:"recon",icon:"◎"},
 {id:"ip-rdap",href:"/p/ip-rdap/",title:"IP / RDAP",desc:"Пассивная информация о публичном IP: сеть, организация-владелец, страна и даты регистрации.",category:"recon",icon:"⌁"},
 {id:"nmap",href:"/modules/nmap/",title:"Nmap / Network Intelligence",desc:"Проверка портов и служб одного собственного или разрешённого узла.",category:"recon",icon:"⌖"},
 {id:"spiderfoot",href:"/modules/spiderfoot/",title:"SpiderFoot",desc:"Автоматизированная OSINT-разведка по доменам, IP, email и другим публичным идентификаторам.",category:"recon",icon:"◉"},
 {id:"username-tools",href:"/username/",title:"Поиск username",desc:"Проверка публичных профилей по имени пользователя.",category:"recon",icon:"＠"},
 {id:"google-osint",href:"/p/google-osint/",title:"Email OSINT",desc:"Публичные сигналы и проверка доступных источников по email.",category:"identity",icon:"✉"},
 {id:"phone-lookup",href:"/modules/phone-lookup/",title:"Поиск по номеру телефона",desc:"Анализ телефонного номера и доступных публичных сведений.",category:"identity",icon:"☎"},
 {id:"anonsms",href:"/p/anonsms/",title:"AnonSMS",desc:"Отправка SMS через Textbelt адресатам, согласившимся получать сообщения.",category:"laboratory",icon:"SMS",lab:true,badge:"SMS"},
 {id:"person-intelligence",href:"/modules/person-intelligence/",title:"Поиск по ФИО",desc:"Поиск человека в локальной базе по полному ФИО, имени, фамилии, отчеству или части строки.",category:"identity",icon:"⌕"},
 {id:"photo-workspace",href:"/modules/photo-workspace/",title:"GeoHunter",desc:"Расширенная фоторазведка: EXIF/GPS, карта, OCR/QR, форензика и обнаружение лиц.",category:"media",icon:"⌖"},
 {id:"grabcam",href:"/p/grabcam/",title:"GrabCam",desc:"Демонстрация разрешений браузера и получения снимка только после явного согласия пользователя.",category:"laboratory",icon:"◉",lab:true,badge:"CONSENT DEMO"},
 {id:"link-inspector",href:"/p/link-inspector/",title:"Анализ редиректов URL",desc:"Безопасный просмотр HTTP-цепочки, статус-кодов и конечного домена без открытия ссылки в основном браузере.",category:"laboratory",icon:"↗",lab:true,badge:"LINK INSPECTOR"},
];
let activeFilter="all";
let loadedTools=[];
let loadedNavigation=[];
function escapeHtml(value){return String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function loadTools(){const response=await fetch(API+"/tools",{headers:{Accept:"application/json"}});if(!response.ok)throw new Error("Не удалось загрузить список инструментов");return response.json();}
async function loadNavigation(){
 try{
  const response=await fetch(API+"/navigation",{headers:{Accept:"application/json"},cache:"no-store"});
  if(!response.ok)return [];
  const data=await response.json();
  return Array.isArray(data.modules)?data.modules:[];
 }catch(_){return [];}
}
function displayToolName(name,id){
 const key=String(name||"").trim().toLocaleLowerCase("en");
 const moduleId=String(id||"").trim().toLocaleLowerCase("en");
 const labels={
  "intelligence center":"Центр разведки",
  "person intelligence":"Поиск по ФИО",
  "phone number intelligence":"Поиск по номеру телефона",
  "phone intelligence":"Поиск по номеру телефона",
  "people database":"База людей",
  "phone lookup":"Поиск по номеру телефона"
 };
 const idLabels={
  "intelligence-center":"Центр разведки",
  "person-intelligence":"Поиск по ФИО",
  "phone-number-intelligence":"Поиск по номеру телефона",
  "phone-lookup":"Поиск по номеру телефона",
  "people-database":"База людей",
  "people-database-ui":"База людей"
 };
 return labels[key]||idLabels[moduleId]||name||id;
}
function applyNavigationModules(items){
 const cardIdMap={"domain-workspace":"domain-tools","username-workspace":"username-tools"};
 const categoryMap={domain:"recon",network:"recon",identity:"identity",photo:"media",education:"media",utility:"analysis",workspace:"workspace"};
 items.forEach(module=>{
  // People Database is intentionally hidden from homepage navigation.
  if(["intelligence-center","people-database","people-database-ui","corporate-intelligence","corporation-intelligence"].includes(String(module.id||"").toLowerCase()))return;
  // AI Agent is available from the Admin menu, not as a homepage tool card.
  if(["history","settings","admin","ai-agent"].includes(module.id))return;
  const cardId=cardIdMap[module.id]||module.id;
  const existing=HUB_CARDS.find(card=>card.id===cardId);
  if(existing){
   existing.href=module.href;
  }else{
   HUB_CARDS.push({
    id:cardId,
    href:module.href,
    title:displayToolName(module.name,module.id),
    desc:module.description||"Модуль OSINT Panel.",
    category:categoryMap[module.category]||"workspace",
    icon:"◈"
   });
  }
 });
}

function iconSpan(id){return TAB_ICONS[id]?'<span class="tab-icon" aria-hidden="true">'+TAB_ICONS[id]+"</span>":"";}
function renderNav(tools){
 const nav=document.getElementById("nav-tools");if(!nav)return;
 const pageById=new Map(loadedNavigation.map(item=>[item.id,item.href]));
 const groups=[
  {label:"ОБЗОР",ids:[],cards:[]},
  {label:"РАЗВЕДКА",ids:["domain-tools","ip-rdap","nmap","spiderfoot"],cards:["domain-tools","ip-rdap","nmap","spiderfoot"]},
  {label:"ИДЕНТИФИКАТОРЫ",ids:["username-tools","google-osint","phone-lookup","person-intelligence"],cards:["username-tools","google-osint","phone-lookup","person-intelligence"]},
  {label:"МЕДИА",ids:["photo-workspace"],cards:["photo-workspace"]},
  {label:"СОЦИАЛЬНАЯ ИНЖЕНЕРИЯ",ids:["anonsms","grabcam","link-inspector"],cards:["anonsms","grabcam","link-inspector"]},
 ];
 const cardById=new Map(HUB_CARDS.map(card=>[card.id,card]));
 const workspaceHrefs={
  "domain-tools":pageById.get("domain-workspace"),
  "username-tools":pageById.get("username-workspace"),
  "photo-workspace":pageById.get("photo-workspace")
 };
 const makeLink=(id,label,href,icon)=>'<a href="'+escapeHtml(href)+'" class="tool-link" data-tool-id="'+escapeHtml(id)+'" title="'+escapeHtml(label)+'">'+(iconSpan(id)||'<span class="tab-icon sidebar-generic-icon" aria-hidden="true">'+(icon||"◈")+'</span>')+'<span class="sidebar-link-label">'+escapeHtml(label)+'</span></a>';
 const chunks=[];
 chunks.push('<div class="sidebar-group"><div class="sidebar-group-label">ОБЗОР</div>'+makeLink("overview","Главная","/","⌂")+'</div>');
 groups.slice(1).forEach(group=>{
  const links=group.cards.map(id=>{
   const card=cardById.get(id);if(!card)return "";
   const canonical=workspaceHrefs[id]||pageById.get(id);
   return makeLink(id,card.title,canonical||card.href,card.icon);
  }).join("");
  if(links)chunks.push('<div class="sidebar-group"><div class="sidebar-group-label">'+group.label+'</div>'+links+'</div>');
 });
 const known=new Set(groups.flatMap(group=>group.ids));
 const extras=tools.filter(tool=>!known.has(tool.id)&&!["instagram-bruter","formgrab","grabcam","history","settings","admin"].includes(tool.id));
 if(extras.length)chunks.push('<div class="sidebar-group"><div class="sidebar-group-label">ДОПОЛНИТЕЛЬНО</div>'+extras.map(tool=>makeLink(tool.id,displayToolName(tool.name,tool.id),"/p/"+encodeURIComponent(tool.id)+"/", "◈")).join("")+'</div>');
 nav.innerHTML=chunks.join("");
 nav.querySelectorAll(".tool-link").forEach(link=>{
  const href=new URL(link.href,location.origin);
  if(href.pathname===location.pathname){link.classList.add("active");link.setAttribute("aria-current","page");}
  link.addEventListener("click",()=>{document.getElementById("app-shell")?.classList.remove("sidebar-open");document.getElementById("sidebar-toggle")?.setAttribute("aria-expanded","false");});
 });
}
function getFavorites(){try{return JSON.parse(localStorage.getItem("osint-panel-favorites")||"[]").filter(x=>typeof x==="string");}catch(_){return[];}}
function setFavorites(items){try{localStorage.setItem("osint-panel-favorites",JSON.stringify(items));}catch(_){}}
function renderHubCards(){
 const mainHost=document.getElementById("hub-cards");
 const labHost=document.getElementById("lab-cards");
 if(!mainHost||!labHost)return;
 const query=(document.getElementById("hub-search")?.value||"").trim().toLocaleLowerCase("ru");
 const favorites=getFavorites();
 const categoryLabels={recon:"РАЗВЕДКА",identity:"ИДЕНТИФИКАТОРЫ",media:"МЕДИА",analysis:"АНАЛИЗ",workspace:"РАБОЧЕЕ МЕСТО",laboratory:"СОЦИАЛЬНАЯ ИНЖЕНЕРИЯ"};
 const catalogIds=new Set(["domain-tools","ip-rdap","nmap","spiderfoot","username-tools","google-osint","phone-lookup","anonsms","person-intelligence","photo-workspace","grabcam","link-inspector"]);
 const catalog=HUB_CARDS.filter(card=>catalogIds.has(card.id));
 const matches=card=>{
  const text=[card.title,card.desc,card.id,card.category,categoryLabels[card.category]||"",card.badge||""].join(" ").toLocaleLowerCase("ru");
  return text.includes(query)&&(activeFilter==="all"||(activeFilter==="favorites"?favorites.includes(card.id):activeFilter==="laboratory"?card.lab===true:!card.lab&&card.category===activeFilter));
 };
 const mainCards=catalog.filter(card=>!card.lab&&matches(card));
 const labCards=catalog.filter(card=>card.lab&&matches(card));
 const shown=mainCards.length+labCards.length;
 const count=document.getElementById("catalog-result-count");
 if(count)count.textContent="Показано "+shown+" из "+catalog.length+" инструментов";
 const renderCard=card=>{
  const favorite=favorites.includes(card.id);
  const category=categoryLabels[card.category]||"МОДУЛЬ";
  const badge=card.badge?'<span class="hub-card-lab-badge">'+escapeHtml(card.badge)+'</span>':"";
  const locale=({"people-database":"PEOPLE DATABASE","phone-lookup":"PHONE INTELLIGENCE"}[card.id]||"");
  return '<article class="hub-card'+(card.lab?' hub-card-laboratory':'')+'" tabindex="0" data-card-href="'+escapeHtml(card.href)+'"><div class="hub-card-top"><span class="hub-card-icon" aria-hidden="true">'+escapeHtml(card.icon)+'</span><span class="hub-card-category">'+category+'</span>'+badge+'<span class="hub-card-locale">'+locale+'</span><span class="hub-card-index">'+String(catalog.indexOf(card)+1).padStart(2,"0")+'</span></div><h3 class="hub-card-title">'+escapeHtml(card.title)+'</h3><p class="hub-card-desc">'+escapeHtml(card.desc)+'</p><div class="hub-card-bottom"><a class="hub-card-open" href="'+escapeHtml(card.href)+'">ОТКРЫТЬ РАЗДЕЛ</a><button class="hub-fav" type="button" data-favorite="'+escapeHtml(card.id)+'" aria-label="'+(favorite?"Убрать из избранного":"Добавить в избранное")+'" title="'+(favorite?"Убрать из избранного":"Добавить в избранное")+'" aria-pressed="'+favorite+'">'+(favorite?"★":"☆")+'</button></div></article>';
 };
 mainHost.innerHTML=mainCards.map(renderCard).join("");
 labHost.innerHTML=labCards.map(renderCard).join("");
 const mainSection=document.getElementById("osint-tools-section");
 const labSection=document.getElementById("laboratory-tools-section");
 if(mainSection)mainSection.hidden=mainCards.length===0;
 if(labSection)labSection.hidden=labCards.length===0;
 const empty=document.getElementById("hub-empty");
 if(empty){empty.hidden=shown!==0;empty.textContent=activeFilter==="favorites"?"В избранном пока нет инструментов. Нажмите ☆ на карточке, чтобы добавить её сюда.":"Инструменты не найдены. Измените запрос или фильтр.";}
 document.querySelectorAll(".hub-card[data-card-href]").forEach(card=>{
  const open=()=>{location.href=card.dataset.cardHref;};
  card.addEventListener("click",event=>{if(event.target.closest("[data-favorite]"))return;open();});
  card.addEventListener("keydown",event=>{if(event.key==="Enter"&&event.target===card){event.preventDefault();open();}});
 });
 document.querySelectorAll("[data-favorite]").forEach(button=>button.addEventListener("click",event=>{
  event.stopPropagation();
  const id=button.dataset.favorite,next=getFavorites();
  setFavorites(next.includes(id)?next.filter(x=>x!==id):[...next,id]);
  renderHubCards();renderFavoritesPanel();
 }));
}
function renderFavoritesPanel(){
 const host=document.getElementById("favorites-panel-list"),count=document.getElementById("favorites-panel-count");if(!host)return;
 const favorites=getFavorites(),items=HUB_CARDS.filter(card=>favorites.includes(card.id));if(count)count.textContent=String(items.length);
 if(!items.length){host.innerHTML='<p>Добавьте инструменты кнопкой ☆ в каталоге.</p>';return;}
 host.innerHTML=items.slice(0,8).map(card=>'<a href="'+escapeHtml(card.href)+'"><span>'+escapeHtml(card.icon)+'</span><strong>'+escapeHtml(card.title)+'</strong><small>Открыть ↗</small></a>').join("");
}
const RECENT_KEY="osint-panel-recent";
function readRecent(){
 try{
  const items=JSON.parse(localStorage.getItem(RECENT_KEY)||"[]");
  return Array.isArray(items)?items.filter(item=>item&&typeof item.title==="string"&&typeof item.path==="string"&&item.path.startsWith("/")&&!item.path.startsWith("//")).slice(0,5):[];
 }catch(_){return[];}
}
function recentPageTitle(path){
 const clean=String(path||"/").replace(/\/+$/,"")||"/";
 const card=HUB_CARDS.find(item=>String(item.href||"").replace(/\/+$/,"")===clean);
 if(card)return card.title;
 const aliases={
  "/modules/domain-workspace":"Анализ доменов",
  "/modules/photo-workspace":"GeoHunter",
  "/modules/google-osint":"Email OSINT",
  "/modules/people-database":"База людей",
  "/p/people-database":"База людей",
  "/modules/phone-lookup":"Поиск по номеру телефона",
  "/p/phone-lookup":"Поиск по номеру телефона",
  "/modules/person-intelligence":"Поиск по ФИО",
  "/p/person-intelligence":"Поиск по ФИО",
  "/modules/ai-agent":"ИИ-помощник",
  "/p/ai-agent":"ИИ-помощник"
 };
 if(aliases[clean])return aliases[clean];
 const module=loadedNavigation.find(item=>String(item.href||"").replace(/\/+$/,"")===clean);
 if(module)return displayToolName(module.name,module.id);
 const last=clean.split("/").filter(Boolean).pop()||"Главная";
 return last.replace(/[-_]+/g," ").replace(/\b\w/g,char=>char.toLocaleUpperCase("ru"));
}
function relativeActivityTime(timestamp){const age=Math.max(0,Date.now()-(Number(timestamp)||Date.now()));if(age<60000)return"только что";if(age<3600000)return Math.floor(age/60000)+" мин. назад";if(age<86400000)return"Сегодня, "+new Date(Number(timestamp)).toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"});if(age<172800000)return"Вчера, "+new Date(Number(timestamp)).toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"});return new Date(Number(timestamp)).toLocaleString("ru-RU",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"});}
function activityIcon(path){const p=String(path||"").toLowerCase();if(/phone/.test(p))return"☎";if(/person|people/.test(p))return"♟";if(/domain|dns/.test(p))return"◎";if(/ip/.test(p))return"⌖";if(/photo|image|camera/.test(p))return"▧";if(/email|google/.test(p))return"✉";if(/history/.test(p))return"◷";return"◈";}
function renderActivity(){
 const host=document.getElementById("hub-activity");if(!host)return;
 const items=readRecent();
 const count=document.getElementById("hub-activity-count");
 if(count)count.textContent=items.length+" / 5";
 const clear=document.getElementById("hub-activity-clear");
 if(clear)clear.disabled=!items.length;
 if(!items.length){host.innerHTML='<div class="activity-empty">Пока нет посещённых разделов.</div>';return;}
 host.innerHTML=items.map(item=>{
  const age=Math.max(0,Date.now()-(Number(item.at)||Date.now()));
  const time=relativeActivityTime(item.at);
  const title=recentPageTitle(item.path);
  return '<a class="activity-item" href="'+escapeHtml(item.path)+'"><span class="activity-symbol">'+activityIcon(item.path)+'</span><span class="activity-copy"><strong>'+escapeHtml(title)+'</strong><small>'+time+'</small></span><b>→</b></a>';
 }).join("");
}
function wireActivity(){
 renderActivity();
 document.addEventListener("click",event=>{
  if(event.target.closest("#hub-activity-clear")){
   try{localStorage.removeItem(RECENT_KEY);}catch(_){}
   renderActivity();
   return;
  }
  const anchor=event.target.closest("a[href]");if(!anchor)return;
  let target;try{target=new URL(anchor.href,location.origin);}catch(_){return;}
  if(target.origin!==location.origin||!target.pathname.startsWith("/")||target.pathname===location.pathname||target.hash&&!target.pathname)return;
  const title=recentPageTitle(target.pathname);
  try{
   const next=[{title,path:target.pathname,at:Date.now()},...readRecent().filter(item=>item.path!==target.pathname)].slice(0,5);
   localStorage.setItem(RECENT_KEY,JSON.stringify(next));
  }catch(_){}
 });
}
const WORKSPACE_KEY="osint-panel-workspace-v1";
function readSavedMaterials(){
 try{
  const value=JSON.parse(localStorage.getItem(WORKSPACE_KEY)||"[]");
  return Array.isArray(value)?value.filter(item=>item&&typeof item==="object"&&typeof item.text==="string"):[];
 }catch(_){return null;}
}
function renderSavedMaterials(){
 const list=document.getElementById("saved-materials-list");
 const count=document.getElementById("saved-materials-count");
 if(!list||!count)return;
 const items=readSavedMaterials();
 const exportButton=document.getElementById("saved-materials-export");
 const search=(document.getElementById("saved-materials-search")?.value||"").trim().toLocaleLowerCase("ru");
 if(items===null){count.textContent="Недоступно";if(exportButton)exportButton.disabled=true;list.innerHTML='<div class="saved-materials-empty">Браузер не разрешил доступ к локальному хранилищу.</div>';return;}
 count.textContent=items.length+" материалов";
 if(exportButton)exportButton.disabled=!items.length;
 if(!items.length){list.innerHTML='<div class="saved-materials-empty">Пока нет сохранённых материалов. Откройте инструмент и нажмите «В рабочую область» возле результата.</div>';return;}
 const matches=items.map((item,index)=>({item,index})).filter(({item})=>{
  if(!search)return true;
  return [item.title,item.text,item.page,item.url].join(" ").toLocaleLowerCase("ru").includes(search);
 });
 if(!matches.length){list.innerHTML='<div class="saved-materials-empty">По запросу «'+escapeHtml(search)+'» ничего не найдено. Попробуйте другое слово.</div>';return;}
 const visible=matches.slice(0,20);
 list.innerHTML=visible.map(({item,index})=>{
  const id=escapeHtml(item.id||"");
  const title=escapeHtml(item.title||"Материал без названия");
  const rawPage=String(item.url||"");
  const safePage=rawPage.startsWith("/")&&!rawPage.startsWith("//")?rawPage:"";
  const page=escapeHtml(item.page||rawPage||"");
  const source=safePage?'<a class="saved-material-source-link" href="'+escapeHtml(safePage)+'">'+page+' ↗</a>':'<span class="saved-material-source">'+page+'</span>';
  const time=escapeHtml(item.time||"");
  const preview=escapeHtml(item.text.slice(0,240));
  return '<article class="saved-material-item" data-saved-id="'+id+'" data-saved-index="'+index+'"><div class="saved-material-head"><strong>'+title+'</strong><time>'+time+'</time></div>'+source+'<p>'+preview+'</p><div class="saved-material-actions"><button type="button" data-saved-copy>Копировать</button><button type="button" data-saved-delete>Удалить</button></div></article>';
 }).join("")+(matches.length>visible.length?'<div class="saved-materials-more">Показаны '+visible.length+' из '+matches.length+' найденных материалов.</div>':search?'<div class="saved-materials-more">Найдено: '+matches.length+' из '+items.length+'.</div>':items.length>visible.length?'<div class="saved-materials-more">Показаны '+visible.length+' из '+items.length+'. Полный архив можно сохранить через «Экспорт JSON».</div>':"");
}
function wireSavedMaterials(){
 const list=document.getElementById("saved-materials-list");
 if(!list)return;
 list.addEventListener("click",async event=>{
  const card=event.target.closest("[data-saved-id]");
  if(!card)return;
  const id=card.dataset.savedId;
   const index=Number(card.dataset.savedIndex);
  if(event.target.closest("[data-saved-copy]")){
   const currentItems=readSavedMaterials()||[];
   const item=id?currentItems.find(x=>String(x.id||"")===id):currentItems[index];
   if(!item)return;
   try{await navigator.clipboard.writeText(item.text);event.target.textContent="Скопировано";}
   catch(_){event.target.textContent="Недоступно";}
  }
  if(event.target.closest("[data-saved-delete]")){
   const items=readSavedMaterials();
   if(items===null)return;
   try{localStorage.setItem(WORKSPACE_KEY,JSON.stringify(items.filter((x,i)=>id?String(x.id||"")!==id:i!==index)));renderSavedMaterials();renderCaseProjects();}
   catch(_){event.target.textContent="Ошибка";}
  }
 });
 const exportButton=document.getElementById("saved-materials-export");
  if(exportButton)exportButton.addEventListener("click",()=>{
   const items=readSavedMaterials();if(!items||!items.length)return;
   const blob=new Blob([JSON.stringify({exportedAt:new Date().toISOString(),projects:readCaseProjects()||[],materials:items},null,2)],{type:"application/json"});
   const url=URL.createObjectURL(blob);const link=document.createElement("a");
   link.href=url;link.download="osint-panel-materials-"+new Date().toISOString().slice(0,10)+".json";
   document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
  });
  window.addEventListener("storage",event=>{if(event.key===WORKSPACE_KEY)renderSavedMaterials();});
 renderSavedMaterials();
}
const CASE_PROJECTS_KEY="osint-panel-cases-v1";
function readCaseProjects(){
 try{const value=JSON.parse(localStorage.getItem(CASE_PROJECTS_KEY)||"[]");return Array.isArray(value)?value.filter(x=>x&&typeof x==="object"&&typeof x.id==="string"):[];}
 catch(_){return null;}
}
function writeCaseProjects(items){
 try{localStorage.setItem(CASE_PROJECTS_KEY,JSON.stringify(items.slice(0,100)));return true;}catch(_){return false;}
}
function renderCaseProjects(){
 const list=document.getElementById("case-project-list"),count=document.getElementById("case-project-count");
 if(!list||!count)return;
 const projects=readCaseProjects(),materials=readSavedMaterials()||[];
 if(projects===null){count.textContent="Недоступно";list.innerHTML='<div class="saved-materials-empty">Нет доступа к локальному хранилищу.</div>';return;}
 count.textContent=projects.length+" дел";
 if(!projects.length){list.innerHTML='<div class="saved-materials-empty">Пока нет сохранённых материалов. Добавьте первый результат в рабочую область.</div>';return;}
 list.innerHTML=projects.map(project=>{
  const id=escapeHtml(project.id),name=escapeHtml(project.name||"Без названия");
  const note=escapeHtml(project.note||"");
  const attached=Array.isArray(project.materialIds)?project.materialIds:[];
  const attachedItems=materials.filter(item=>attached.includes(String(item.id||"")));
  const options=materials.map(item=>'<option value="'+escapeHtml(item.id||"")+'">'+escapeHtml(item.title||"Материал без названия")+'</option>').join("");
  const materialList=attachedItems.length?'<ul class="case-attached-list">'+attachedItems.map(item=>'<li>'+escapeHtml(item.title||"Материал")+'</li>').join("")+'</ul>':'<div class="case-project-muted">Материалы пока не прикреплены.</div>';
  return '<article class="case-project-card" data-case-id="'+id+'"><div class="case-project-card-head"><div><span class="case-project-id">CASE / '+id.slice(0,8).toUpperCase()+'</span><h3>'+name+'</h3></div><button type="button" class="case-project-delete" data-case-delete>Удалить дело</button></div><label class="case-project-field"><span>Рабочие заметки</span><textarea data-case-note rows="3" maxlength="3000">'+note+'</textarea></label><div class="case-project-actions"><button type="button" class="saved-material-export" data-case-save-note>Сохранить заметку</button><span class="case-project-muted">'+attachedItems.length+' материалов</span></div><div class="case-project-attach"><label class="case-project-field"><span>Прикрепить сохранённый материал</span><select data-case-material><option value="">Выберите материал…</option>'+options+'</select></label><button type="button" class="saved-material-export" data-case-attach '+(materials.length?'':'disabled')+'>Прикрепить</button></div>'+materialList+'</article>';
 }).join("");
}
function wireCaseProjects(){
 const form=document.getElementById("case-project-form"),list=document.getElementById("case-project-list");
 if(!form||!list)return;
 form.addEventListener("submit",event=>{
  event.preventDefault();
  const name=document.getElementById("case-project-name").value.trim();
  const note=document.getElementById("case-project-note").value.trim();
  if(!name)return;
  const projects=readCaseProjects();if(projects===null)return;
  const id=window.crypto&&crypto.randomUUID?crypto.randomUUID():String(Date.now())+"-"+Math.random().toString(36).slice(2,9);
  if(!writeCaseProjects([{id,name,note,materialIds:[],createdAt:new Date().toISOString()},...projects])){alert("Не удалось создать дело: локальное хранилище недоступно или заполнено.");return;}
  form.reset();renderCaseProjects();
 });
 list.addEventListener("click",event=>{
  const card=event.target.closest("[data-case-id]");if(!card)return;
  const id=card.dataset.caseId,projects=readCaseProjects();if(projects===null)return;
  const project=projects.find(item=>item.id===id);if(!project)return;
  if(event.target.closest("[data-case-delete]")){
   if(!confirm("Удалить это дело? Сохранённые материалы останутся в общем архиве."))return;
   writeCaseProjects(projects.filter(item=>item.id!==id));renderCaseProjects();return;
  }
  if(event.target.closest("[data-case-save-note]")){
   project.note=card.querySelector("[data-case-note]").value;
   if(writeCaseProjects(projects)){event.target.textContent="Сохранено ✓";setTimeout(()=>{if(event.target.isConnected)event.target.textContent="Сохранить заметку";},1400);}
   return;
  }
  if(event.target.closest("[data-case-attach]")){
   const selected=card.querySelector("[data-case-material]").value;if(!selected)return;
   project.materialIds=Array.isArray(project.materialIds)?project.materialIds:[];
   if(!project.materialIds.includes(selected))project.materialIds.push(selected);
   if(writeCaseProjects(projects))renderCaseProjects();
  }
 });
 window.addEventListener("storage",event=>{if(event.key===CASE_PROJECTS_KEY||event.key===WORKSPACE_KEY)renderCaseProjects();});
 renderCaseProjects();
}
function wireShowAllTools(){
 const link=document.getElementById("show-all-tools");if(!link)return;
 link.addEventListener("click",()=>{
  activeFilter="all";
  const search=document.getElementById("hub-search");if(search)search.value="";
  document.querySelectorAll("[data-hub-filter]").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset.hubFilter==="all")));
  renderHubCards();
 });
}
function wireFilters(){
 document.querySelectorAll("[data-hub-filter]").forEach(button=>button.addEventListener("click",()=>{
  activeFilter=button.dataset.hubFilter;
  document.querySelectorAll("[data-hub-filter]").forEach(item=>item.setAttribute("aria-pressed",String(item===button)));
  renderHubCards();
 }));
}
async function loadSystemHealth(){
 const refresh=document.getElementById("system-health-refresh");
 const checked=document.getElementById("system-health-checked");
 const details=document.getElementById("system-health-details");
 const state=document.getElementById("system-state");
 const stateLabel=document.getElementById("system-state-label");
 const backend=document.getElementById("backend-state");
 const foot=document.getElementById("system-foot-label");
 if(refresh)refresh.disabled=true;
 if(checked)checked.textContent="Проверка…";
 try{
  const requestStarted=performance.now();
   const response=await fetch(API+"/system/health",{headers:{Accept:"application/json"},cache:"no-store"});
  const data=await response.json();
   const apiLatency=Math.max(0,Math.round(performance.now()-requestStarted));
   const latencyEl=document.getElementById("system-api-latency");
   if(latencyEl)latencyEl.textContent=apiLatency+" мс";
  if(!response.ok||!data.success)throw new Error(data.error||"Сервер вернул ошибку проверки");
  const toolIssues=Array.isArray(data.tools?.issues)?data.tools.issues:[];
  const moduleIssues=Array.isArray(data.modules?.issues)?data.modules.issues:[];
  const freePct=Number(data.storage?.free_percent);
  const hasStorageMetric=Number.isFinite(freePct);
  const storageWarning=data.storage?.status==="warning"||(hasStorageMetric&&freePct<10);
  const backendIssue=data.backend?.status!=="ok";
  const issueCount=toolIssues.length+moduleIssues.length+(storageWarning?1:0)+(backendIssue?1:0);
  const healthy=issueCount===0;
  const reasons=[];
  if(backendIssue)reasons.push("Backend/API");
  if(toolIssues.length)reasons.push("зависимости инструментов: "+toolIssues.length);
  if(moduleIssues.length)reasons.push("ошибки модулей: "+moduleIssues.length);
  if(storageWarning)reasons.push("свободное место на диске: "+(hasStorageMetric?freePct.toFixed(1)+"%":"ниже нормы"));
  if(state)state.textContent=healthy?"OK":"WARN";
  if(stateLabel)stateLabel.textContent=healthy?"Все проверки пройдены":"Есть замечания";
  if(backend)backend.textContent=backendIssue?"Проблема":"Работает";
  if(foot)foot.textContent="";
  const ready=Number(data.tools?.ready||0),total=Number(data.tools?.total||0);
  const railTools=document.getElementById("rail-tools");
  const railModules=document.getElementById("rail-modules");
  if(railTools)railTools.textContent=ready+" / "+total;
  if(railModules)railModules.textContent=String(data.modules?.total??loadedNavigation.length);
   const pythonVersion=document.getElementById("system-python-version");
   if(pythonVersion)pythonVersion.textContent=data.backend?.python_version||"—";
   const diskFree=document.getElementById("system-disk-free");
   if(diskFree){
    const freeBytes=Number(data.storage?.free_bytes);
    diskFree.textContent=(Number.isFinite(freeBytes)?(freeBytes/1024/1024/1024).toFixed(1)+" ГБ":"—")+(hasStorageMetric?" · "+freePct.toFixed(1)+"%":"");
   }
  const rows=[];
  rows.push('<div class="system-health-row '+(data.backend?.status==="ok"?"is-ok":"is-error")+'"><span>Backend / API</span><strong>'+(data.backend?.status==="ok"?"Работает":"Ошибка")+'</strong></div>');
  rows.push('<div class="system-health-row '+(ready===total?"is-ok":"is-warning")+'"><span>Зависимости инструментов</span><strong>'+ready+' из '+total+' готовы</strong></div>');
  rows.push('<div class="system-health-row '+(moduleIssues.length?"is-error":"is-ok")+'"><span>Загрузка модулей</span><strong>'+(moduleIssues.length?"Ошибок: "+moduleIssues.length:"Ошибок загрузки нет")+'</strong></div>');
  rows.push('<div class="system-health-row '+(storageWarning?"is-warning":"is-ok")+'"><span>Свободное место</span><strong>'+(hasStorageMetric?freePct.toFixed(1)+"%":"Нет данных")+(storageWarning?" · мало места":"")+'</strong></div>');
  toolIssues.forEach(item=>{
   const missing=[...(item.missing_packages||[]),...(item.missing_binaries||[])];
   rows.push('<div class="system-health-issue"><strong>'+escapeHtml(item.name||item.id)+'</strong><span>Не хватает: '+escapeHtml(missing.join(", ")||"проверьте зависимости")+'</span></div>');
  });
  moduleIssues.forEach(item=>rows.push('<div class="system-health-issue"><strong>'+escapeHtml(item.module_id||"Модуль")+'</strong><span>'+escapeHtml(item.message||item.code||"Ошибка загрузки")+'</span></div>'));
  if(details)details.innerHTML=rows.join("");
  if(checked)checked.textContent="Проверено: "+new Date(data.checked_at||Date.now()).toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit",second:"2-digit"});
 }catch(error){
  if(state)state.textContent="OFF";
  if(stateLabel)stateLabel.textContent="Проверка недоступна";
  if(backend)backend.textContent="Нет ответа";
  if(foot)foot.textContent="";
  if(checked)checked.textContent="Ошибка проверки";
  if(details)details.innerHTML='<div class="system-health-issue"><strong>Ошибка мониторинга</strong><span>'+escapeHtml(error.message||"Неизвестная ошибка")+'</span></div>';
 }finally{if(refresh)refresh.disabled=false;}
}
function updateHubStatus(tools,backendAvailable=true){
 const toolCount=document.getElementById("metric-tools");
 const sectionCount=document.getElementById("metric-sections");
 const categoryCount=document.getElementById("metric-categories");
 const railTools=document.getElementById("rail-tools");
 const railModules=document.getElementById("rail-modules");
 const backend=document.getElementById("backend-state");
 const state=document.getElementById("system-state");
 const stateLabel=document.getElementById("system-state-label");
 const foot=document.getElementById("system-foot-label");
 if(toolCount)toolCount.textContent=String(tools.length);
 if(sectionCount)sectionCount.textContent=String(HUB_CARDS.length);
 if(categoryCount)categoryCount.textContent=String(new Set(HUB_CARDS.map(card=>card.category)).size);
 if(railTools)railTools.textContent=String(tools.length);
 if(railModules)railModules.textContent=loadedNavigation.length?String(loadedNavigation.length):"Нет данных";
 if(backend)backend.textContent=backendAvailable?"Проверяется":"Недоступен";
 if(state)state.textContent=backendAvailable?"…":"OFF";
 if(stateLabel)stateLabel.textContent=backendAvailable?"Полная проверка…":"Нет связи";
 if(foot)foot.textContent=backendAvailable?"Выполняется проверка компонентов":"API недоступен · показан локальный каталог";
}
function formatEta(seconds){
 const safe=Math.max(0,Math.ceil(seconds));
 const minutes=Math.floor(safe/60);
 const rest=safe%60;
 return minutes>0?minutes+" мин "+String(rest).padStart(2,"0")+" сек":rest+" сек";
}
function wireUpdater(){
 const button=document.getElementById("btn-check-updates");
 const status=document.getElementById("update-status");
 if(!button||!status)return;
 const panel=document.createElement("div");
 panel.id="update-progress-panel";
 panel.hidden=true;
 panel.style.cssText="display:none;min-width:220px;max-width:360px;padding:10px 12px;margin-top:8px;border:1px solid #26394d;border-radius:10px;background:#0a1420;color:#dce8f4;font-size:12px";
 panel.innerHTML='<div style="display:flex;justify-content:space-between;gap:12px;margin-bottom:7px"><span id="update-stage">Подготовка…</span><strong id="update-percent">0%</strong></div><div style="height:7px;border-radius:99px;background:#1c2b3b;overflow:hidden"><div id="update-progress-fill" style="height:100%;width:0%;background:#28b8d8;border-radius:99px;transition:width .35s ease"></div></div><div style="display:flex;justify-content:space-between;gap:10px;margin-top:7px;color:#91a8bd"><span id="update-eta">Осталось примерно: рассчитываем…</span><span id="update-elapsed">Прошло: 0 сек.</span></div>';
 status.insertAdjacentElement("afterend",panel);
 const stage=panel.querySelector("#update-stage");
 const percent=panel.querySelector("#update-percent");
 const fill=panel.querySelector("#update-progress-fill");
 const eta=panel.querySelector("#update-eta");
 let pollHandle=null;
 let finished=false;
 const stopPolling=()=>{if(pollHandle){clearInterval(pollHandle);pollHandle=null;}};
 const showError=message=>{finished=true;stopPolling();panel.style.display="none";panel.hidden=true;status.textContent=message;button.disabled=false;};
 button.addEventListener("click",async()=>{
  if(button.disabled)return;
  button.disabled=true;status.textContent="Проверка обновлений…";
  try{
   const checkResponse=await fetch("/api/system/update",{method:"GET",cache:"no-store",headers:{Accept:"application/json"}});
   const check=await checkResponse.json();
   if(!checkResponse.ok)throw new Error(check.error||"Не удалось проверить обновления");
   if(!check.available){status.textContent="Установлена последняя версия.";button.disabled=false;return;}
   status.textContent="Доступно обновление ("+check.commits_behind+" коммитов). Запускаю установку…";
   panel.hidden=false;panel.style.display="block";status.textContent="Обновление выполняется…";
   const startedAt=Date.now();
   let latestProgress=0;
   const installResponse=await fetch("/api/system/update",{method:"POST",cache:"no-store",headers:{"Accept":"application/json","X-Requested-With":"OSINT-Panel"}});
   const started=await installResponse.json();
   if(!installResponse.ok)throw new Error(started.error||"Не удалось запустить обновление");
   const jobId=started.job_id;
   if(!jobId)throw new Error("Сервер не вернул идентификатор обновления");
   const poll=async()=>{
    try{
     const response=await fetch("/api/system/update/status?job_id="+encodeURIComponent(jobId),{cache:"no-store",headers:{Accept:"application/json"}});
     const job=await response.json();
     if(!response.ok)throw new Error(job.error||"Не удалось получить состояние обновления");
     latestProgress=Math.max(latestProgress,Math.min(100,Number(job.progress)||0));
     stage.textContent=job.stage||"Обновление…";
     percent.textContent=latestProgress+"%";
     fill.style.width=latestProgress+"%";
     const elapsed=(Date.now()-startedAt)/1000;
     if(latestProgress>=100)eta.textContent="Время выполнения: "+formatEta(elapsed);
     else if(latestProgress>0)eta.textContent="Осталось примерно: "+formatEta(elapsed*(100-latestProgress)/latestProgress);
     else eta.textContent="Осталось примерно: рассчитываем…";
     if(job.state==="error"){showError(job.error||"Ошибка обновления");return;}
     if(job.state==="completed"){
      finished=true;stopPolling();status.textContent="Обновлено. Сервер автоматически перезапускается…";
      eta.textContent="Готово · время выполнения: "+formatEta(elapsed);
      button.disabled=true;
      return;
     }
    }catch(error){showError(error.message||"Не удалось получить состояние обновления");}
   };
   await poll();
   if(!finished)pollHandle=setInterval(poll,1000);
  }catch(error){showError(error.message||"Ошибка обновления");}
 });
}


function wireGitHubPush(){
 const button=document.getElementById("btn-github-push");
 const status=document.getElementById("update-status");
 if(!button||!status||button.dataset.syncReady==="1")return;
 button.dataset.syncReady="1";
 let timer=null;
 const finish=message=>{if(timer){clearInterval(timer);timer=null;}button.disabled=false;status.textContent=message;};
 button.addEventListener("click",async()=>{
  if(button.disabled)return;
  button.disabled=true;status.textContent="Подготовка отправки на GitHub…";
  try{
   const response=await fetch("/api/system/sync/push",{method:"POST",cache:"no-store",headers:{"Accept":"application/json","X-Requested-With":"OSINT-Panel"}});
   const started=await response.json();
   if(!response.ok)throw new Error(started.error||"Не удалось начать отправку");
   const jobId=started.job_id;
   if(!jobId)throw new Error("Сервер не вернул идентификатор отправки");
   const poll=async()=>{
    try{
     const result=await fetch("/api/system/update/status?job_id="+encodeURIComponent(jobId),{cache:"no-store",headers:{Accept:"application/json"}});
     const job=await result.json();
     if(!result.ok)throw new Error(job.error||"Не удалось получить состояние отправки");
     status.textContent=(job.stage||"Отправка…")+" · "+(Number(job.progress)||0)+"%";
     if(job.state==="error"){finish(job.error||"Ошибка отправки на GitHub");return;}
     if(job.state==="completed"){
      const message=job.result&&job.result.message?job.result.message:"Изменения отправлены на GitHub.";
      finish(message);
     }
    }catch(error){finish(error.message||"Ошибка синхронизации");}
   };
   await poll();
   if(button.disabled)timer=setInterval(poll,1200);
  }catch(error){finish(error.message||"Не удалось отправить изменения");}
 });
}

function wireHeader(){
  const btn=document.getElementById("btn-user-menu");
  const menu=document.getElementById("user-menu");
  if(!btn||!menu)return;
  // header-ui.js owns the shared Admin menu. Avoid registering a second
  // click handler here: two independent toggles cancel each other out.
  if(btn.dataset.menuInited==="1")return;
  btn.dataset.menuInited="1";
  const close=()=>{menu.hidden=true;btn.setAttribute("aria-expanded","false");};
  btn.addEventListener("click",event=>{
    event.preventDefault();
    const open=btn.getAttribute("aria-expanded")==="true";
    btn.setAttribute("aria-expanded",String(!open));
    menu.hidden=open;
  });
  document.addEventListener("click",event=>{
    if(!btn.contains(event.target)&&!menu.contains(event.target))close();
  });
  document.addEventListener("keydown",event=>{if(event.key==="Escape"){close();btn.focus();}});
}
function showInitNotice(message){
 const main=document.getElementById("main-content");
 if(!main)return;
 let notice=main.querySelector(".init-error");
 if(!notice){notice=document.createElement("div");notice.className="init-error";notice.setAttribute("role","alert");main.insertBefore(notice,main.firstChild);}
 notice.textContent=message;
}

// Interactive relationship graph — homepage only. Demo entities are fictional examples.
const GRAPH_STORAGE_KEY="osint-panel-graph-data-v1";
const GRAPH_TYPES=["person","domain","ip","email","organization","phone","account","location"];
const GRAPH_TYPE_LABELS={person:"Человек",domain:"Домен",ip:"IP-адрес",email:"Email",organization:"Организация",phone:"Телефон",account:"Аккаунт",location:"География"};
let graphData={nodes:[],edges:[]},graphScale=1,graphPan={x:0,y:0},graphSelected=null,graphSelectedIds=new Set(),graphDrag=null,graphChainRunning=false,graphPathNodeIds=new Set(),graphPathEdgeIds=new Set(),graphLayoutClusters=[],graphAutoLayoutSignature="",graphConflictNodeIds=new Set(),graphConflictEdgeKeys=new Set();
function graphReadLocal(){try{const value=JSON.parse(localStorage.getItem(GRAPH_STORAGE_KEY)||"null");return value&&Array.isArray(value.nodes)&&Array.isArray(value.edges)?value:null;}catch{return null;}}
function graphValidate(value){
 if(!value||!Array.isArray(value.nodes)||!Array.isArray(value.edges))throw new Error("Ожидаются массивы nodes и edges.");
 if(value.nodes.length>1000||value.edges.length>3000)throw new Error("Лимит: 1000 узлов и 3000 связей.");
 const ids=new Set();
 const nodes=value.nodes.map((node,index)=>{
  if(!node||typeof node!=="object")throw new Error("Некорректный узел №"+(index+1)+".");
  const id=String(node.id||"").trim(),type=String(node.type||"").toLowerCase(),label=String(node.label||"").trim();
  if(!id||id.length>80||ids.has(id))throw new Error("У каждого узла должен быть уникальный id (до 80 символов).");
  if(!GRAPH_TYPES.includes(type))throw new Error("Неизвестный тип узла: "+type);
  if(!label||label.length>180)throw new Error("Название узла обязательно (до 180 символов).");
  ids.add(id);
  const provenance=node.provenance&&typeof node.provenance==="object"?{...node.provenance}:{};
  const identity_key=String(node.identity_key||"").trim().slice(0,240);
  const hasX=node.x!==null&&node.x!==undefined&&node.x!==""&&Number.isFinite(Number(node.x));
  const hasY=node.y!==null&&node.y!==undefined&&node.y!==""&&Number.isFinite(Number(node.y));
  return {id,type,label,identity_key,details:String(node.details||"").slice(0,1200),provenance,x:hasX?Math.max(-100000,Math.min(100000,Number(node.x))):160+(index%5)*190,y:hasY?Math.max(-100000,Math.min(100000,Number(node.y))):100+Math.floor(index/5)*145};
 });
 // Repair legacy records whose missing coordinates were coerced to (0, 0).
 if(nodes.length>1){
  const minX=Math.min(...nodes.map(node=>node.x)),maxX=Math.max(...nodes.map(node=>node.x));
  const minY=Math.min(...nodes.map(node=>node.y)),maxY=Math.max(...nodes.map(node=>node.y));
  if(maxX-minX<2&&maxY-minY<2){
   nodes.forEach((node,index)=>{node.x=160+(index%5)*190;node.y=100+Math.floor(index/5)*145;});
  }
 }
 const rawEdges=value.edges.map((edge,index)=>{
  if(!edge||!ids.has(String(edge.source))||!ids.has(String(edge.target)))throw new Error("Связь №"+(index+1)+" ссылается на неизвестный узел.");
  const provenance=edge.provenance&&typeof edge.provenance==="object"?{...edge.provenance}:{};
  const label=String(edge.label||"Связь").slice(0,100);
  const tags=[...new Set([...(Array.isArray(edge.tags)?edge.tags:[]),...(Array.isArray(provenance.relation_labels)?provenance.relation_labels:[]),label].map(item=>String(item||"").trim().slice(0,100)).filter(Boolean))];
  return {source:String(edge.source),target:String(edge.target),label,directed:edge.directed!==false,tags,provenance:{...provenance,relation_labels:tags}};
 });
 // Merge duplicate relations for the same ordered pair. Preserve all original
 // relation labels and evidence in the surviving edge's provenance.
 const edgeGroups=new Map();
 rawEdges.forEach(edge=>{
  const key=JSON.stringify([edge.source,edge.target,edge.directed]);
  const current=edgeGroups.get(key);
  if(!current){edgeGroups.set(key,edge);return;}
  const tags=[...new Set([...(current.tags||[]),...(edge.tags||[])])];
  const priority=label=>/основн.*телефон|primary.*phone/i.test(label)?100:/подтвержд.*аккаунт|verified.*account/i.test(label)?90:/whatsapp.*номер|ссылка whatsapp указывает на номер/i.test(label)?80:/публичн.*профиль|public.*profile/i.test(label)?70:/^телефон$|^phone$/i.test(label)?60:/псевдоним|alias/i.test(label)?50:10;
  const preferred=[...tags].sort((a,b)=>priority(b)-priority(a)||a.localeCompare(b,"ru"))[0]||current.label;
  const histories=[...(Array.isArray(current.provenance.history)?current.provenance.history:[]),...(Array.isArray(edge.provenance.history)?edge.provenance.history:[])];
  [current.provenance,edge.provenance].forEach(item=>{
   if(item.source||item.tool_id||item.evidence||item.source_url||item.observed_at)histories.push(graphEvidenceSnapshot(item));
  });
  current.label=preferred;
  current.tags=tags;
  current.provenance={...current.provenance,relation_labels:tags,history:histories};
 });
 const edges=[...edgeGroups.values()];
 return {nodes,edges};
}
function graphSvg(tag,attrs,parent){const el=document.createElementNS("http://www.w3.org/2000/svg",tag);Object.entries(attrs||{}).forEach(([key,value])=>el.setAttribute(key,String(value)));if(parent)parent.appendChild(el);return el;}
function graphPointerPosition(svg,event){const point=svg.createSVGPoint();point.x=event.clientX;point.y=event.clientY;const matrix=svg.getScreenCTM();if(!matrix)return{x:event.clientX,y:event.clientY};const local=point.matrixTransform(matrix.inverse());return{x:local.x,y:local.y};}
function graphApplyTransform(){const viewport=document.getElementById("graph-viewport");if(viewport)viewport.setAttribute("transform","translate("+graphPan.x+" "+graphPan.y+") scale("+graphScale+")");const reset=document.getElementById("graph-zoom-reset");if(reset)reset.textContent=Math.round(graphScale*100)+"%";}
function graphVisibleNodes(){
 const enabled=new Set([...document.querySelectorAll("[data-graph-filter][aria-pressed=true]")].map(input=>input.dataset.graphFilter));
 return graphData.nodes.filter(node=>enabled.has(node.type));
}
function graphVisibleEdges(){return graphData.edges;}
const GRAPH_TRANSFORMS={
 domain:[
  {id:"domain-search",label:"Полный анализ домена",params:value=>({domain:value})},
  {id:"subfinder",label:"Найти поддомены",params:value=>({domain:value})},
  {id:"dnsx",label:"Проверить DNS-записи",params:value=>({domain:value})},
  {id:"theharvester",label:"Найти email и хосты",params:value=>({domain:value})},
  {id:"shodan",label:"Поиск в Shodan",params:value=>({domain:value})}
 ],
 ip:[
  {id:"ip-rdap",label:"Проверить RDAP",params:value=>({ip:value})},
  {id:"shodan",label:"Проверить Shodan / InternetDB",params:value=>({ip:value})}
 ],
 email:[{id:"google-osint",label:"Проверить email",params:value=>({email:value})}],
 person:[
  {id:"sherlock",label:"Поиск через Sherlock",params:value=>({username:value})},
  {id:"maigret",label:"Поиск через Maigret",params:value=>({username:value})},
  {id:"social-analyzer",label:"Поиск через Social Analyzer",params:value=>({username:value})},
  {id:"blackbird",label:"Поиск через Blackbird",params:value=>({username:value})}
 ],
 organization:[],
 phone:[{id:"phone-lookup",label:"Проверить номер и метаданные",params:value=>({phone:value})}]
};
function graphStableId(value){
 let hash=2166136261;
 for(let i=0;i<value.length;i++){hash^=value.charCodeAt(i);hash=Math.imul(hash,16777619);}
 return "tr-"+(hash>>>0).toString(16);
}
function graphExtractEntities(output,seed){
 const text=String(output||""),found=new Map(),seedValue=String(seed.label||"").toLowerCase();
 const add=(type,label,relation,details="",identityKey="",relatedIdentityKeys=[])=>{
  const value=String(label||"").trim().replace(/[),.;]+$/,"");
  if(!value||value.length>180||value.toLowerCase()===seedValue)return;
  const key=type+":"+(identityKey||value.toLowerCase());
  if(!found.has(key))found.set(key,{id:graphStableId(key),type,label:value,identity_key:identityKey||"",details:String(details||"").slice(0,1200),relation,relatedIdentityKeys});
 };
 for(const match of text.matchAll(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi))add("email",match[0],"обнаружен в результате");
 for(const match of text.matchAll(/(?<![\w.])(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?![\w.])/g))add("ip",match[0],"IP-адрес в результате");
 for(const match of text.matchAll(/https?:\/\/[^\s<>"'\])}]+/gi)){
  const rawUrl=match[0].replace(/[),.;]+$/,"");
  try{
   const parsed=new URL(rawUrl),host=parsed.hostname.toLowerCase().replace(/^www\./,"");
   const socialPlatforms=[
    {hosts:["instagram.com"],name:"Instagram",key:"instagram"},
    {hosts:["t.me","telegram.me"],name:"Telegram",key:"telegram"},
    {hosts:["vk.com","m.vk.com"],name:"ВКонтакте",key:"vkontakte"},
    {hosts:["ok.ru"],name:"Одноклассники",key:"ok"},
    {hosts:["facebook.com","fb.com"],name:"Facebook",key:"facebook"},
    {hosts:["tiktok.com"],name:"TikTok",key:"tiktok"},
    {hosts:["x.com","twitter.com"],name:"X",key:"x"},
    {hosts:["youtube.com","youtu.be"],name:"YouTube",key:"youtube"},
    {hosts:["linkedin.com"],name:"LinkedIn",key:"linkedin"},
    {hosts:["snapchat.com"],name:"Snapchat",key:"snapchat"},
    {hosts:["reddit.com"],name:"Reddit",key:"reddit"},
    {hosts:["discord.gg","discord.com"],name:"Discord",key:"discord"}
   ];
   const social=socialPlatforms.find(item=>item.hosts.includes(host));
   if(social){
    const profile=host==="ok.ru"?parsed.pathname.match(/^\/profile\/(\d+)(?:\/|$)/i):null;
    const profileUrl=parsed.origin.toLowerCase()+parsed.pathname.replace(/\/+$/,"");
    const identifier=profile?profile[1]:(parsed.pathname.split("/").filter(Boolean).pop()||host);
    const identity="social:"+social.key+":"+profileUrl.toLowerCase();
    const accountLabel=social.name+" · "+identifier.replace(/^@/,"");
    const accountDetails=["Платформа: "+social.name,"Идентификатор: "+identifier,"URL профиля: "+profileUrl].join("\n");
    const key="account:"+identity;
    if(!found.has(key))found.set(key,{id:graphStableId(key),type:"account",identity_key:identity,label:accountLabel,details:accountDetails,relation:"публичная ссылка на аккаунт"});
    continue;
   }
   if(host==="wa.me"){
    const chat=parsed.pathname.match(/^\/(\+?\d{7,15})\/?$/);
    if(chat){
     const digits=chat[1].replace(/\D/g,""),phoneLabel="+"+digits,profileUrl="https://wa.me/"+digits;
     add("phone",phoneLabel,"номер телефона в ссылке WhatsApp",
      "Извлечён из персональной ссылки WhatsApp: "+profileUrl);
     add("account","WhatsApp · "+phoneLabel,"ссылка WhatsApp / номер",
      ["Платформа: WhatsApp","Идентификатор: "+phoneLabel,"URL профиля: "+profileUrl].join("\n"),
      "social:whatsapp:wa.me/"+digits,["phone:"+digits]);
     continue;
    }
   }
   if(host&&host.includes("."))add("domain",host,"публичный профиль или ссылка",rawUrl);
  }catch(_){}
 }
 if(seed.type==="domain"){
  const domain=seed.label.toLowerCase().replace(/^https?:\/\//,"").split("/")[0].replace(/^www\./,"");
  for(const match of text.matchAll(/(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}/gi)){
   const host=match[0].toLowerCase().replace(/[),.;]+$/,"");
   if(host!==domain&&host.endsWith("."+domain))add("domain",host,"поддомен");
  }
 }
 const organization=text.match(/(?:Организация|Organization|Org(?:anization)? name)\s*:\s*([^\r\n]{2,150})/i);
 if(organization&&seed.type==="ip")add("organization",organization[1],"зарегистрирована для IP");
 return [...found.values()].slice(0,120);
}
async function graphRunChain(node){
 if(!node||!["domain","ip","email","person","phone"].includes(node.type))return;
 if(graphChainRunning){const currentStatus=document.getElementById("graph-import-status");if(currentStatus)currentStatus.textContent="Автоцепочка уже выполняется. Дождитесь её завершения.";return;}
 graphChainRunning=true;
 const status=document.getElementById("graph-import-status"),menu=document.getElementById("graph-context-menu"),badge=document.getElementById("graph-data-mode");
 if(menu)menu.hidden=true;
 const queue=node.type==="person"&&/\s/.test(node.label.trim())?[{id:"person-name-search",label:"Поиск публичных профилей по ФИО",params:{name:node.label}}]:node.type==="domain"?[
  {id:"domain-search",label:"Анализ домена",params:{domain:node.label}},
  {id:"subfinder",label:"Поиск поддоменов",params:{domain:node.label}},
  {id:"dnsx",label:"DNS-записи",params:{domain:node.label}},
  {id:"theharvester",label:"Поиск публичных email",params:{domain:node.label}}
 ]:node.type==="ip"?[
  {id:"ip-rdap",label:"RDAP",params:{ip:node.label}}
 ]:(node.type==="email"?[{id:"google-osint",label:"Репутация email",params:{email:node.label,authorized:true,run_holehe:false,run_h8mail:false,run_emailrep:true}}]:(GRAPH_TRANSFORMS[node.type]||[]).slice(0,4).map(item=>({id:item.id,label:item.label,params:item.params(node.label)})));
 const collected=new Map(),relations=new Map(),errors=[];
 const addResult=(entity,sourceLabel,toolId)=>{
  const key=entity.type+":"+entity.label.toLowerCase();
  if(!collected.has(key))collected.set(key,{...entity,provenance:{source:sourceLabel,tool_id:toolId,observed_at:new Date().toISOString(),evidence:"Извлечено из результата "+sourceLabel}});
  relations.set(key,entity.relation||"обнаружено");
 };
 for(let i=0;i<queue.length;i++){
  const task=queue[i];
  if(status)status.textContent="Автоцепочка: "+task.label+" ("+(i+1)+"/"+queue.length+")…";
  try{
   const response=await fetch(task.id==="person-name-search"?API+"/graph/person-search":API+"/tools/"+encodeURIComponent(task.id)+"/run",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(task.params)});
   const result=await response.json().catch(()=>({}));
   if(!response.ok||!result.success)throw new Error(result.error||"инструмент вернул ошибку");
   if(task.id==="person-name-search"){
    (result.local_items||[]).forEach(person=>addResult({
     id:"people-db-"+person.id,type:"person",label:person.full_name||person.name||("Профиль базы #"+person.id),
     details:["Уже сохранён в People Database · ID "+person.id,person.phone?"Телефон: "+person.phone:"",person.email?"Email: "+person.email:"",person.city?"Город: "+person.city:""].filter(Boolean).join("\n"),
     relation:"найден во внутренней базе",
     provenance:{source:"People Database",tool_id:"person-name-search",person_id:person.id,observed_at:new Date().toISOString(),confidence:1,evidence:"Найден в общей локальной базе."}
    },task.label,task.id));
    (result.items||[]).forEach((item,index)=>{
     const urlEntities=graphExtractEntities(item.url,node);
     if(urlEntities.some(entity=>entity.type==="account")){
      urlEntities.forEach(entity=>addResult({
       ...entity,
       details:[entity.details,"Новый публичный результат · People Database #"+(item.person_id||result.saved_person_id||"—"),item.snippet?"Фрагмент: "+item.snippet:"","Совпадение личности не подтверждено."].filter(Boolean).join("\n"),
       relation:entity.type==="account"?"возможный публичный профиль / ссылка":entity.relation,
       provenance:{source:"DuckDuckGo",tool_id:"person-name-search",source_url:item.url,person_id:item.person_id||result.saved_person_id,observed_at:new Date().toISOString(),confidence:0.25,evidence:"Публичная поисковая выдача по ФИО «"+node.label+"». Личность кандидата не подтверждена."}
      },task.label,task.id));
     }else{
      addResult({
       id:graphStableId("person-profile:"+item.url),type:"person",label:item.title||item.host||("Публичный профиль "+(index+1)),
       details:["Новый публичный результат · сохранён в People Database #"+(item.person_id||result.saved_person_id||"—"),"Сайт: "+(item.host||"—"),"Ссылка: "+item.url,item.snippet?"Фрагмент: "+item.snippet:"","Совпадение личности не подтверждено."].filter(Boolean).join("\n"),
       relation:"возможный публичный профиль · не подтверждён",
       provenance:{source:"DuckDuckGo",tool_id:"person-name-search",source_url:item.url,person_id:item.person_id||result.saved_person_id,observed_at:new Date().toISOString(),confidence:0.25,evidence:"Публичная поисковая выдача по ФИО «"+node.label+"». Сохранено в People Database как неподтверждённый кандидат."}
      },task.label,task.id);
     }
    });
   }else{
    const output=[result.output,result.error,result.data,result.records,result.results].map(value=>typeof value==="string"?value:value?JSON.stringify(value):"").filter(Boolean).join("\n");
    graphExtractEntities(output,node).forEach(entity=>addResult(entity,task.label,task.id));
   }
  }catch(error){errors.push(task.label+": "+(error.message||"ошибка"));}
 }
 let discovered=[...collected.values()];
 if(node.type==="domain"){
  const ips=discovered.filter(item=>item.type==="ip").slice(0,5);
  for(let i=0;i<ips.length;i++){
   const ip=ips[i];
   if(status)status.textContent="Автоцепочка: RDAP "+ip.label+" ("+(i+1)+"/"+ips.length+")…";
   try{
    const response=await fetch(API+"/tools/ip-rdap/run",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({ip:ip.label})});
    const result=await response.json().catch(()=>({}));
    if(!response.ok||!result.success)throw new Error(result.error||"RDAP завершился с ошибкой");
    const output=[result.output,result.error,result.data,result.records,result.results].map(value=>typeof value==="string"?value:value?JSON.stringify(value):"").filter(Boolean).join("\n");
    graphExtractEntities(output,ip).forEach(entity=>addResult(entity,"RDAP","ip-rdap"));
   }catch(error){errors.push("RDAP "+ip.label+": "+(error.message||"ошибка"));}
  }
 }
 if(node.type==="email"){
  if(status)status.textContent="Автоцепочка: анализ DNS домена email…";
   try{
    const dnsResponse=await fetch(API+"/email/domain-analysis",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({email:node.label,authorized:true})});
    const dns=await dnsResponse.json().catch(()=>({}));
    if(!dnsResponse.ok||!dns.success)throw new Error(dns.error||"DNS-анализ недоступен");
    const domain=dns.domain;
    addResult({id:graphStableId("domain:"+domain.toLowerCase()),type:"domain",label:domain,relation:"домен email",details:["DNS: "+(dns.source||"публичный DNS"),dns.security?.spf?"SPF: "+dns.security.spf:"SPF не найден",dns.security?.dmarc?"DMARC: "+dns.security.dmarc:"DMARC не найден"].join("\n")},"DNS Intelligence","email-domain-analysis");
    (dns.mx_hosts||[]).forEach(mx=>addResult({id:graphStableId("domain:"+mx.host.toLowerCase()),type:"domain",label:mx.host,relation:"MX-сервер",details:"Приоритет MX: "+mx.priority},"DNS Intelligence","email-domain-analysis"));
    (dns.records?.A||[]).forEach(ip=>addResult({id:graphStableId("ip:"+ip),type:"ip",label:ip,relation:"A-запись",details:"IP-адрес домена email"},"DNS Intelligence","email-domain-analysis"));
    (dns.records?.AAAA||[]).forEach(ip=>addResult({id:graphStableId("ip:"+ip),type:"ip",label:ip,relation:"AAAA-запись",details:"IPv6-адрес домена email"},"DNS Intelligence","email-domain-analysis"));
   }catch(error){errors.push("DNS: "+(error.message||"ошибка"));}
 }
 discovered=[...collected.values()];
 const nodes=discovered.map((item,index)=>({id:item.id,type:item.type,label:item.label,identity_key:item.identity_key||undefined,details:item.details||"Результат автоматической OSINT-цепочки",x:node.x+150+(index%3)*125,y:node.y+100+Math.floor(index/3)*85,provenance:item.provenance}));
 const discoveredIdentity=item=>item.type==="phone"?"phone:"+String(item.label||"").replace(/\D/g,""):(item.identity_key||item.type+":"+String(item.label||"").toLowerCase());
 const edges=discovered.map(item=>({source:node.id,target:item.id,label:relations.get(item.type+":"+item.label.toLowerCase())||item.relation||"обнаружено",directed:true,provenance:{source:"Автоматическая OSINT-цепочка",tool_id:item.provenance.tool_id,observed_at:new Date().toISOString(),evidence:item.provenance.evidence}}));
 discovered.forEach(item=>{
  (item.relatedIdentityKeys||[]).forEach(identity=>{
   const target=discovered.find(candidate=>discoveredIdentity(candidate)===identity)||graphData.nodes.find(candidate=>discoveredIdentity(candidate)===identity);
   if(target&&target.id!==item.id)edges.push({source:item.id,target:target.id,label:"ссылка WhatsApp указывает на номер",directed:true,provenance:{source:"Анализ ссылки WhatsApp",tool_id:"profile-url-parser",observed_at:new Date().toISOString(),evidence:"Номер извлечён из персонального URL wa.me."}});
  });
 });
 try{
  const response=await fetch(API+"/graph/merge",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({nodes,edges})});
  const saved=await response.json().catch(()=>({}));
  if(!response.ok)throw new Error(saved.error||"Не удалось сохранить результаты.");
  graphData=graphValidate(saved);
  const root=graphData.nodes.find(item=>item.id===node.id);
  const addedIds=new Set(discovered.map(item=>item.id));
  const related=graphData.nodes.filter(item=>addedIds.has(item.id));
  const radius=Math.max(190,Math.min(430,125+related.length*13));
  related.forEach((item,index)=>{const angle=(Math.PI*2*index/Math.max(1,related.length))-Math.PI/2;item.x=root.x+Math.cos(angle)*radius;item.y=root.y+Math.sin(angle)*radius;});
  const positioned=await fetch(API+"/graph",{method:"PUT",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({nodes:graphData.nodes,edges:graphData.edges})});
  const positionedData=await positioned.json().catch(()=>({}));
  if(!positioned.ok)throw new Error(positionedData.error||"Не удалось сохранить расположение графа.");
  graphData=graphValidate(positionedData);graphSelected=node.id;graphSelectedIds=new Set([node.id,...discovered.map(item=>item.id)]);
  // Keep the complete result set in view; focusing only the root hides distant nodes after auto-chain, especially in fullscreen.
  graphRender();graphFitView();graphSelect(node.id);
  if(badge)badge.textContent="СОХРАНЕНО";
  if(status)status.textContent=discovered.length?"Автоцепочка завершена: "+nodes.length+" объектов, "+edges.length+" связей."+(errors.length?" Ошибки: "+errors.join("; "):""):"Автоцепочка завершена, но источники не вернули новых публичных сущностей."+(errors.length?" Ошибки: "+errors.join("; "):"");
 }catch(error){if(status)status.textContent="Автоцепочка: "+(error.message||"ошибка сохранения");}
 finally{graphChainRunning=false;}
}
async function graphRunTransform(node,toolId){
 if(graphChainRunning){const status=document.getElementById("graph-import-status");if(status)status.textContent="Дождитесь завершения автоцепочки.";return;}
 const isNameSearch=node?.type==="person"&&toolId==="person-name-search";
 const transform=(GRAPH_TRANSFORMS[node.type]||[]).find(item=>item.id===toolId);
 if(!transform&&!isNameSearch)return;
 const transformLabel=isNameSearch?"Поиск публичных профилей по ФИО":transform.label;
 const menu=document.getElementById("graph-context-menu"),status=document.getElementById("graph-import-status"),badge=document.getElementById("graph-data-mode");
 if(menu)menu.hidden=true;
 if(status)status.textContent="Запуск "+transformLabel+"…";
 try{
  const response=await fetch(isNameSearch?API+"/graph/person-search":API+"/tools/"+encodeURIComponent(toolId)+"/run",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(isNameSearch?{name:node.label}:transform.params(node.label))});
  const result=await response.json().catch(()=>({}));
  if(!response.ok||!result.success)throw new Error(result.error||result.output||"Инструмент завершился с ошибкой.");
  const extracted=isNameSearch?[
   ...(result.local_items||[]).map((person,index)=>({
    id:"people-db-"+person.id,type:"person",label:person.full_name||person.name||("Профиль базы #"+person.id),
    details:["Уже сохранён в People Database · ID "+person.id,person.phone?"Телефон: "+person.phone:"",person.email?"Email: "+person.email:"",person.city?"Город: "+person.city:""].filter(Boolean).join("\n"),
    relation:"найден во внутренней базе",
    provenance:{source:"People Database",tool_id:"person-name-search",person_id:person.id,observed_at:new Date().toISOString(),confidence:1,evidence:"Найден в общей локальной базе по ФИО и связанным данным."}
   })),
   ...(result.items||[]).flatMap((item,index)=>{
    const urlEntities=graphExtractEntities(item.url,node);
    if(urlEntities.some(entity=>entity.type==="account")){
     return urlEntities.map(entity=>({
      ...entity,
      details:[entity.details,"Новый публичный результат · People Database #"+(item.person_id||result.saved_person_id||"—"),item.snippet?"Фрагмент: "+item.snippet:"","Совпадение личности не подтверждено."].filter(Boolean).join("\n"),
      relation:entity.type==="account"?"возможный публичный профиль / ссылка":entity.relation,
      provenance:{source:"DuckDuckGo",tool_id:"person-name-search",source_url:item.url,person_id:item.person_id||result.saved_person_id,observed_at:new Date().toISOString(),confidence:0.25,evidence:"Публичная поисковая выдача по ФИО «"+node.label+"». Личность кандидата не подтверждена."}
     }));
    }
    return [{
     id:graphStableId("person-profile:"+item.url),type:"person",label:item.title||item.host||("Публичный профиль "+(index+1)),
     details:["Новый публичный результат · сохранён в People Database #"+(item.person_id||result.saved_person_id||"—"),"Сайт: "+(item.host||"—"),"Ссылка: "+item.url,item.snippet?"Фрагмент: "+item.snippet:"","Важно: совпадение личности с исходным ФИО не подтверждено."].filter(Boolean).join("\n"),
     relation:"возможный публичный профиль · не подтверждён",
     provenance:{source:"DuckDuckGo",tool_id:"person-name-search",source_url:item.url,person_id:item.person_id||result.saved_person_id,observed_at:new Date().toISOString(),confidence:0.25,evidence:"Публичная поисковая выдача по ФИО «"+node.label+"». Кандидат сохранён в People Database, личность не подтверждена."}
    }];
   })
  ]:[...graphExtractEntities([result.output,result.data,result.records,result.results].map(value=>typeof value==="string"?value:value?JSON.stringify(value):"").filter(Boolean).join("\n"),node).map(item=>({...item,provenance:{source:transformLabel,tool_id:toolId,observed_at:new Date().toISOString(),evidence:"Извлечено из результата "+transformLabel}}))];
  if(node.type==="phone"&&result.metadata){
   const meta=result.metadata;
   extracted.push({
    id:node.id,type:"phone",label:node.label,
    details:["Источник: анализ номера телефона / libphonenumber","Регион: "+(meta.region||"—"),"Тип: "+(meta.number_type||"—"),"Оператор исходного диапазона: "+(meta.carrier||"—"),"Владелец и местоположение абонента не определяются."].join("\n"),
    relation:"метаданные номера"
   });
  }
  const additions=extracted.map(item=>({id:item.id,type:item.type,label:item.label,identity_key:item.identity_key||undefined,details:item.details||("Получено: "+transformLabel),provenance:item.provenance}));
  const edges=extracted.map(item=>({source:node.id,target:item.id,label:item.relation,directed:true,provenance:{source:transformLabel,tool_id:toolId,observed_at:new Date().toISOString(),evidence:item.provenance?.evidence||"Результат инструмента"}}));
  const extractedIdentity=item=>item.type==="phone"?"phone:"+String(item.label||"").replace(/\D/g,""):(item.identity_key||item.type+":"+String(item.label||"").toLowerCase());
  extracted.forEach(item=>{
   (item.relatedIdentityKeys||[]).forEach(identity=>{
    const target=extracted.find(candidate=>extractedIdentity(candidate)===identity)||graphData.nodes.find(candidate=>extractedIdentity(candidate)===identity);
    if(target&&target.id!==item.id)edges.push({source:item.id,target:target.id,label:"ссылка WhatsApp указывает на номер",directed:true,provenance:{source:"Анализ ссылки WhatsApp",tool_id:"profile-url-parser",observed_at:new Date().toISOString(),evidence:"Номер извлечён из персонального URL wa.me."}});
   });
  });
  const merged=await fetch(API+"/graph/merge",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({nodes:additions,edges})});
  const saved=await merged.json().catch(()=>({}));
  if(!merged.ok)throw new Error(saved.error||"Не удалось сохранить результаты в граф.");
  graphData=graphValidate(saved);graphSelected=node.id;graphSelectedIds=new Set([node.id,...extracted.map(item=>item.id)]);
  graphRender();graphSelect(node.id);graphFocusNode(node.id);
  if(badge)badge.textContent="СОХРАНЕНО";
  if(status)status.textContent=transformLabel+": добавлено "+additions.length+" сущностей и "+edges.length+" связей в общую карту."+(isNameSearch?" В базе найдено: "+(result.local_count||0)+", новых ссылок сохранено: "+(result.saved_count||0)+"."+(result.external_error?" "+result.external_error:"")+" Кандидаты не подтверждают личность.":"");
 }catch(error){if(status)status.textContent=transformLabel+": "+(error.message||"неизвестная ошибка");}
}
const GRAPH_TOOL_LINKS={
 domain:{label:"Domain Search",href:"/modules/domain-search/"},
 ip:{label:"IP Registry",href:"/modules/ip-rdap/"},
 email:{label:"TheHarvester",href:"/modules/theharvester/"},
 person:{label:"Sherlock",href:"/modules/sherlock/"},
 organization:{label:"Google OSINT",href:"/modules/google-osint/"},
 phone:{label:"Анализ номера телефона",href:"/modules/phone-lookup/"}
};
function graphHideContextMenu(){
 const menu=document.getElementById("graph-context-menu");
 if(menu){menu.hidden=true;menu.replaceChildren();}
}
async function graphSearchLocalPeopleFromNode(node,menu){
 const heading=document.createElement("div");heading.className="graph-context-section";heading.textContent="РЕЗУЛЬТАТЫ БАЗЫ ЛЮДЕЙ";menu.append(heading);
 const status=document.createElement("div");status.className="graph-local-search-status";status.textContent="Идёт поиск по всей локальной базе…";menu.append(status);
 const results=document.createElement("div");results.className="graph-local-search-results";menu.append(results);
 try{
  const response=await fetch(API+"/people?q="+encodeURIComponent(node.label)+"&all=1",{headers:{Accept:"application/json"},cache:"no-store"});
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"Ошибка поиска в базе людей");
  const items=Array.isArray(data.items)?data.items:[];
  status.textContent="Найдено совпадений: "+items.length;
  if(!items.length){const empty=document.createElement("small");empty.textContent="Совпадений в локальной базе не найдено.";results.append(empty);return;}
  items.forEach(person=>{
   const button=document.createElement("button");button.type="button";
   button.textContent=String(person.full_name||"Без ФИО")+" · ID "+person.id;
   button.title="Показать профиль в графе";
   button.addEventListener("click",event=>{
    event.preventDefault();event.stopPropagation();
    const id="person:db:"+Number(person.id);
    let match=graphData.nodes.find(item=>item.id===id);
    if(!match){
     if(graphData.nodes.length>=1000){status.textContent="Достигнут лимит узлов графа. Результат найден в базе, но добавить его в граф нельзя.";return;}
     const origin=graphData.nodes.find(item=>item.id===node.id);
     match={id,type:"person",identity_key:"person-db:"+Number(person.id),label:String(person.full_name||"Профиль #"+person.id),details:"Локальная база людей · профиль #"+person.id,provenance:{source:"People Database",tool_id:"people-name-search-local",evidence:"Профиль найден поиском по ФИО в локальной базе."},x:(origin?.x||160)+((graphData.nodes.length%5)-2)*42,y:(origin?.y||120)+90};
     graphData.nodes.push(match);
     persistCurrent();
    }
    graphSelectedIds=new Set([match.id]);graphSelected=match.id;graphRender();graphSelect(match.id);graphFocusNodeSmooth(match.id);graphHideContextMenu();
   });
   results.append(button);
  });
 }catch(error){status.textContent="Ошибка локального поиска: "+(error.message||"неизвестная ошибка");}
}
function graphShowContextMenu(node,event){
 const menu=document.getElementById("graph-context-menu");
 if(!menu)return;
 event.preventDefault();event.stopPropagation();
 graphSelected=node.id;graphSelectedIds.add(node.id);graphRender();graphSelect(node.id);
 menu.replaceChildren();
 const title=document.createElement("div");title.className="graph-context-title";title.textContent=node.label;
 menu.append(title);
 const isFullName=node.type==="person"&&/\s/.test(node.label.trim());
 const transformList=isFullName?[]:(GRAPH_TRANSFORMS[node.type]||[]);
 if(["domain","ip","email","person","phone"].includes(node.type)){const chainButton=document.createElement("button");chainButton.type="button";chainButton.dataset.graphChain="true";chainButton.textContent="Запустить автоцепочку";chainButton.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();graphRunChain(node);});menu.append(chainButton);}
 if(isFullName){
  const heading=document.createElement("div");heading.className="graph-context-section";heading.textContent="ПОИСК ПО ФИО";menu.append(heading);
  const button=document.createElement("button");button.type="button";button.dataset.transform="person-name-search";button.textContent="Найти публичные профили по ФИО";button.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();graphRunTransform(node,"person-name-search");});menu.append(button);
  const localButton=document.createElement("button");localButton.type="button";localButton.dataset.action="local-name-search";localButton.textContent="Найти это ФИО в нашей базе";localButton.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();localButton.disabled=true;localButton.textContent="Поиск…";graphSearchLocalPeopleFromNode(node,menu);});menu.append(localButton);
 }else if(transformList.length){
  const heading=document.createElement("div");heading.className="graph-context-section";heading.textContent="TRANSFORMS · OSINT";menu.append(heading);
  transformList.forEach(item=>{const button=document.createElement("button");button.type="button";button.dataset.transform=item.id;button.textContent=item.label;button.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();graphRunTransform(node,item.id);});menu.append(button);});
 }
 const actions=[
  ["focus","Центрировать объект"],
  ["neighbors","Выбрать соседние объекты"],
  ["copy","Копировать значение"],
  ["delete","Удалить объект"]
 ];
 actions.forEach(([action,label])=>{
  const button=document.createElement("button");button.type="button";button.dataset.action=action;button.textContent=label;button.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();graphContextAction(action,node.id);});menu.append(button);
 });
 const tool=GRAPH_TOOL_LINKS[node.type];
 if(tool){
  const link=document.createElement("a");link.href=tool.href;link.textContent="Открыть "+tool.label;menu.append(link);
 }
 menu.hidden=false;
 const width=menu.offsetWidth||220,height=menu.offsetHeight||180;
 menu.style.left=Math.max(8,Math.min(window.innerWidth-width-8,event.clientX))+"px";
 menu.style.top=Math.max(8,Math.min(window.innerHeight-height-8,event.clientY))+"px";
 menu.querySelector("button")?.focus({preventScroll:true});
}
function graphFocusNode(id){
 const node=graphData.nodes.find(item=>item.id===id),svg=document.getElementById("investigation-graph");
 if(!node||!svg)return;
 const rect=svg.getBoundingClientRect(),width=Math.max(320,rect.width),height=Math.max(220,rect.height);
 graphPan={x:width/2-node.x*graphScale,y:height/2-node.y*graphScale};
 graphApplyTransform();
}
function graphFocusNodeSmooth(id){const node=graphData.nodes.find(item=>item.id===id),svg=document.getElementById("investigation-graph");if(!node||!svg)return;const rect=svg.getBoundingClientRect(),width=Math.max(320,rect.width),height=Math.max(220,rect.height),start={...graphPan},target={x:width/2-node.x*graphScale,y:height/2-node.y*graphScale},began=performance.now(),duration=360;const step=now=>{const t=Math.min(1,(now-began)/duration),ease=1-Math.pow(1-t,3);graphPan={x:start.x+(target.x-start.x)*ease,y:start.y+(target.y-start.y)*ease};graphApplyTransform();if(t<1)requestAnimationFrame(step);};requestAnimationFrame(step);}
function graphContextAction(action,id){
 const node=graphData.nodes.find(item=>item.id===id);if(!node)return;
 if(action==="focus"){graphFocusNode(id);graphHideContextMenu();return;}
 if(action==="neighbors"){
  const related=graphData.edges.filter(edge=>edge.source===id||edge.target===id);
  graphSelectedIds=new Set([id,...related.map(edge=>edge.source===id?edge.target:edge.source)]);
  graphSelected=id;graphRender();graphSelect(id);graphHideContextMenu();return;
 }
 if(action==="copy"){
  if(navigator.clipboard?.writeText){navigator.clipboard.writeText(node.label).then(()=>{const status=document.getElementById("graph-import-status");if(status)status.textContent="Значение скопировано.";}).catch(()=>{});}
  graphHideContextMenu();return;
 }
 if(action==="delete"){graphHideContextMenu();document.dispatchEvent(new CustomEvent("graph:delete-node",{detail:{id}}));}
}
document.addEventListener("click",event=>{
 const menu=document.getElementById("graph-context-menu");
 if(menu&&!menu.hidden&&!menu.contains(event.target))graphHideContextMenu();
});
document.addEventListener("keydown",event=>{if(event.key==="Escape")graphHideContextMenu();});
function graphEdgeConfidence(edge){
 const raw=edge&&edge.provenance?edge.provenance.confidence:undefined;
 const value=raw===null||raw===undefined||raw===""?NaN:Number(raw);
 if(!Number.isFinite(value))return{key:"unconfirmed",label:"Неподтверждённая",percent:null};
 const percent=Math.max(0,Math.min(100,Math.round(value*100)));
 if(value>=0.9)return{key:"confirmed",label:"Подтверждённая",percent};
 if(value>=0.65)return{key:"probable",label:"Вероятная",percent};
 return{key:"unconfirmed",label:"Неподтверждённая",percent};
}
function graphEvidenceSnapshot(provenance){
 const value=provenance&&typeof provenance==="object"?provenance:{};
 const entry={observed_at:value.observed_at||new Date().toISOString()};
 ["source","tool_id","evidence","source_url"].forEach(key=>{if(typeof value[key]==="string"&&value[key].trim())entry[key]=value[key].trim();});
 if(typeof value.confidence==="number"&&Number.isFinite(value.confidence))entry.confidence=Math.max(0,Math.min(1,value.confidence));
 return entry;
}
function graphEvidenceStats(provenance){
 const value=provenance&&typeof provenance==="object"?provenance:{};
 const history=Array.isArray(value.history)?value.history:[];
 const observations=history.slice();
 if(value.source||value.tool_id||value.evidence||value.source_url||typeof value.confidence==="number"){
  const current={source:value.source,tool_id:value.tool_id,evidence:value.evidence,source_url:value.source_url,confidence:value.confidence,observed_at:value.observed_at};
  const signature=item=>JSON.stringify([item.source||"",item.tool_id||"",item.evidence||"",item.source_url||"",item.observed_at||"",item.confidence??null]);
  if(!observations.some(item=>signature(item)===signature(current)))observations.push(current);
 }
 const unique=(items,key)=>[...new Set(items.map(item=>String(item?.[key]||"").trim()).filter(Boolean))];
 const tools=unique(observations,"tool_id"),sources=unique(observations,"source");
 const scores=observations.map(item=>item?.confidence).filter(item=>typeof item==="number"&&Number.isFinite(item)&&item>=0&&item<=1);
 return {observations:observations.length,tools,sources,scores};
}
function graphAppendEvidenceSummary(container,provenance){
 const stats=graphEvidenceStats(provenance);
 const summary=document.createElement("small");
 summary.className="graph-evidence-summary";
 if(!stats.observations){
  summary.textContent="Сопоставление: подтверждающие наблюдения не зарегистрированы.";
 }else{
  summary.textContent="Сопоставление: наблюдений "+stats.observations+" · инструментов "+stats.tools.length+" · источников "+stats.sources.length+".";
  if(stats.scores.length>1){
   const low=Math.round(Math.min(...stats.scores)*100),high=Math.round(Math.max(...stats.scores)*100);
   if(high-low>=35){
    const spread=document.createElement("small");
    spread.className="graph-evidence-spread";
    spread.textContent="Разброс оценок уверенности: "+low+"–"+high+"%. Проверьте основания наблюдений; это не доказывает противоречие фактов.";
    container.append(summary,spread);
    return;
   }
  }
 }
 container.append(summary);
}
function graphFormatEvidenceDate(value){
 if(!value)return"Дата не указана";
 const date=new Date(value);
 return Number.isNaN(date.getTime())?String(value):date.toLocaleString("ru-RU",{dateStyle:"short",timeStyle:"short"});
}
function graphPlatformMeta(node){
 const provenance=node&&node.provenance&&typeof node.provenance==="object"?node.provenance:{};
 const details=String(node&&node.details||"");
 const platform=String(provenance.platform||((details.match(/(?:^|\n)Платформа:\s*([^\n]+)/i)||[])[1])||"").trim().toLowerCase();
 const text=platform+" "+String(node&&node.identity_key||"").toLowerCase()+" "+details.toLowerCase();
 const rules=[
  [/telegram|t\.me|telegram\.me|social:tg/,"telegram"],[/whatsapp|wa\.me|social:wa/,"whatsapp"],
  [/instagram|social:ig/,"instagram"],[/вконтакте|vkontakte|vk\.com|social:vk/,"vk"],
  [/одноклассники|ok\.ru|social:ok/,"odnoklassniki"],[/facebook|fb\.com|social:fb/,"facebook"],
  [/tiktok|social:tt/,"tiktok"],[/(^|\W)x\.com|twitter|social:x/,"x"],
  [/youtube|youtu\.be|social:yt/,"youtube"],[/linkedin|social:in/,"linkedin"],[/snapchat|social:sc/,"snapchat"],
  [/reddit|social:rd/,"reddit"],[/discord|social:dc/,"discord"],
  [/messenger|social:messenger/,"messenger"],[/signal|social:signal/,"signal"]
 ];
 const found=rules.find(([pattern])=>pattern.test(text));
 return found?{asset:"/assets/social/"+found[1]+".svg",platform:platform||found[1]}:{asset:null,platform:platform||"Неизвестная платформа"};
}
function graphRender(){
 const svg=document.getElementById("investigation-graph"),nodesLayer=document.getElementById("graph-nodes"),edgesLayer=document.getElementById("graph-edges"),badgesLayer=document.getElementById("graph-edge-badges");if(!svg||!nodesLayer||!edgesLayer||!badgesLayer)return;
 nodesLayer.replaceChildren();edgesLayer.replaceChildren();badgesLayer.replaceChildren();
 const edgeDefs=graphSvg("defs",{},edgesLayer);
 const arrowMarker=graphSvg("marker",{id:"graph-edge-arrowhead",viewBox:"0 0 8 8",refX:"8",refY:"4",markerWidth:"8",markerHeight:"8",markerUnits:"userSpaceOnUse",orient:"auto"},edgeDefs);
 graphSvg("path",{d:"M0 0 L8 4 L0 8 Z",fill:"#b9d8f5"},arrowMarker);
 const visible=graphVisibleNodes(),visibleIds=new Set(visible.map(node=>node.id));
 // Group frames are derived from current node positions.
 graphLayoutClusters.forEach((cluster,index)=>{
  const members=cluster.ids.map(id=>graphData.nodes.find(node=>node.id===id)).filter(node=>node&&visibleIds.has(node.id));
  if(!members.length)return;
  const minX=Math.min(...members.map(node=>node.x))-45,maxX=Math.max(...members.map(node=>node.x))+45;
  const minY=Math.min(...members.map(node=>node.y))-58,maxY=Math.max(...members.map(node=>node.y))+45;
  const label=cluster.label+" · "+members.length+" узл.",width=Math.max(150,Math.min(320,label.length*6.5+24));
  const rect=graphSvg("rect",{x:minX,y:minY,width:maxX-minX,height:maxY-minY,rx:12,class:"graph-group-frame"},edgesLayer);
  const title=graphSvg("title",{},rect);title.textContent=label;
  graphSvg("rect",{x:minX+10,y:minY+8,width:Math.min(width,maxX-minX-20),height:25,rx:6,class:"graph-group-title-bg"},edgesLayer);
  const text=graphSvg("text",{x:minX+20,y:minY+25,class:"graph-group-title"},edgesLayer);text.textContent=label;
 });
 graphVisibleEdges().forEach((edge,edgeIndex)=>{if(!visibleIds.has(edge.source)||!visibleIds.has(edge.target))return;const a=graphData.nodes.find(node=>node.id===edge.source),b=graphData.nodes.find(node=>node.id===edge.target);if(!a||!b)return;
  const related=graphSelected&&(edge.source===graphSelected||edge.target===graphSelected);
  const edgeKey=JSON.stringify([edge.source,edge.target,String(edge.label||"").toLocaleLowerCase("ru")]);
  const onPath=graphPathEdgeIds.has(edgeKey),isConflict=graphConflictEdgeKeys.has(JSON.stringify([edge.source,edge.target])),confidence=graphEdgeConfidence(edge);
  const dx=b.x-a.x,dy=b.y-a.y,length=Math.max(1,Math.hypot(dx,dy)),ux=dx/length,uy=dy/length;
  // Coordinates are node-icon centres. Stop each edge at the outer icon boundary.
  const sourceRadius=(a.type==="person"?17:13)+10,targetRadius=(b.type==="person"?17:13)+10;
  const x1=a.x+ux*sourceRadius,y1=a.y+uy*sourceRadius;
  const x2=b.x-ux*targetRadius,y2=b.y-uy*targetRadius;
  const reverseExists=graphData.edges.some(other=>other!==edge&&other.source===edge.target&&other.target===edge.source);
  const forwardCanonical=String(edge.source).localeCompare(String(edge.target))<0;
  const curvature=reverseExists?(forwardCanonical?0.15:-0.15):0;
  const canonicalFrom=forwardCanonical?a:b,canonicalTo=forwardCanonical?b:a;
  const canonicalLength=Math.max(1,Math.hypot(canonicalTo.x-canonicalFrom.x,canonicalTo.y-canonicalFrom.y));
  const canonicalUx=(canonicalTo.x-canonicalFrom.x)/canonicalLength,canonicalUy=(canonicalTo.y-canonicalFrom.y)/canonicalLength;
  // Detect transit edges whose straight segment would pass through a third node.
  const blockingNode=graphData.nodes.find(node=>{
   if(node.id===a.id||node.id===b.id)return false;
   const vx=b.x-a.x,vy=b.y-a.y,denom=vx*vx+vy*vy||1;
   const t=((node.x-a.x)*vx+(node.y-a.y)*vy)/denom;
   if(t<=0.08||t>=0.92)return false;
   const px=a.x+t*vx,py=a.y+t*vy;
   return Math.hypot(node.x-px,node.y-py)<60;
  });
  const controlX=(x1+x2)/2-canonicalUy*curvature*length;
  const controlY=(y1+y2)/2+canonicalUx*curvature*length+(blockingNode?220:0);
  const isCurved=!!curvature||!!blockingNode;
  const hasArrow=edge.directed!==false&&length>sourceRadius+targetRadius+8;
  const lineAttrs={d:isCurved?("M "+x1+" "+y1+" Q "+controlX+" "+controlY+" "+x2+" "+y2):("M "+x1+" "+y1+" L "+x2+" "+y2),fill:"none",class:"graph-edge-line is-"+confidence.key+(related?" is-related":"")+(onPath?" is-path":"")+(blockingNode?" is-obstacle-bypass":"")+(isConflict?" is-conflict":""),"aria-label":"От "+a.label+" к "+b.label+": "+edge.label+" · "+confidence.label,opacity:graphPathEdgeIds.size&&!onPath?"0.10":(graphSelected&&!related?"0.14":"1"),"stroke-width":onPath?"4":undefined};
  if(hasArrow)lineAttrs["marker-end"]="url(#graph-edge-arrowhead)";
  const line=graphSvg("path",lineAttrs,edgesLayer);
  line.addEventListener("pointerenter",()=>{const badge=badgesLayer.querySelector('[data-edge-index="'+edgeIndex+'"]');if(badge)badge.classList.add("is-hover");});
  line.addEventListener("pointerleave",()=>{const badge=badgesLayer.querySelector('[data-edge-index="'+edgeIndex+'"]');if(badge)badge.classList.remove("is-hover");});
  const tooltip=graphSvg("title",{},line);
  tooltip.textContent=(hasArrow?"Направление: "+a.label+" → "+b.label+" · ":"")+edge.label+" · "+confidence.label+(confidence.percent===null?"":" · "+confidence.percent+"%")+(edge.provenance?.source?" · "+edge.provenance.source:"");
  if((graphData.edges.length<=35||related||onPath)&&(!graphPathEdgeIds.size||onPath)){
   const textValue=String(edge.label||"Связь");
   // Preserve the complete relationship label; wider layout spacing and obstacle routing
   // provide room instead of hiding meaningful text behind ellipses.
   const compact=textValue;
   const width=Math.min(220,Math.max(56,compact.length*5.3+14));
   // Exact midpoint of a quadratic Bezier at t = 0.5; for a line this is its midpoint.
   // A compact badge leaves clearance around both endpoint icons, including the person node.
   const labelX=isCurved?0.25*x1+0.5*controlX+0.25*x2:(x1+x2)/2;
   const labelY=isCurved?0.25*y1+0.5*controlY+0.25*y2:(y1+y2)/2;
   const group=graphSvg("g",{class:"graph-edge-label-group"+(related||onPath?" is-visible":""),"data-edge-index":String(edgeIndex)},badgesLayer);
   graphSvg("rect",{x:labelX-width/2,y:labelY-10,width,height:20,rx:6,class:"graph-edge-label-bg"},group);
   const label=graphSvg("text",{x:labelX,y:labelY+3,class:"graph-edge-label is-"+confidence.key+(onPath?" is-path":"")+(isConflict?" is-conflict":""),"text-anchor":"middle","paint-order":"stroke","stroke":"#070e1a","stroke-width":"4","stroke-linejoin":"round"},group);
   label.textContent=compact;
   const labelTooltip=graphSvg("title",{},group);labelTooltip.textContent=textValue+" · "+(Array.isArray(edge.tags)?edge.tags.join(" / "):edge.label);
  }
 });
 visible.forEach(node=>{
  const onPath=graphPathNodeIds.has(node.id);
  const isNeighbor=!!graphSelected&&graphData.edges.some(edge=>(edge.source===graphSelected&&edge.target===node.id)||(edge.target===graphSelected&&edge.source===node.id));
  const focusDim=!!graphSelected&&graphSelected!==node.id&&!isNeighbor;
  const group=graphSvg("g",{class:"graph-node"+(graphSelected===node.id?" is-selected":"")+(isNeighbor?" is-neighbor":"")+(onPath?" is-path":"")+(graphConflictNodeIds.has(node.id)?" is-conflict":""),transform:"translate("+node.x+" "+node.y+")",tabindex:"0",role:"button","aria-label":GRAPH_TYPE_LABELS[node.type]+": "+node.label,"data-node-id":node.id,opacity:graphPathNodeIds.size&&!onPath?"0.20":(focusDim?"0.18":"1")},nodesLayer);
  graphSvg("circle",{r:node.type==="person"?24:19,class:"graph-node-halo"},group);
  graphSvg("circle",{r:node.type==="person"?17:13,class:"graph-node-core type-"+node.type},group);
  const nodeIcons={person:"●",domain:"◎",ip:"⌖",email:"✉",organization:"▦",phone:"☎",account:"＠",location:"⌖"};const brand=node.type==="account"?graphPlatformMeta(node):null;if(brand&&brand.asset){graphSvg("image",{x:-12,y:-12,width:24,height:24,href:brand.asset,preserveAspectRatio:"xMidYMid meet",class:"graph-brand-logo"},group);}else{const icon=graphSvg("text",{x:0,y:5,class:"graph-node-icon","text-anchor":"middle"},group);icon.textContent=nodeIcons[node.type]||"◈";}
  const short=GRAPH_TYPE_LABELS[node.type].toUpperCase();const type=graphSvg("text",{x:0,y:42,class:"graph-node-type","text-anchor":"middle"},group);type.textContent=short;
  const fullNodeLabel=String(node.label||"");
  const splitAt=fullNodeLabel.indexOf(" · ");
  const mainValue=(splitAt>=0?fullNodeLabel.slice(0,splitAt):fullNodeLabel).trim();
  const metadata=splitAt>=0?fullNodeLabel.slice(splitAt+3).trim():"";
  const words=mainValue.split(/\s+/).filter(Boolean),mainLines=[];let currentLine="";
  words.forEach(word=>{const candidate=currentLine?currentLine+" "+word:word;if(candidate.length>27&&currentLine){mainLines.push(currentLine);currentLine=word;}else currentLine=candidate;});
  if(currentLine)mainLines.push(currentLine);
  const label=graphSvg("text",{x:0,y:59,class:"graph-node-label","text-anchor":"middle"},group);
  mainLines.slice(0,2).forEach((lineText,index)=>{const span=graphSvg("tspan",{x:0,dy:index===0?0:14},label);span.textContent=lineText;});
  if(metadata){const meta=graphSvg("text",{x:0,y:88,class:"graph-node-meta","text-anchor":"middle"},group);meta.textContent=metadata.length>34?metadata.slice(0,33)+"…":metadata;}
  const nodeTooltip=graphSvg("title",{},group);nodeTooltip.textContent=GRAPH_TYPE_LABELS[node.type]+": "+fullNodeLabel;
  if(graphSelectedIds.has(node.id))group.classList.add("is-group-selected");
  group.addEventListener("click",event=>{
   if(event.shiftKey||event.ctrlKey||event.metaKey){
    if(graphSelectedIds.has(node.id))graphSelectedIds.delete(node.id);else graphSelectedIds.add(node.id);
    graphSelected=node.id;graphRender();graphSelect(node.id);
   }else{
    graphSelectedIds.clear();graphSelectedIds.add(node.id);graphSelect(node.id);
   }
  });
  group.addEventListener("keydown",event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();graphSelectedIds.clear();graphSelectedIds.add(node.id);graphSelect(node.id);}});
  group.addEventListener("dblclick",event=>{event.preventDefault();graphSelectedIds.clear();graphSelectedIds.add(node.id);graphSelect(node.id);graphFocusNodeSmooth(node.id);graphRender();});
  group.addEventListener("contextmenu",event=>graphShowContextMenu(node,event));
  group.addEventListener("pointerdown",event=>{
   if(event.button!==0)return;
   event.preventDefault();event.stopPropagation();
   if(!graphSelectedIds.has(node.id)){graphSelectedIds.clear();graphSelectedIds.add(node.id);}
   const point=graphPointerPosition(svg,event),ids=[...graphSelectedIds];
   const positions=ids.map(id=>{const item=graphData.nodes.find(entry=>entry.id===id);return item?{id,x:item.x,y:item.y}:null;}).filter(Boolean);
   graphDrag={kind:"node",ids,positions,x:point.x,y:point.y,moved:false};
   svg.setPointerCapture(event.pointerId);
  });
 });
 const empty=document.getElementById("graph-empty-state");if(empty)empty.hidden=visible.length>0;
 const summary=document.getElementById("graph-summary");if(summary)summary.textContent=visible.length+" узлов · "+graphData.edges.filter(edge=>visibleIds.has(edge.source)&&visibleIds.has(edge.target)).length+" связей";
 const pathButton=document.getElementById("graph-find-path");if(pathButton)pathButton.disabled=graphSelectedIds.size<2;
 const clearPathButton=document.getElementById("graph-clear-path");if(clearPathButton){clearPathButton.hidden=!graphPathNodeIds.size;clearPathButton.disabled=!graphPathNodeIds.size;}
  const typeCounts={person:0,domain:0,ip:0,email:0,organization:0,phone:0,account:0,location:0};
  graphData.nodes.forEach(node=>{if(Object.prototype.hasOwnProperty.call(typeCounts,node.type))typeCounts[node.type]++;});
  const setStat=(id,value)=>{const el=document.getElementById(id);if(el)el.textContent=String(value);};
  setStat("graph-stat-total",graphData.nodes.length);
  Object.entries(typeCounts).forEach(([type,count])=>{setStat("graph-stat-"+type,count);const filter=document.querySelector('[data-graph-filter="'+type+'"]');if(filter)filter.hidden=count===0;const segment=document.querySelector('[data-graph-type="'+type+'"]');if(segment){segment.hidden=count===0;segment.setAttribute("aria-pressed",String(filter?.getAttribute("aria-pressed")!=="false"));}});
  setStat("graph-stat-edges",graphData.edges.length);
  const hint=document.getElementById("graph-composition-hint");
  if(hint)hint.textContent=graphData.nodes.length?"Статистика всего набора данных · фильтры карты не влияют на эти показатели.":"Добавьте результаты анализа — здесь появится статистика сущностей и связей.";
 graphApplyTransform();
}


if(GRAPH_EMBED_MODE){
 window.addEventListener("message",event=>{
  if(event.origin!==window.location.origin||event.source!==window.parent||event.data?.type!=="osint-panel:mount-company-graph")return;
  try{
   graphData=graphValidate(event.data.graph);
   document.documentElement.classList.add("company-graph-mounted");
   graphReplayReadOnly=true;
   graphSelected=null;graphSelectedIds.clear();graphPathNodeIds.clear();graphPathEdgeIds.clear();
   const savedLayout=localStorage.getItem(GRAPH_EMBED_LAYOUT_KEY)||event.data.layoutMode||"semantic";
   if(typeof window.graphApplyCompanyLayout==="function")window.graphApplyCompanyLayout(savedLayout);
   const badge=document.getElementById("graph-data-mode");
   if(badge)badge.textContent="ДОСЬЕ КОМПАНИИ · ТОЛЬКО ПРОСМОТР";
   const status=document.getElementById("graph-import-status");
   if(status)status.textContent="Отдельный набор корпоративного досье · общая карта SQLite не изменяется.";
   graphRender();
   requestAnimationFrame(()=>{graphFitView();graphRender();});
   event.source.postMessage({type:"osint-panel:company-graph-mounted"},event.origin);
  }catch(error){
   const status=document.getElementById("graph-import-status");
   if(status)status.textContent="Не удалось загрузить граф досье: "+(error.message||"ошибка данных");
  }
 });
}

function graphSelect(id){
 graphSelected=id;
 const node=graphData.nodes.find(item=>item.id===id),panel=document.getElementById("graph-node-details");
 if(!panel||!node)return;
 panel.hidden=false;panel.setAttribute("aria-hidden","false");
 panel.replaceChildren();
 const drawerClose=document.createElement("button");drawerClose.type="button";drawerClose.className="graph-drawer-close";drawerClose.setAttribute("aria-label","Закрыть панель");drawerClose.textContent="×";drawerClose.addEventListener("click",()=>{panel.hidden=true;panel.setAttribute("aria-hidden","true");graphSelected=null;graphSelectedIds.clear();const linkButton=document.getElementById("graph-link-nodes");if(linkButton)linkButton.disabled=true;graphRender();});panel.append(drawerClose);
 const type=document.createElement("span");type.className="graph-detail-type";type.textContent=GRAPH_TYPE_LABELS[node.type].toUpperCase();
 const title=document.createElement("strong");title.textContent=node.label;
 const identity=document.createElement("small");identity.className="graph-detail-id";identity.textContent="ID: "+node.id;
 const description=document.createElement("p");description.textContent=node.details||"Дополнительное описание не указано.";
 const provenance=node.provenance&&typeof node.provenance==="object"?node.provenance:{};
 const evidence=document.createElement("div");evidence.className="graph-evidence";
 const evidenceTitle=document.createElement("small");evidenceTitle.textContent="ИСТОЧНИКИ И ДОКАЗАТЕЛЬСТВА";evidence.append(evidenceTitle);
 const evidenceRows=[];
 if(provenance.source)evidenceRows.push("Источник: "+provenance.source);
 if(provenance.tool_id)evidenceRows.push("Инструмент: "+provenance.tool_id);
 if(provenance.observed_at)evidenceRows.push("Зафиксировано: "+provenance.observed_at);
 if(typeof provenance.confidence==="number")evidenceRows.push("Уверенность: "+Math.round(provenance.confidence*100)+"%");
 if(provenance.evidence)evidenceRows.push("Основание: "+provenance.evidence);
 evidenceRows.forEach(value=>{const line=document.createElement("p");line.textContent=value;evidence.append(line);});
 graphAppendEvidenceSummary(evidence,provenance);
 if(provenance.source_url){try{const u=new URL(provenance.source_url);if(["http:","https:"].includes(u.protocol)){const link=document.createElement("a");link.href=u.href;link.target="_blank";link.rel="noopener noreferrer";link.textContent="Открыть источник";evidence.append(link);}}catch(_){}}
 if(!evidenceRows.length&&!provenance.source_url){const empty=document.createElement("small");empty.textContent="Метаданные источника пока не добавлены.";evidence.append(empty);}
 const edges=graphData.edges.filter(edge=>edge.source===id||edge.target===id);
 const related=document.createElement("small");related.textContent="Связей: "+edges.length;
 const neighbors=document.createElement("div");neighbors.className="graph-neighbor-list";
 const neighborTitle=document.createElement("small");neighborTitle.textContent="СВЯЗАННЫЕ ОБЪЕКТЫ";
 neighbors.append(neighborTitle);
 const neighborIds=[...new Set(edges.map(edge=>edge.source===id?edge.target:edge.source))];
 if(!neighborIds.length){const empty=document.createElement("small");empty.textContent="Связанных объектов пока нет.";neighbors.append(empty);}
 neighborIds.slice(0,24).forEach(otherId=>{
  const other=graphData.nodes.find(item=>item.id===otherId);if(!other)return;
  const pairEdges=edges.filter(edge=>(edge.source===id&&edge.target===otherId)||(edge.source===otherId&&edge.target===id));
  const relationNames=[...new Set(pairEdges.flatMap(edge=>Array.isArray(edge.provenance?.relation_labels)?edge.provenance.relation_labels:[edge.label]).filter(Boolean))];
  const button=document.createElement("button");button.type="button";button.textContent=GRAPH_TYPE_LABELS[other.type]+" · "+other.label+(relationNames.length?" — "+relationNames.join(" / "):"");
  button.addEventListener("click",()=>{graphSelectedIds.clear();graphSelectedIds.add(other.id);graphSelect(other.id);graphFocusNode(other.id);});
  neighbors.append(button);
 });
 const profileLine=String(node.details||"").split("\n").find(line=>/^(?:URL профиля|Profile URL):/i.test(line.trim()));
 const profileUrlText=profileLine?profileLine.trim().replace(/^(?:URL профиля|Profile URL):\s*/i,""):"";
 if(profileUrlText){
  try{
   const profileUrl=new URL(profileUrlText);
   if(profileUrl.protocol==="https:"||profileUrl.protocol==="http:"){
    const openProfile=document.createElement("button");openProfile.type="button";openProfile.textContent="Открыть профиль";
    openProfile.addEventListener("click",()=>window.open(profileUrl.href,"_blank","noopener,noreferrer"));
    const urlText=document.createElement("small");urlText.className="graph-profile-url";urlText.textContent=profileUrl.href;
    panel.append(urlText,openProfile);
   }
  }catch(_){}
 }

 if(graphSelectedIds.size>1){
  const createLink=document.createElement("button");createLink.type="button";createLink.className="graph-create-link";
  createLink.textContent="Создать связь между выбранными ("+graphSelectedIds.size+")";
  createLink.addEventListener("click",async()=>{
   const ids=[...graphSelectedIds].filter(value=>graphData.nodes.some(item=>item.id===value));
   if(ids.length<2)return;
   const label=window.prompt("Тип направленной связи: от первого выбранного объекта к остальным.", "ссылается на");
   if(label===null)return;
   const cleanLabel=String(label).trim().slice(0,100);
   if(!cleanLabel){window.alert("Название связи не может быть пустым.");return;}
   const edges=ids.slice(1).map(target=>({source:ids[0],target,label:cleanLabel}));
   try{
    const response=await fetch(API+"/graph/merge",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({nodes:[],edges})});
    const saved=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(saved.error||"Не удалось сохранить связь.");
    graphData=graphValidate(saved);graphSelected=ids[0];graphRender();graphSelect(ids[0]);
    const status=document.getElementById("graph-import-status");
    if(status)status.textContent="Создано связей: "+edges.length+" · "+cleanLabel;
   }catch(error){window.alert(error.message||"Ошибка создания связи.");}
  });
  panel.append(createLink);
 }
 const evidenceEdit=document.createElement("button");evidenceEdit.type="button";evidenceEdit.className="graph-create-link";evidenceEdit.textContent="Добавить / изменить источник";
 evidenceEdit.addEventListener("click",async()=>{
  const source=window.prompt("Источник (например, DNS lookup, публичный профиль):",provenance.source||"");
  if(source===null)return;
  const sourceUrl=window.prompt("URL источника (необязательно):",provenance.source_url||"");
  if(sourceUrl===null)return;
  const evidenceText=window.prompt("Что именно подтверждает результат?",provenance.evidence||"");
  if(evidenceText===null)return;
  const confidenceText=window.prompt("Уверенность от 0 до 100 (необязательно):",typeof provenance.confidence==="number"?String(Math.round(provenance.confidence*100)):"");
  if(confidenceText===null)return;
  const confidence=confidenceText.trim()===""?undefined:Number(confidenceText);
  if(confidence!==undefined&&(!Number.isFinite(confidence)||confidence<0||confidence>100)){window.alert("Уверенность должна быть числом от 0 до 100.");return;}
  const next={...graphData,nodes:graphData.nodes.map(item=>item.id===id?{...item,provenance:{...provenance,source:source.trim(),source_url:sourceUrl.trim(),evidence:evidenceText.trim(),confidence:confidence===undefined?undefined:confidence/100,observed_at:new Date().toISOString()}}:item)};
  try{
   const response=await fetch(API+"/graph",{method:"PUT",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({nodes:next.nodes,edges:next.edges})});
   const saved=await response.json().catch(()=>({}));
   if(!response.ok)throw new Error(saved.error||"Не удалось сохранить источник.");
   graphData=graphValidate(saved);graphRender();graphSelect(id);
  }catch(error){window.alert(error.message||"Ошибка сохранения источника.");}
 });
 panel.append(evidenceEdit);
 const edgeEvidence=document.createElement("div");edgeEvidence.className="graph-neighbor-list";
 const edgeEvidenceTitle=document.createElement("small");edgeEvidenceTitle.textContent="СВЯЗИ И ИХ ДОКАЗАТЕЛЬСТВА";edgeEvidence.append(edgeEvidenceTitle);
 edges.forEach((edge,index)=>{
  const row=document.createElement("div");row.className="graph-edge-evidence-row";
  const edgeProvenance=edge.provenance&&typeof edge.provenance==="object"?edge.provenance:{};
  const label=document.createElement("small");label.textContent=edge.label+" · "+(edgeProvenance.source||"источник не указан");
  const tags=document.createElement("small");tags.className="graph-edge-tags";tags.textContent="Все типы связи: "+[...new Set([...(Array.isArray(edge.tags)?edge.tags:[]),...(Array.isArray(edgeProvenance.relation_labels)?edgeProvenance.relation_labels:[])])].join(" · ");
  const confidence=graphEdgeConfidence(edge);
  const status=document.createElement("span");status.className="graph-edge-status is-"+confidence.key;status.textContent=confidence.label+(confidence.percent===null?"":" · "+confidence.percent+"%");
  const meta=document.createElement("p");meta.className="graph-edge-evidence-meta";
  const metaParts=[];
  if(edgeProvenance.tool_id)metaParts.push("Инструмент: "+edgeProvenance.tool_id);
  if(edgeProvenance.observed_at)metaParts.push("Зафиксировано: "+edgeProvenance.observed_at);
  if(edgeProvenance.evidence)metaParts.push("Основание: "+edgeProvenance.evidence);
  meta.textContent=metaParts.join(" · ")||"Метаданные источника пока не добавлены.";
  const history=Array.isArray(edgeProvenance.history)?edgeProvenance.history:[];
  const historyItems=history.length?history.slice(-8).reverse():((edgeProvenance.source||edgeProvenance.tool_id||edgeProvenance.evidence)?[graphEvidenceSnapshot(edgeProvenance)]:[]);
  const timeline=document.createElement("div");timeline.className="graph-evidence-history";
  const timelineTitle=document.createElement("small");timelineTitle.className="graph-evidence-history-title";timelineTitle.textContent="ИСТОРИЯ ДОКАЗАТЕЛЬСТВ · "+(history.length||historyItems.length);timeline.append(timelineTitle);
  historyItems.forEach((entry,index)=>{
   const item=document.createElement("div");item.className="graph-evidence-history-item";
   const marker=document.createElement("i");marker.className="graph-evidence-history-marker";
   const content=document.createElement("div");content.className="graph-evidence-history-content";
   const date=document.createElement("strong");date.textContent=graphFormatEvidenceDate(entry.observed_at);
   const detail=document.createElement("p");
   const parts=[];
   if(entry.tool_id)parts.push(entry.tool_id);
   if(entry.source)parts.push(entry.source);
   if(typeof entry.confidence==="number")parts.push("Оценка "+Math.round(entry.confidence*100)+"%");
   detail.textContent=parts.join(" · ")||"Наблюдение без указанных источника и инструмента";
   const evidenceText=document.createElement("small");evidenceText.textContent=entry.evidence||"Основание не указано";
   content.append(date,detail,evidenceText);
   if(entry.source_url){try{const url=new URL(entry.source_url);if(["http:","https:"].includes(url.protocol)){const link=document.createElement("a");link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";link.textContent="Источник";content.append(link);}}catch(_){}}
   item.append(marker,content);timeline.append(item);
  });
  if(!historyItems.length){const empty=document.createElement("small");empty.className="graph-evidence-history-empty";empty.textContent="История начнёт собираться после новых наблюдений или изменения данных связи.";timeline.append(empty);}
  const edit=document.createElement("button");edit.type="button";edit.textContent="Изменить";
  edit.addEventListener("click",async()=>{
   const nextLabel=window.prompt("Тип связи:",edge.label||"Связь");if(nextLabel===null)return;
   if(!nextLabel.trim()){window.alert("Название связи не может быть пустым.");return;}
   const nextSource=window.prompt("Источник связи:",edge.provenance?.source||"");if(nextSource===null)return;
   const nextUrl=window.prompt("URL источника (необязательно):",edge.provenance?.source_url||"");if(nextUrl===null)return;
   const nextEvidence=window.prompt("Основание связи:",edge.provenance?.evidence||"");if(nextEvidence===null)return;
   const currentConfidence=typeof edge.provenance?.confidence==="number"?String(Math.round(edge.provenance.confidence*100)):"";
   const confidenceText=window.prompt("Оценка доказательств от 0 до 100 (пусто — не оценено):",currentConfidence);if(confidenceText===null)return;
   const confidence=confidenceText.trim()===""?null:Number(confidenceText);
   if(confidence!==null&&(!Number.isFinite(confidence)||confidence<0||confidence>100)){window.alert("Оценка должна быть числом от 0 до 100.");return;}
   const updatedEdges=graphData.edges.map(item=>{
    if(item!==edge)return item;
    const previous=item.provenance&&typeof item.provenance==="object"?item.provenance:{};
    const history=Array.isArray(previous.history)?previous.history.slice(-49):[];
    if(!history.length&&(previous.source||previous.tool_id||previous.evidence||typeof previous.confidence==="number"))history.push(graphEvidenceSnapshot(previous));
    const nextProvenance={...previous,source:nextSource.trim(),source_url:nextUrl.trim(),evidence:nextEvidence.trim(),confidence:confidence===null?null:confidence/100,observed_at:new Date().toISOString()};
    history.push(graphEvidenceSnapshot(nextProvenance));
    nextProvenance.history=history.slice(-50);
    return {...item,label:nextLabel.trim(),provenance:nextProvenance};
   });
   try{
    const response=await fetch(API+"/graph",{method:"PUT",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({nodes:graphData.nodes,edges:updatedEdges})});
    const saved=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(saved.error||"Не удалось сохранить связь.");
    graphData=graphValidate(saved);graphRender();graphSelect(id);
   }catch(error){window.alert(error.message||"Ошибка сохранения связи.");}
  });
  graphAppendEvidenceSummary(row,edgeProvenance);
 row.append(label,tags,status,meta,timeline,edit);edgeEvidence.append(row);
 });
 if(edges.length)panel.append(edgeEvidence);
 const actions=document.createElement("div");actions.className="graph-detail-actions";
 const copy=document.createElement("button");copy.type="button";copy.textContent="Копировать";copy.addEventListener("click",()=>navigator.clipboard?.writeText(node.label));
 const remove=document.createElement("button");remove.type="button";remove.className="graph-delete-node";remove.textContent="Удалить объект";
 remove.addEventListener("click",()=>document.dispatchEvent(new CustomEvent("graph:delete-node",{detail:{id}})));
 actions.append(copy,remove);
 const groupInfo=document.createElement("small");groupInfo.className="graph-group-hint";groupInfo.textContent="Телефон: два пальца — увеличить или уменьшить, один палец по фону — переместить граф. Shift + щелчок — выбрать несколько узлов. Правый клик — действия.";
 panel.append(type,title,identity,description,evidence,related,neighbors,actions,groupInfo);
 const linkButton=document.getElementById("graph-link-nodes");if(linkButton)linkButton.disabled=graphSelectedIds.size<2;
 graphRender();
}
function graphResetView(){graphScale=1;graphPan={x:0,y:0};graphApplyTransform();}
function graphFitView(){
 const nodes=graphVisibleNodes(),svg=document.getElementById("investigation-graph");
 if(!svg)return;
 const rect=svg.getBoundingClientRect(),width=Math.max(320,rect.width||760),height=Math.max(220,rect.height||320);
 svg.setAttribute("viewBox","0 0 "+width+" "+height);
 if(!nodes.length){graphResetView();return;}
 const xs=nodes.map(node=>Number(node.x)||0),ys=nodes.map(node=>Number(node.y)||0);
 const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
 const pad=145,spanX=Math.max(160,maxX-minX+pad*2),spanY=Math.max(160,maxY-minY+pad*2);
 graphScale=Math.max(.025,Math.min(2.5,(width-36)/spanX,(height-36)/spanY));
 graphPan={x:width/2-((minX+maxX)/2)*graphScale,y:height/2-((minY+maxY)/2)*graphScale};
 graphApplyTransform();
}
async function graphWire(){
 const svg=document.getElementById("investigation-graph");if(!svg)return;
 const badge=document.getElementById("graph-data-mode"),input=document.getElementById("graph-json-input"),status=document.getElementById("graph-import-status");
 const datasetSelect=document.getElementById("graph-investigation-select");
 const investigationNew=document.getElementById("graph-investigation-new");
 const investigationRename=document.getElementById("graph-investigation-rename");
 const investigationDelete=document.getElementById("graph-investigation-delete");
 let investigationItems=[],activeInvestigationId=null;
 let serverGraph={nodes:[],edges:[]};
 let serverUpdatedAt=null;
 let graphReplayOriginal=null;
 const graphReplayControlIds=["graph-investigation-select","graph-save-investigation","graph-investigation-new","graph-investigation-rename","graph-investigation-delete","graph-add-node","graph-link-nodes","graph-clear-button","graph-import-button"];
 const setGraphReplayMode=active=>{
  graphReplayReadOnly=Boolean(active);
  graphReplayControlIds.forEach(id=>{
   const control=document.getElementById(id);
   if(!control)return;
   if(active){
    if(!control.hasAttribute("data-replay-was-disabled"))control.setAttribute("data-replay-was-disabled",control.disabled?"1":"0");
    control.disabled=true;
   }else if(control.hasAttribute("data-replay-was-disabled")){
    control.disabled=control.getAttribute("data-replay-was-disabled")==="1";
    control.removeAttribute("data-replay-was-disabled");
   }
  });
  const badge=document.getElementById("graph-data-mode");
  if(badge)badge.textContent=active?"ИСТОРИЧЕСКИЙ СНИМОК":(serverUpdatedAt?"СОХРАНЕНО":"АКТУАЛЬНЫЙ ГРАФ");
 };
 document.addEventListener("click",event=>{
  if(!graphReplayReadOnly)return;
  const control=event.target.closest("#graph-investigation-select,#graph-save-investigation,#graph-investigation-new,#graph-investigation-rename,#graph-investigation-delete,#graph-add-node,#graph-link-nodes,#graph-clear-button,#graph-import-button,.graph-create-link,.graph-delete-node,[data-graph-chain],[data-transform],[data-action]");
  if(!control)return;
  event.preventDefault();
  event.stopImmediatePropagation();
  graphReplayWriteBlocked();
 },true);
 svg.addEventListener("pointerdown",event=>{
  if(!graphReplayReadOnly||GRAPH_EMBED_MODE||!event.target.closest(".graph-node"))return;
  event.preventDefault();
  event.stopImmediatePropagation();
 },true);
 document.addEventListener("graph:replay",event=>{
  try{
   const detail=event.detail||{};
   if(!graphReplayOriginal)graphReplayOriginal=graphValidate(graphData);
   graphData=graphValidate(detail.graph);
   graphSelected=null;graphSelectedIds.clear();graphPathNodeIds.clear();graphPathEdgeIds.clear();
   setGraphReplayMode(true);graphRender();graphFitView();
   if(status)status.textContent="Просмотр снимка от "+(detail.snapshot?.captured_at||"неизвестной даты")+" · режим только для чтения.";
  }catch(error){if(status)status.textContent="Не удалось показать снимок: "+(error.message||"ошибка");}
 });
 document.addEventListener("graph:replay-exit",()=>{
  if(!graphReplayOriginal)return;
  graphData=graphReplayOriginal;graphReplayOriginal=null;
  graphSelected=null;graphSelectedIds.clear();graphPathNodeIds.clear();graphPathEdgeIds.clear();
  setGraphReplayMode(false);graphRender();
  if(status)status.textContent="Возвращено текущее состояние графа. Изменения не вносились.";
 });
 const requestGraph=async(method="GET",payload=null,path="/graph")=>{
  const normalizedMethod=String(method||"GET").toUpperCase();
  const isInvestigationWrite=(path.startsWith("/graph")||path.startsWith("/investigations"))&&!path.startsWith("/investigations/notes");
  if(graphReplayReadOnly&&normalizedMethod!=="GET"&&isInvestigationWrite)throw new Error("Архивный снимок доступен только для чтения. Вернитесь к общей карте, чтобы вносить изменения.");
  const response=await fetch(API+path,{method,headers:{"Content-Type":"application/json",Accept:"application/json"},body:payload?JSON.stringify(payload):undefined,cache:"no-store"});
  const data=await response.json().catch(()=>({}));
  if(!response.ok)throw new Error(data.error||"Не удалось обратиться к хранилищу графа.");
  return data;
 };
 try{
  const loaded=await requestGraph("GET");
  serverGraph=graphValidate(loaded);
  serverUpdatedAt=loaded.updated_at||null;
 }catch(error){
  if(status)status.textContent="Хранилище графа недоступно: "+(error.message||"ошибка");
 }
 const legacy=graphReadLocal();
 const renderInvestigationOptions=()=>{
  if(!datasetSelect)return;
  datasetSelect.replaceChildren();
  investigationItems.forEach(item=>{
   const option=document.createElement("option");option.value=item.id;
   const label=String(item.name||"").trim();option.textContent=(label&&!/^\d+(?:\s*[-–—]\s*\d+\s*объект.*)?$/i.test(label)?label:"Расследование #"+item.id)+" ("+item.node_count+" объектов)";
   datasetSelect.append(option);
  });
  datasetSelect.value=activeInvestigationId||"";
  const has=investigationItems.length>0;
  if(investigationRename)investigationRename.disabled=!has;
  if(investigationDelete)investigationDelete.disabled=investigationItems.length<=1;
 };
 const loadInvestigationList=async()=>{
  const result=await requestGraph("GET",null,"/investigations");
  investigationItems=Array.isArray(result.items)?result.items:[];
  activeInvestigationId=result.active_id||investigationItems[0]?.id||null;
  renderInvestigationOptions();
  return result;
 };
 const setMode=()=>{
  graphSelected=null;graphSelectedIds.clear();graphPathNodeIds.clear();graphPathEdgeIds.clear();
  if(graphData.nodes.length){autoLayout();graphAutoLayoutSignature=graphData.nodes.map(node=>node.id).sort().join("|");}
  const drawer=document.getElementById("graph-node-details");if(drawer){drawer.hidden=true;drawer.setAttribute("aria-hidden","true");}
  if(badge)badge.textContent=serverGraph.nodes.length?"СОХРАНЕНО":"КАРТА ПУСТА";
  if(status&&!serverGraph.nodes.length)status.textContent="Карта пока пуста. Запустите анализ — найденные сущности появятся здесь автоматически.";
  graphRender();
  requestAnimationFrame(()=>{graphFitView();graphRender();});
 };
 let graphRefreshInFlight=false;
 const refreshServerGraph=async()=>{
  if(graphRefreshInFlight)return;
  graphRefreshInFlight=true;
  try{
   // Resolve the active workspace before reading its graph. This avoids
   // racing a workspace switch against a focus/pageshow refresh after restart.
   const list=await loadInvestigationList();
   const requestedInvestigationId=list.active_id||activeInvestigationId||null;
   const loaded=await requestGraph("GET");
   const nextGraph=graphValidate(loaded);
   // A concurrent tab/action may have switched the active workspace while
   // the request was in flight. Never paint that other workspace over this one.
   const latestList=await loadInvestigationList();
   const latestInvestigationId=latestList.active_id||activeInvestigationId||null;
   if(requestedInvestigationId&&latestInvestigationId&&requestedInvestigationId!==latestInvestigationId)return;
   // A transient empty response must not erase a populated graph in the UI.
   if(!nextGraph.nodes.length&&graphData.nodes.length){
    if(status)status.textContent="Сервер вернул пустую карту; текущие данные оставлены на экране без перезаписи.";
    return;
   }
   serverGraph=nextGraph;serverUpdatedAt=loaded.updated_at||null;
   graphData=serverGraph;
   // Refresh is read-only: do not auto-layout or PUT the graph here.
   // Stored coordinates and graph contents must remain untouched.
   graphAutoLayoutSignature=graphData.nodes.map(node=>node.id).sort().join("|");
   if(badge)badge.textContent=serverGraph.nodes.length?"СОХРАНЕНО":"КАРТА ПУСТА";
   graphFitView();graphRender();
  }catch(error){if(status)status.textContent="Не удалось обновить карту связей: "+(error.message||"ошибка");}
  finally{graphRefreshInFlight=false;}
 };
 try{
  const list=await loadInvestigationList();
  if(!list.items.length){
   const created=await requestGraph("POST",{name:"Общая карта связей"},"/investigations");
   await loadInvestigationList();
  }
  const loaded=await requestGraph("GET");
  serverGraph=graphValidate(loaded);serverUpdatedAt=loaded.updated_at||null;graphData=serverGraph;
  if(!serverGraph.nodes.length&&legacy&&legacy.nodes.length){
   const migrated=await requestGraph("PUT",legacy);
   serverGraph=graphValidate(migrated);graphData=serverGraph;serverUpdatedAt=migrated.updated_at||null;
   if(status)status.textContent="Локальные данные перенесены в общую карту связей.";
  }
 }catch(error){if(status)status.textContent="Не удалось загрузить рабочую карту: "+(error.message||"ошибка");}
 const notesInput=document.getElementById("graph-note-input");
 const notesList=document.getElementById("graph-notes-list");
 const notesCount=document.getElementById("graph-notes-count");
 const notesStatus=document.getElementById("graph-notes-status");
 const renderNotes=items=>{
  if(!notesList)return;
  notesList.replaceChildren();
  if(notesCount)notesCount.textContent=(items.length||0)+" заметок";
  if(!items.length){const empty=document.createElement("p");empty.className="graph-notes-empty";empty.textContent="Заметок пока нет.";notesList.append(empty);return;}
  items.forEach(note=>{
   const article=document.createElement("article");article.className="graph-note-item";
   const body=document.createElement("p");body.textContent=note.content;
   const meta=document.createElement("small");meta.textContent=new Date(note.created_at).toLocaleString();
   const remove=document.createElement("button");remove.type="button";remove.textContent="Удалить";
   remove.addEventListener("click",async()=>{
    if(!window.confirm("Удалить эту заметку?"))return;
    try{await requestGraph("DELETE",null,"/investigations/notes/"+encodeURIComponent(note.id)+(activeInvestigationId?"?investigation_id="+encodeURIComponent(activeInvestigationId):""));await loadNotes();}
    catch(error){if(notesStatus)notesStatus.textContent=error.message||"Не удалось удалить заметку.";}
   });
   article.append(body,meta,remove);notesList.append(article);
  });
 };
 const loadNotes=async()=>{
  try{const result=await requestGraph("GET",null,"/investigations/notes"+(activeInvestigationId?"?investigation_id="+encodeURIComponent(activeInvestigationId):""));renderNotes(result.items||[]);}
  catch(error){if(notesStatus)notesStatus.textContent="Не удалось загрузить заметки: "+(error.message||"ошибка");}
 };

 const crossPanel=document.getElementById("graph-cross-investigation-panel");
 const crossToggle=document.getElementById("graph-cross-investigation-toggle");
 const crossList=document.getElementById("graph-cross-investigation-list");
 const crossSummary=document.getElementById("graph-cross-investigation-summary");
 const crossRefresh=document.getElementById("graph-cross-investigation-refresh");
 const graphTypeNames={person:"Человек",domain:"Домен",ip:"IP-адрес",email:"Email",organization:"Организация",phone:"Телефон",account:"Аккаунт"};
 const loadCrossInvestigationMatches=async()=>{
  if(!crossList)return;
  if(crossSummary)crossSummary.textContent="Сравнение сохранённых расследований…";
  if(crossRefresh)crossRefresh.disabled=true;
  try{
   const result=await requestGraph("GET",null,"/graph/cross-investigation?limit=1000");
   crossList.replaceChildren();
   const items=Array.isArray(result.items)?result.items:[];
   if(crossSummary)crossSummary.textContent="Найдено общих сущностей: "+(result.count||0)+" · сравнено расследований: "+(result.investigations_compared||0);
   if(!items.length){const empty=document.createElement("p");empty.className="graph-cross-investigation-empty";empty.textContent="Совпадений пока нет. Одна и та же сущность должна присутствовать минимум в двух расследованиях.";crossList.append(empty);return;}
   items.forEach(item=>{
    const article=document.createElement("article");article.className="graph-cross-investigation-item";
    const heading=document.createElement("div");heading.className="graph-cross-investigation-entity";
    const type=document.createElement("span");type.className="graph-cross-investigation-type";type.textContent=graphTypeNames[item.type]||item.type||"Сущность";
    const label=document.createElement("strong");label.textContent=item.label||"Без названия";
    const count=document.createElement("span");count.className="graph-cross-investigation-count";count.textContent=(item.investigations||[]).length+" расследования";
    heading.append(type,label,count);article.append(heading);
    const cases=document.createElement("div");cases.className="graph-cross-investigation-cases";
    (item.investigations||[]).forEach(entry=>{
     const open=document.createElement("button");open.type="button";open.className="graph-cross-investigation-open";
     open.textContent="Открыть: "+(entry.name||"Расследование");
     open.addEventListener("click",async()=>{
      if(!entry.id)return;
      try{
       await requestGraph("POST",{},"/investigations/"+encodeURIComponent(entry.id)+"/activate");
       await loadInvestigationList();
       const loaded=await requestGraph("GET");serverGraph=graphValidate(loaded);serverUpdatedAt=loaded.updated_at||null;graphData=serverGraph;
       setMode();await loadNotes();
       if(status)status.textContent="Открыто расследование: "+(entry.name||"");
      }catch(error){if(status)status.textContent="Не удалось открыть расследование: "+(error.message||"ошибка");}
     });
     cases.append(open);
    });
    article.append(cases);crossList.append(article);
   });
  }catch(error){
   crossList.replaceChildren();const message=document.createElement("p");message.className="graph-cross-investigation-empty";message.textContent="Не удалось сравнить расследования: "+(error.message||"ошибка");crossList.append(message);
   if(crossSummary)crossSummary.textContent="Ошибка загрузки пересечений.";
  }finally{if(crossRefresh)crossRefresh.disabled=false;}
 };
 crossToggle?.addEventListener("click",async()=>{
  const opening=crossPanel?.hidden!==false;
  if(crossPanel)crossPanel.hidden=!opening;
  crossToggle.setAttribute("aria-expanded",String(opening));
  if(opening)await loadCrossInvestigationMatches();
 });
 crossRefresh?.addEventListener("click",loadCrossInvestigationMatches);
 let noteSaveTimer=null,noteSaveBusy=false,noteDraftVersion=0;
 const saveNote=async()=>{
  const content=String(notesInput?.value||"").trim(),version=noteDraftVersion,investigationId=activeInvestigationId;
  if(!content||noteSaveBusy)return;
  noteSaveBusy=true;if(notesStatus)notesStatus.textContent="Сохранение…";
  try{await requestGraph("POST",{content,investigation_id:investigationId},"/investigations/notes");if(notesStatus)notesStatus.textContent="Сохранено ✓";if(notesInput&&version===noteDraftVersion)notesInput.value="";await loadNotes();await loadInvestigationList();}
  catch(error){if(notesStatus)notesStatus.textContent="Ошибка сохранения: "+(error.message||"повторите ввод");}
  finally{noteSaveBusy=false;if(notesInput&&notesInput.value.trim()&&noteDraftVersion!==version){clearTimeout(noteSaveTimer);noteSaveTimer=setTimeout(saveNote,1000);}}
 };
 notesInput?.addEventListener("input",()=>{noteDraftVersion++;clearTimeout(noteSaveTimer);if(notesStatus)notesStatus.textContent=notesInput.value.trim()?"Черновик · сохранение через 1 сек.":"Ожидание заметки";if(notesInput.value.trim())noteSaveTimer=setTimeout(saveNote,1000);});
 const addNoteButton=document.getElementById("graph-note-add");
 addNoteButton?.addEventListener("click",()=>{clearTimeout(noteSaveTimer);if(!String(notesInput?.value||"").trim()){if(notesStatus)notesStatus.textContent="Введите текст заметки.";notesInput?.focus();return;}saveNote();});
 notesInput?.addEventListener("keydown",event=>{if(event.key==="Enter"&&(event.ctrlKey||event.metaKey)){event.preventDefault();clearTimeout(noteSaveTimer);saveNote();}});
 const autoLayout=()=>{
  const nodes=graphData.nodes,edges=graphData.edges,count=nodes.length;
  if(!count)return;
  const mode=document.getElementById("graph-layout-mode")?.value||"semantic";
  const byId=new Map(nodes.map(node=>[node.id,node]));
  const normalizeAndRender=()=>{
   const minX=Math.min(...nodes.map(node=>node.x)),minY=Math.min(...nodes.map(node=>node.y)),shiftX=180-minX,shiftY=180-minY;
   nodes.forEach(node=>{node.x+=shiftX;node.y+=shiftY;});
   graphLayoutClusters.forEach(cluster=>{cluster.x+=shiftX;cluster.y+=shiftY;});
   const maxX=Math.max(...nodes.map(node=>node.x)),maxY=Math.max(...nodes.map(node=>node.y));
   svg.setAttribute("viewBox","0 0 "+Math.max(760,maxX+180)+" "+Math.max(420,maxY+180));
   graphPan={x:0,y:0};graphScale=1;graphRender();graphFitView();
  };
  const sorted=nodes.slice().sort((a,b)=>a.type.localeCompare(b.type)||a.label.localeCompare(b.label,"ru"));
  if(mode==="semantic"){
   graphLayoutClusters=[];
   const degree=new Map(nodes.map(node=>[node.id,0]));
   edges.forEach(edge=>{if(degree.has(edge.source))degree.set(edge.source,degree.get(edge.source)+1);if(degree.has(edge.target))degree.set(edge.target,degree.get(edge.target)+1);});
   const people=nodes.filter(node=>node.type==="person").sort((a,b)=>(degree.get(b.id)||0)-(degree.get(a.id)||0)||a.label.localeCompare(b.label,"ru"));
   const root=people[0]||nodes.slice().sort((a,b)=>(degree.get(b.id)||0)-(degree.get(a.id)||0))[0];
   const centerX=900,centerY=900;
   root.x=centerX;root.y=centerY;
   const placeRing=(items,radius,startAngle,span)=>{
    if(!items.length)return;
    const spacing=320;
    const capacity=Math.max(1,Math.floor(radius*span/spacing));
    let offset=0,ring=0;
    while(offset<items.length){
     const ringItems=items.slice(offset,offset+capacity),ringRadius=radius+ring*260;
     ringItems.forEach((node,index)=>{
      const angle=ringItems.length===1?startAngle:startAngle-span/2+(span*index/(ringItems.length-1));
      node.x=centerX+Math.cos(angle)*ringRadius;
      node.y=centerY+Math.sin(angle)*ringRadius;
     });
     offset+=ringItems.length;ring++;
    }
   };
   const otherPeople=people.filter(node=>node.id!==root.id);
   const peopleRadius=Math.max(420,otherPeople.length*320/(Math.PI*2));
   otherPeople.forEach((node,index)=>{
    const angle=-Math.PI/2+(Math.PI*2*index/Math.max(1,otherPeople.length));
    node.x=centerX+Math.cos(angle)*peopleRadius;
    node.y=centerY+Math.sin(angle)*peopleRadius;
   });
   const sectors={phone:-Math.PI/2,account:-Math.PI/4,domain:0,email:Math.PI/4,ip:Math.PI/2,organization:3*Math.PI/4,location:Math.PI,other:-3*Math.PI/4};
   const groups=new Map();
   nodes.filter(node=>node.id!==root.id&&node.type!=="person").forEach(node=>{
    const key=Object.prototype.hasOwnProperty.call(sectors,node.type)?node.type:"other";
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key).push(node);
   });
   ["phone","account","domain","email","ip","organization","location","other"].forEach((type,index)=>{
    const items=(groups.get(type)||[]).sort((a,b)=>a.label.localeCompare(b.label,"ru"));
    if(items.length)placeRing(items,Math.max(650,peopleRadius+330)+index*30,sectors[type],Math.PI/3);
   });
   normalizeAndRender();return;
  }
  if(mode.startsWith("group-")){
   const grouping=mode.slice(6),buckets=new Map();
   graphLayoutClusters=[];
   if(grouping==="component"){
    const adjacency=new Map(nodes.map(node=>[node.id,new Set()]));
    edges.forEach(edge=>{if(adjacency.has(edge.source)&&adjacency.has(edge.target)){adjacency.get(edge.source).add(edge.target);adjacency.get(edge.target).add(edge.source);}});
    const visited=new Set();let component=0;
    nodes.forEach(node=>{if(visited.has(node.id))return;const key="Компонент "+(++component),queue=[node.id];visited.add(node.id);while(queue.length){const id=queue.shift();if(!buckets.has(key))buckets.set(key,[]);const item=byId.get(id);if(item)buckets.get(key).push(item);(adjacency.get(id)||[]).forEach(nextId=>{if(!visited.has(nextId)){visited.add(nextId);queue.push(nextId);}});}});
   }else{
    nodes.forEach(node=>{
     const provenance=node.provenance&&typeof node.provenance==="object"?node.provenance:{};
     const raw=grouping==="type"?GRAPH_TYPE_LABELS[node.type]:[provenance.source,provenance.tool_id].filter(value=>String(value||"").trim()).join(" · ");
     const key=String(raw||"Не указано").trim().slice(0,120)||"Не указано";
     if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push(node);
    });
   }
   const groups=[...buckets.entries()].sort((a,b)=>b[1].length-a[1].length||a[0].localeCompare(b[0],"ru"));
   const columns=Math.max(1,Math.ceil(Math.sqrt(groups.length)));
   groups.forEach(([key,items],groupIndex)=>{
    const centerX=240+(groupIndex%columns)*640,centerY=220+Math.floor(groupIndex/columns)*640;
    const radius=Math.max(70,Math.min(230,items.length*22));
    graphLayoutClusters.push({label:key,ids:items.map(item=>item.id),x:centerX-radius-32,y:centerY-radius-48});
    items.slice().sort((a,b)=>a.label.localeCompare(b.label,"ru")).forEach((node,index)=>{
     const angle=2*Math.PI*index/Math.max(1,items.length)-Math.PI/2;
     node.x=centerX+(items.length===1?0:Math.cos(angle)*radius);
     node.y=centerY+(items.length===1?0:Math.sin(angle)*radius);
    });
   });
   normalizeAndRender();return;
  }
  graphLayoutClusters=[];
  if(mode==="grid"){
   const columns=Math.ceil(Math.sqrt(count));
   const linkDistance=320;
   sorted.forEach((node,index)=>{node.x=180+(index%columns)*(linkDistance+50);node.y=180+Math.floor(index/columns)*linkDistance;});
   normalizeAndRender();return;
  }
  if(mode==="circular"){
   const radius=Math.max(340,count*38);
   sorted.forEach((node,index)=>{const angle=2*Math.PI*index/count-Math.PI/2;node.x=radius+Math.cos(angle)*radius;node.y=radius+Math.sin(angle)*radius;});
   normalizeAndRender();return;
  }
  if(mode==="organic"&&count<=240){
   const radius=Math.max(250,count*20);
   sorted.forEach((node,index)=>{const angle=2*Math.PI*index/count;node.x=radius+Math.cos(angle)*radius;node.y=radius+Math.sin(angle)*radius;});
   const links=edges.map(edge=>[byId.get(edge.source),byId.get(edge.target)]).filter(pair=>pair[0]&&pair[1]);
   const ideal=245;
   for(let iteration=0;iteration<65;iteration++){
    const fx=new Float64Array(count),fy=new Float64Array(count);
    for(let i=0;i<count;i++)for(let k=i+1;k<count;k++){
     const dx=nodes[i].x-nodes[k].x,dy=nodes[i].y-nodes[k].y,d2=dx*dx+dy*dy+1;
     const force=Math.min(28,11000/d2),distance=Math.sqrt(d2),ux=dx/distance,uy=dy/distance;
     fx[i]+=ux*force;fy[i]+=uy*force;fx[k]-=ux*force;fy[k]-=uy*force;
    }
    links.forEach(([left,right])=>{
     const dx=right.x-left.x,dy=right.y-left.y,distance=Math.sqrt(dx*dx+dy*dy)||1;
     const force=(distance-ideal)*.012,ux=dx/distance,uy=dy/distance;
     const li=nodes.indexOf(left),ri=nodes.indexOf(right);
     fx[li]+=ux*force;fy[li]+=uy*force;fx[ri]-=ux*force;fy[ri]-=uy*force;
    });
    const cooling=1-iteration/90;
    nodes.forEach((node,index)=>{node.x+=Math.max(-9,Math.min(9,fx[index]*cooling));node.y+=Math.max(-9,Math.min(9,fy[index]*cooling));});
   }
   normalizeAndRender();return;
  }
  const adjacency=new Map(nodes.map(node=>[node.id,new Set()]));
  edges.forEach(edge=>{
   if(!adjacency.has(edge.source)||!adjacency.has(edge.target))return;
   adjacency.get(edge.source).add(edge.target);
   adjacency.get(edge.target).add(edge.source);
  });
  const unseen=new Set(nodes.map(node=>node.id)),components=[];
  while(unseen.size){
   const seed=unseen.values().next().value,queue=[seed],ids=[];
   unseen.delete(seed);
   while(queue.length){
    const id=queue.shift();ids.push(id);
    adjacency.get(id).forEach(next=>{if(unseen.has(next)){unseen.delete(next);queue.push(next);}});
   }
   components.push(ids);
  }
  components.sort((a,b)=>b.length-a.length);
  const gap=440,componentColumns=Math.max(1,Math.ceil(Math.sqrt(components.length)));
  let cursorX=0,cursorY=0,rowHeight=0;
  components.forEach((ids,componentIndex)=>{
   const root=ids.slice().sort((a,b)=>adjacency.get(b).size-adjacency.get(a).size)[0];
   const levels=new Map([[root,0]]),queue=[root];
   for(let q=0;q<queue.length;q++){
    const id=queue[q];
    adjacency.get(id).forEach(next=>{if(!levels.has(next)){levels.set(next,levels.get(id)+1);queue.push(next);}});
   }
   const groups=new Map();
   ids.forEach(id=>{const level=levels.get(id)||0;if(!groups.has(level))groups.set(level,[]);groups.get(level).push(id);});
   const maxLevel=Math.max(...groups.keys());
   const radiusByLevel=new Map();
   let maxRadius=0;
   for(let level=1;level<=maxLevel;level++){
    const members=groups.get(level)||[];
    const required=Math.ceil(members.length*320/(Math.PI*2));
    const radius=Math.max(maxRadius+320,required,320);
    radiusByLevel.set(level,radius);maxRadius=radius;
   }
   const componentWidth=Math.max(420,maxRadius*2+300),componentHeight=Math.max(420,maxRadius*2+300);
   const col=componentIndex%componentColumns,row=Math.floor(componentIndex/componentColumns);
   const centerX=col*(Math.max(900,componentWidth)+gap)+componentWidth/2;
   const centerY=row*(Math.max(900,componentHeight)+gap)+componentHeight/2;
   const rootNode=byId.get(root);rootNode.x=centerX;rootNode.y=centerY;
   for(let level=1;level<=maxLevel;level++){
    const members=groups.get(level)||[],radius=radiusByLevel.get(level)||190;
    members.sort((a,b)=>byId.get(a).type.localeCompare(byId.get(b).type)||byId.get(a).label.localeCompare(byId.get(b).label,"ru"));
    members.forEach((id,index)=>{
     const angle=(Math.PI*2*index/Math.max(1,members.length))-Math.PI/2;
     const node=byId.get(id);
     node.x=centerX+Math.cos(angle)*radius;
     node.y=centerY+Math.sin(angle)*radius;
    });
   }
  });
  normalizeAndRender();
 };
 const layoutSelect=document.getElementById("graph-layout-mode");
 if(layoutSelect){
  const storedLayout=GRAPH_EMBED_MODE?localStorage.getItem(GRAPH_EMBED_LAYOUT_KEY):null;
  if(storedLayout&&[...layoutSelect.options].some(option=>option.value===storedLayout))layoutSelect.value=storedLayout;
  window.graphApplyCompanyLayout=(mode)=>{
   const next=String(mode||"");
   if(![...layoutSelect.options].some(option=>option.value===next))return;
   layoutSelect.value=next;
   autoLayout();
   graphRender();
   requestAnimationFrame(()=>{graphFitView();graphRender();});
  };
  layoutSelect.addEventListener("change",()=>{
   if(GRAPH_EMBED_MODE)localStorage.setItem(GRAPH_EMBED_LAYOUT_KEY,layoutSelect.value);
   autoLayout();
  });
 }
 const persistCurrent=async()=>{
  if(GRAPH_EMBED_MODE){localStorage.setItem(GRAPH_EMBED_LAYOUT_KEY,document.getElementById("graph-layout-mode")?.value||"semantic");return;}
  if(graphReplayOriginal)throw new Error("Нельзя сохранять исторический снимок. Сначала вернитесь к текущему графу.");
  const saved=await requestGraph("PUT",graphData);
  serverGraph=graphValidate(saved);serverUpdatedAt=saved.updated_at||null;
  if(badge)badge.textContent="СОХРАНЕНО";
  await loadInvestigationList();
 };
 window.graphAutoLayoutNow=async()=>{autoLayout();await persistCurrent();};

 datasetSelect?.addEventListener("change",async()=>{
  const target=datasetSelect.value;if(!target||target===activeInvestigationId)return;
  try{
   await requestGraph("POST",{},"/investigations/"+encodeURIComponent(target)+"/activate");
   await loadInvestigationList();
   const loaded=await requestGraph("GET");serverGraph=graphValidate(loaded);serverUpdatedAt=loaded.updated_at||null;graphData=serverGraph;
   setMode();await loadNotes();if(status)status.textContent="Открыто расследование: "+(investigationItems.find(item=>item.id===target)?.name||"");
  }catch(error){if(status)status.textContent="Не удалось открыть расследование: "+(error.message||"ошибка");await loadInvestigationList();}
 });
 investigationNew?.addEventListener("click",async()=>{
  const name=window.prompt("Название нового расследования:");if(name===null)return;
  try{
   await requestGraph("POST",{name},"/investigations");await loadInvestigationList();
   const loaded=await requestGraph("GET");serverGraph=graphValidate(loaded);serverUpdatedAt=loaded.updated_at||null;graphData=serverGraph;
   setMode();await loadNotes();if(status)status.textContent="Создано новое пустое расследование.";
  }catch(error){if(status)status.textContent="Не удалось создать расследование: "+(error.message||"ошибка");}
 });
 investigationRename?.addEventListener("click",async()=>{
  const current=investigationItems.find(item=>item.id===activeInvestigationId);if(!current)return;
  const name=window.prompt("Новое название расследования:",current.name);if(name===null)return;
  try{
   await requestGraph("PATCH",{name},"/investigations/"+encodeURIComponent(activeInvestigationId));
   await loadInvestigationList();if(status)status.textContent="Название расследования сохранено.";
  }catch(error){if(status)status.textContent="Не удалось переименовать: "+(error.message||"ошибка");}
 });
 investigationDelete?.addEventListener("click",async()=>{
  const current=investigationItems.find(item=>item.id===activeInvestigationId);if(!current)return;
  if(!window.confirm("Удалить расследование «"+current.name+"» целиком? Это действие нельзя отменить."))return;
  try{
   await requestGraph("DELETE",null,"/investigations/"+encodeURIComponent(activeInvestigationId));
   await loadInvestigationList();const loaded=await requestGraph("GET");
   serverGraph=graphValidate(loaded);serverUpdatedAt=loaded.updated_at||null;graphData=serverGraph;setMode();await loadNotes();
   if(status)status.textContent="Расследование удалено. Открыто следующее.";
  }catch(error){if(status)status.textContent="Не удалось удалить расследование: "+(error.message||"ошибка");}
 });
 document.getElementById("graph-save-investigation")?.addEventListener("click",async()=>{
  try{await persistCurrent();if(status)status.textContent="Расследование сохранено в SQLite.";}
  catch(error){if(status)status.textContent="Не удалось сохранить расследование: "+(error.message||"ошибка");}
 });
 if(!GRAPH_EMBED_MODE){
  window.addEventListener("focus",refreshServerGraph);
  window.addEventListener("pageshow",refreshServerGraph);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)refreshServerGraph();});
 }
 const toggleGraphType=type=>{const control=document.querySelector('[data-graph-filter="'+type+'"]');if(!control)return;const active=control.getAttribute("aria-pressed")==="true";control.setAttribute("aria-pressed",String(!active));const segment=document.querySelector('[data-graph-type="'+type+'"]');if(segment)segment.setAttribute("aria-pressed",String(!active));graphRender();};
 document.querySelectorAll("[data-graph-filter]").forEach(control=>control.addEventListener("click",()=>toggleGraphType(control.dataset.graphFilter)));
 document.querySelectorAll("[data-graph-type]").forEach(segment=>{segment.addEventListener("click",()=>toggleGraphType(segment.dataset.graphType));segment.addEventListener("keydown",event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();toggleGraphType(segment.dataset.graphType);}});});
 const bottomToggle=document.getElementById("graph-workspace-bottom-toggle"),bottomPanel=document.getElementById("graph-workspace-bottom");
 bottomToggle?.addEventListener("click",()=>{const expanded=bottomToggle.getAttribute("aria-expanded")==="true";bottomToggle.setAttribute("aria-expanded",String(!expanded));if(bottomPanel)bottomPanel.hidden=expanded;bottomToggle.textContent=expanded?"Развернуть аналитику и заметки ▴":"Свернуть аналитику и заметки ▾";});

 document.getElementById("graph-auto-layout")?.addEventListener("click",async()=>{
  if(!graphData.nodes.length){if(status)status.textContent="В графе пока нет узлов для расположения.";return;}
  autoLayout();
  try{
   if(GRAPH_EMBED_MODE){localStorage.setItem(GRAPH_EMBED_LAYOUT_KEY,document.getElementById("graph-layout-mode")?.value||"semantic");if(status)status.textContent="Раскладка досье сохранена.";}
   else{await persistCurrent();if(status)status.textContent="Расположение узлов обновлено и сохранено.";}
  }catch(error){if(status)status.textContent="Не удалось сохранить расположение: "+(error.message||"ошибка");}
 });
 document.getElementById("graph-drawer-close")?.addEventListener("click",()=>{const drawer=document.getElementById("graph-node-details");if(drawer){drawer.hidden=true;drawer.setAttribute("aria-hidden","true");}graphSelected=null;graphSelectedIds.clear();graphRender();});
 document.getElementById("graph-search-input")?.addEventListener("input",event=>{
  const query=event.target.value.trim().toLocaleLowerCase("ru"),list=document.getElementById("graph-search-options");
  if(list){list.replaceChildren();graphData.nodes.filter(node=>node.label.toLocaleLowerCase("ru").includes(query)).slice(0,40).forEach(node=>{const option=document.createElement("option");option.value=node.label;list.append(option);});}
  if(query.length<2)return;
  const matches=graphData.nodes.filter(node=>(node.label+" "+node.type+" "+node.id).toLocaleLowerCase("ru").includes(query));
  if(!matches.length){const summary=document.getElementById("graph-summary");if(summary)summary.textContent="Совпадений не найдено";return;}
  const node=matches[0],filter=document.querySelector('[data-graph-filter="'+node.type+'"]');if(filter&&filter.getAttribute("aria-pressed")!=="true")filter.setAttribute("aria-pressed","true");
  graphSelectedIds=new Set([node.id]);graphSelect(node.id);graphRender();graphFocusNodeSmooth(node.id);
  const summary=document.getElementById("graph-summary");if(summary)summary.textContent="Найдено: "+node.label+(matches.length>1?" · совпадений: "+matches.length:"");
 });
 document.getElementById("graph-search-clear")?.addEventListener("click",()=>{const input=document.getElementById("graph-search-input");if(input)input.value="";const list=document.getElementById("graph-search-options");if(list)list.replaceChildren();graphSelected=null;graphSelectedIds.clear();graphRender();const drawer=document.getElementById("graph-node-details");if(drawer)drawer.hidden=true;});
 document.getElementById("graph-add-node")?.addEventListener("click",async()=>{
  const type=window.prompt("Тип узла: person, domain, ip, email, organization или phone","domain");if(type===null)return;
  const normalized=type.trim().toLowerCase();if(!GRAPH_TYPES.includes(normalized)){if(status)status.textContent="Неизвестный тип узла.";return;}
  const label=window.prompt(normalized==="person"?"Введите ФИО или часть имени для поиска в базе людей:":"Значение нового узла:");if(label===null||!label.trim())return;
  let personRecord=null;
  if(normalized==="person"){
   try{const response=await fetch("/api/people?q="+encodeURIComponent(label.trim())+"&limit=10",{headers:{Accept:"application/json"}});const data=await response.json();if(!response.ok)throw new Error(data.error||"Не удалось обратиться к базе людей.");const matches=Array.isArray(data.items)?data.items:Array.isArray(data.people)?data.people:[];if(matches.length){const choice=matches.length>1?window.prompt("Найдено профилей:\n"+matches.map((item,index)=>(index+1)+". "+(item.full_name||item.name||"Без имени")+" · ID "+item.id).join("\n")+"\nВведите номер профиля:", "1"):"1";if(choice===null)return;personRecord=matches[Number(choice)-1]||null;}}
   catch(error){if(status)status.textContent="Поиск в базе людей недоступен: "+(error.message||"ошибка");return;}
  }
  const anchor=graphData.nodes.find(node=>node.id===graphSelected)||graphData.nodes[0];
  const id=personRecord?"people-db-"+personRecord.id:"manual-"+Date.now().toString(36)+"-"+Math.random().toString(36).slice(2,7);
  const existing=graphData.nodes.find(node=>node.id===id);if(existing){graphSelectedIds=new Set([id]);graphSelect(id);graphFocusNodeSmooth(id);if(status)status.textContent="Этот профиль уже присутствует на карте.";return;}
  const node={id,type:normalized,label:personRecord?(personRecord.full_name||personRecord.name||label.trim()):label.trim(),details:personRecord?["Профиль People Database #"+personRecord.id,personRecord.phone?"Телефон: "+personRecord.phone:"",personRecord.country?"Страна: "+personRecord.country:"",personRecord.operator?"Оператор: "+personRecord.operator:""].filter(Boolean).join("\n"):"Добавлен вручную в карту связей.",x:anchor?anchor.x+250:380,y:anchor?anchor.y+160:260,provenance:{source:personRecord?"People Database":"Ручное добавление",evidence:personRecord?"Импортирован существующий профиль из локальной базы людей.":"Узел добавлен вручную.",person_id:personRecord?personRecord.id:undefined,observed_at:new Date().toISOString()}};
  try{const saved=await requestGraph("PUT",{nodes:[...graphData.nodes,node],edges:graphData.edges});graphData=graphValidate(saved);graphSelectedIds=new Set([id]);graphSelect(id);graphFocusNodeSmooth(id);if(status)status.textContent="Узел добавлен в общую карту.";}catch(error){if(status)status.textContent="Не удалось добавить узел: "+(error.message||"ошибка");}
 });
 document.getElementById("graph-find-path")?.addEventListener("click",()=>{
  const selected=[...graphSelectedIds].filter(id=>graphData.nodes.some(node=>node.id===id));
  if(selected.length<2){if(status)status.textContent="Выберите два узла: щёлкните по первому, затем Shift + щелчок по второму.";return;}
  const start=selected[0],finish=selected[1],visibleIds=new Set(graphVisibleNodes().map(node=>node.id));
  const adjacency=new Map([...visibleIds].map(id=>[id,[]]));
  graphData.edges.forEach((edge,index)=>{
   if(!visibleIds.has(edge.source)||!visibleIds.has(edge.target))return;
   adjacency.get(edge.source).push({id:edge.target,key:JSON.stringify([edge.source,edge.target,String(edge.label||"").toLocaleLowerCase("ru")])});
   if(edge.directed===false)adjacency.get(edge.target).push({id:edge.source,key:JSON.stringify([edge.source,edge.target,String(edge.label||"").toLocaleLowerCase("ru")])});
  });
  if(!adjacency.has(start)||!adjacency.has(finish)){if(status)status.textContent="Один из выбранных узлов скрыт текущими фильтрами.";return;}
  const queue=[start],previous=new Map([[start,null]]);
  for(let cursor=0;cursor<queue.length&&!previous.has(finish);cursor++){
   const current=queue[cursor];
   (adjacency.get(current)||[]).forEach(next=>{if(!previous.has(next.id)){previous.set(next.id,{id:current,key:next.key});queue.push(next.id);}});
  }
  if(!previous.has(finish)){graphPathNodeIds.clear();graphPathEdgeIds.clear();graphRender();if(status)status.textContent="Между выбранными объектами нет пути в текущем графе (с учётом фильтров).";return;}
  graphPathNodeIds=new Set([finish]);graphPathEdgeIds.clear();
  let cursor=finish;
  while(cursor!==start){const step=previous.get(cursor);if(!step)break;graphPathEdgeIds.add(step.key);graphPathNodeIds.add(step.id);cursor=step.id;}
  graphRender();graphFocusNodeSmooth(start);
  if(status)status.textContent="Найден кратчайший путь: "+graphPathNodeIds.size+" узлов, "+graphPathEdgeIds.size+" связей.";
 });
 document.getElementById("graph-clear-path")?.addEventListener("click",()=>{
  graphPathNodeIds.clear();graphPathEdgeIds.clear();graphRender();
  if(status)status.textContent="Подсветка пути сброшена.";
 });
 document.getElementById("graph-link-nodes")?.addEventListener("click",async()=>{
  const ids=[...graphSelectedIds].filter(id=>graphData.nodes.some(node=>node.id===id));if(ids.length<2)return;
  const label=window.prompt("Тип направленной связи: от первого выбранного объекта к остальным.","ссылается на");if(label===null||!label.trim())return;
  const additions=ids.slice(1).map(target=>({source:ids[0],target,label:label.trim().slice(0,100),provenance:{source:"Ручная связь",observed_at:new Date().toISOString()}}));
  try{const saved=await requestGraph("POST",{nodes:[],edges:additions},"/graph/merge");graphData=graphValidate(saved);graphRender();graphSelect(ids[0]);if(status)status.textContent="Добавлено связей: "+additions.length;}catch(error){if(status)status.textContent="Не удалось создать связь: "+(error.message||"ошибка");}
 });
 const conflictButton=document.getElementById("graph-check-conflicts");
 const conflictPanel=document.getElementById("graph-conflict-summary");
 const runConflictCheck=()=>{
  graphConflictNodeIds=new Set();graphConflictEdgeKeys=new Set();
  const issues=[],nodeById=new Map(graphData.nodes.map(node=>[node.id,node]));
  const adjacency=new Map(graphData.nodes.map(node=>[node.id,new Set()]));
  graphData.edges.forEach(edge=>{if(adjacency.has(edge.source)&&adjacency.has(edge.target)){adjacency.get(edge.source).add(edge.target);adjacency.get(edge.target).add(edge.source);}});
  const components=new Map();let componentNo=0;
  graphData.nodes.forEach(node=>{if(components.has(node.id))return;componentNo++;const queue=[node.id];components.set(node.id,componentNo);while(queue.length){const id=queue.shift();(adjacency.get(id)||[]).forEach(next=>{if(!components.has(next)){components.set(next,componentNo);queue.push(next);}});}});
  const isAlias=edge=>/псевдоним|alias/i.test([edge.label,...(Array.isArray(edge.tags)?edge.tags:[])].join(" "));
  const mark=(nodeIds,edges,title,description)=>{
   nodeIds.forEach(id=>graphConflictNodeIds.add(id));
   edges.forEach(edge=>graphConflictEdgeKeys.add(JSON.stringify([edge.source,edge.target])));
   issues.push({title,description,nodeId:nodeIds[0]});
  };
  graphData.nodes.filter(node=>node.type==="phone"||node.type==="account").forEach(attribute=>{
   const links=graphData.edges.filter(edge=>(edge.source===attribute.id||edge.target===attribute.id)&&!isAlias(edge));
   const people=[...new Set(links.map(edge=>nodeById.get(edge.source===attribute.id?edge.target:edge.source)).filter(node=>node&&node.type==="person").map(node=>node.id))];
   if(people.length>1)mark([attribute.id,...people],links.filter(edge=>people.includes(edge.source)||people.includes(edge.target)),"Конфликт владельцев атрибута",attribute.label+" связан с "+people.length+" разными людьми.");
  });
  const people=graphData.nodes.filter(node=>node.type==="person");
  const normalize=value=>String(value||"").toLocaleLowerCase("ru").replace(/ё/g,"е").replace(/[^a-zа-я0-9]+/gi," ").trim();
  const tokens=value=>new Set(normalize(value).split(/\s+/).filter(token=>token.length>2));
  const aliases=id=>graphData.edges.filter(edge=>(edge.source===id||edge.target===id)&&isAlias(edge)).map(edge=>{const other=nodeById.get(edge.source===id?edge.target:edge.source);return normalize(other?.label||"");}).filter(Boolean);
  for(let i=0;i<people.length;i++)for(let j=i+1;j<people.length;j++){
   const left=people[i],right=people[j],a=tokens(left.label),b=tokens(right.label);
   const partial=[...a].filter(token=>b.has(token)).length>=2;
   const sharedAlias=aliases(left.id).some(alias=>aliases(right.id).includes(alias))&&components.get(left.id)!==components.get(right.id);
   if(partial||sharedAlias){
    const related=graphData.edges.filter(edge=>[left.id,right.id].includes(edge.source)||[left.id,right.id].includes(edge.target));
    mark([left.id,right.id],related,partial?"Возможный дубликат ФИО":"Одинаковый псевдоним в разных компонентах",left.label+" / "+right.label);
   }
  }
  graphData.nodes.forEach(node=>{
   const p=node.provenance&&typeof node.provenance==="object"?node.provenance:{};
   const status=String(node.status||node.verification_status||p.status||p.verification_status||"").toLocaleLowerCase("ru");
   const unverified=/провер|вериф|неподтверж|сомн|pending|unverified|review|required/.test(status);
   const missingSource=!String(p.source||node.source||"").trim();
   if(unverified||missingSource){
    const related=graphData.edges.filter(edge=>edge.source===node.id||edge.target===node.id);
    mark([node.id],related,unverified?"Требуется верификация":"Не указан источник",node.label+(unverified?" · статус: "+status:""));
   }
  });
  graphRender();
  if(conflictPanel){
   conflictPanel.replaceChildren();conflictPanel.hidden=false;
   const heading=document.createElement("div");heading.className="graph-conflict-heading";
   const title=document.createElement("strong");title.textContent="Результаты проверки";
   const count=document.createElement("span");count.textContent=issues.length+" замеч.";
   const close=document.createElement("button");close.type="button";close.textContent="×";close.setAttribute("aria-label","Закрыть результаты");
   close.addEventListener("click",()=>{conflictPanel.hidden=true;graphConflictNodeIds.clear();graphConflictEdgeKeys.clear();graphRender();});
   heading.append(title,count,close);conflictPanel.append(heading);
   if(!issues.length){const empty=document.createElement("p");empty.textContent="Расхождений по заданным правилам не обнаружено.";conflictPanel.append(empty);}
   issues.forEach(issue=>{
    const item=document.createElement("button");item.type="button";item.className="graph-conflict-item";item.textContent=issue.title+" — "+issue.description;
    item.addEventListener("click",()=>{
     const node=nodeById.get(issue.nodeId);if(!node)return;
     graphSelect(issue.nodeId);
     const svg=document.getElementById("investigation-graph"),rect=svg&&svg.getBoundingClientRect();
     if(svg&&rect){const width=Math.max(320,rect.width||760),height=Math.max(220,rect.height||320);graphScale=1.15;graphPan={x:width/2-node.x*graphScale,y:height/2-node.y*graphScale};graphApplyTransform();}
     graphRender();
    });
    conflictPanel.append(item);
   });
  }
  const status=document.getElementById("graph-summary");if(status)status.textContent="Проверка завершена · замечаний: "+issues.length;
 };
 conflictButton?.addEventListener("click",runConflictCheck);
 const downloadGraph=(blob,name)=>{const url=URL.createObjectURL(blob),link=document.createElement("a");link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 document.getElementById("graph-export-json")?.addEventListener("click",()=>downloadGraph(new Blob([JSON.stringify(graphData,null,2)],{type:"application/json"}),"relationship-graph.json"));
 document.getElementById("graph-export-graphml")?.addEventListener("click",()=>{
  const xml=value=>String(value??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&apos;");
  const nodes=graphData.nodes.map(node=>{
   const p=node.provenance||{};
   return '<node id="'+xml(node.id)+'"><data key="label">'+xml(node.label)+'</data><data key="type">'+xml(node.type)+'</data><data key="details">'+xml(node.details||"")+'</data><data key="node_source">'+xml(p.source||"")+'</data><data key="node_tool_id">'+xml(p.tool_id||"")+'</data><data key="node_confidence">'+xml(typeof p.confidence==="number"?p.confidence:"")+'</data><data key="node_evidence">'+xml(p.evidence||"")+'</data></node>';
  }).join("");
  const edges=graphData.edges.map((edge,index)=>{
   const p=edge.provenance||{};
   return '<edge id="e'+index+'" source="'+xml(edge.source)+'" target="'+xml(edge.target)+'"><data key="label">'+xml(edge.label||"")+'</data><data key="edge_source">'+xml(p.source||"")+'</data><data key="edge_tool_id">'+xml(p.tool_id||"")+'</data><data key="edge_confidence">'+xml(typeof p.confidence==="number"?p.confidence:"")+'</data><data key="edge_evidence">'+xml(p.evidence||"")+'</data></edge>';
  }).join("");
  const graphml='<?xml version="1.0" encoding="UTF-8"?>'+
   '<graphml xmlns="http://graphml.graphdrawing.org/xmlns" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://graphml.graphdrawing.org/xmlns http://graphml.graphdrawing.org/xmlns/1.0/graphml.xsd">'+
   '<key id="label" for="all" attr.name="label" attr.type="string"/><key id="type" for="node" attr.name="type" attr.type="string"/><key id="details" for="node" attr.name="details" attr.type="string"/>'+
   '<key id="node_source" for="node" attr.name="source" attr.type="string"/><key id="node_tool_id" for="node" attr.name="tool_id" attr.type="string"/><key id="node_confidence" for="node" attr.name="confidence" attr.type="string"/><key id="node_evidence" for="node" attr.name="evidence" attr.type="string"/>'+
   '<key id="edge_source" for="edge" attr.name="source" attr.type="string"/><key id="edge_tool_id" for="edge" attr.name="tool_id" attr.type="string"/><key id="edge_confidence" for="edge" attr.name="confidence" attr.type="string"/><key id="edge_evidence" for="edge" attr.name="evidence" attr.type="string"/>'+
   '<graph id="OSINT-Panel" edgedefault="directed">'+nodes+edges+'</graph></graphml>';
  downloadGraph(new Blob([graphml],{type:"application/graphml+xml;charset=utf-8"}),"osint-graph-gephi.graphml");
  const status=document.getElementById("graph-summary");if(status)status.textContent="Граф экспортирован в GraphML для Gephi.";
 });
 document.getElementById("graph-export-svg")?.addEventListener("click",()=>{const clone=document.getElementById("investigation-graph").cloneNode(true);clone.setAttribute("xmlns","http://www.w3.org/2000/svg");clone.setAttribute("width","1600");clone.setAttribute("height","900");downloadGraph(new Blob([new XMLSerializer().serializeToString(clone)],{type:"image/svg+xml"}),"relationship-graph.svg");});
 document.getElementById("graph-export-png")?.addEventListener("click",()=>{const svg=document.getElementById("investigation-graph"),clone=svg.cloneNode(true);clone.setAttribute("xmlns","http://www.w3.org/2000/svg");clone.setAttribute("width","1600");clone.setAttribute("height","900");const source=new XMLSerializer().serializeToString(clone),url=URL.createObjectURL(new Blob([source],{type:"image/svg+xml"})),image=new Image();image.onload=()=>{const canvas=document.createElement("canvas");canvas.width=1600;canvas.height=900;const context=canvas.getContext("2d");context.fillStyle="#07101e";context.fillRect(0,0,1600,900);context.drawImage(image,0,0,1600,900);canvas.toBlob(blob=>{if(blob)downloadGraph(blob,"relationship-graph.png");URL.revokeObjectURL(url);},"image/png");};image.onerror=()=>{URL.revokeObjectURL(url);if(status)status.textContent="Не удалось подготовить PNG.";};image.src=url;});
 document.getElementById("graph-zoom-in")?.addEventListener("click",()=>{graphScale=Math.min(2.5,graphScale*1.2);graphApplyTransform();});
 document.getElementById("graph-zoom-out")?.addEventListener("click",()=>{graphScale=Math.max(.035,graphScale/1.2);graphApplyTransform();});
 document.getElementById("graph-zoom-reset")?.addEventListener("click",graphResetView);
 document.getElementById("graph-fit")?.addEventListener("click",graphFitView);
 const graphPanel=document.getElementById("investigation-graph-panel");
 const fullButton=document.getElementById("graph-fullscreen");
 const setGraphFullscreenState=active=>{
  if(!graphPanel)return;
  graphPanel.classList.toggle("graph-fullscreen",active);
  document.body.classList.toggle("graph-fullscreen-active",active);
  if(fullButton){fullButton.textContent=active?"Свернуть":"На весь экран";fullButton.setAttribute("aria-pressed",String(active));}
  requestAnimationFrame(()=>{graphFitView();graphRender();});
 };
 const toggleFullscreen=async()=>{
  if(!graphPanel)return;
  const active=graphPanel.classList.contains("graph-fullscreen")||document.fullscreenElement===graphPanel;
  if(active){
   if(document.fullscreenElement===graphPanel&&document.exitFullscreen){try{await document.exitFullscreen();}catch(error){}}
   setGraphFullscreenState(false);
   return;
  }
  setGraphFullscreenState(true);
  if(graphPanel.requestFullscreen){
   try{await graphPanel.requestFullscreen();}catch(error){/* CSS fullscreen fallback remains active */}
  }
 };
 fullButton?.addEventListener("click",toggleFullscreen);
 document.addEventListener("fullscreenchange",()=>{
  if(document.fullscreenElement===graphPanel)setGraphFullscreenState(true);
  else if(!document.fullscreenElement&&graphPanel?.classList.contains("graph-fullscreen"))setGraphFullscreenState(false);
 });
 document.addEventListener("keydown",event=>{if(event.key==="Escape"&&graphPanel?.classList.contains("graph-fullscreen")&&document.fullscreenElement!==graphPanel)setGraphFullscreenState(false);});
 window.addEventListener("resize",()=>{if(graphPanel?.classList.contains("graph-fullscreen"))requestAnimationFrame(()=>{graphFitView();graphRender();});});
 svg.addEventListener("click",event=>{
  const blank=event.target===svg||event.target.id==="graph-viewport"||event.target.id==="graph-edges";
  if(!blank)return;
  const drawer=document.getElementById("graph-node-details");
  if(drawer){drawer.hidden=true;drawer.setAttribute("aria-hidden","true");}
  graphSelected=null;graphSelectedIds.clear();
  const linkButton=document.getElementById("graph-link-nodes");if(linkButton)linkButton.disabled=true;
  graphRender();
 });
 svg.addEventListener("wheel",event=>{
  event.preventDefault();
  const point=graphPointerPosition(svg,event),factor=event.deltaY<0?1.1:.9,nextScale=Math.max(.035,Math.min(2.5,graphScale*factor));
  graphPan={x:point.x-(point.x-graphPan.x)*(nextScale/graphScale),y:point.y-(point.y-graphPan.y)*(nextScale/graphScale)};
  graphScale=nextScale;graphApplyTransform();
 },{passive:false});
 const graphTouchPoints=new Map();
 svg.addEventListener("pointerdown",event=>{
  if(event.pointerType!=="touch")return;
  graphTouchPoints.set(event.pointerId,{x:event.clientX,y:event.clientY});
  if(graphTouchPoints.size>=2){
   event.preventDefault();event.stopPropagation();
   const points=[...graphTouchPoints.values()],centerClient={x:(points[0].x+points[1].x)/2,y:(points[0].y+points[1].y)/2};
   const center=graphPointerPosition(svg,{clientX:centerClient.x,clientY:centerClient.y});
   const distance=Math.max(1,Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y));
   graphDrag={kind:"pinch",startDistance:distance,startScale:graphScale,startPan:{...graphPan},startCenter:center,center};
   try{svg.setPointerCapture(event.pointerId);}catch(error){}
  }
 },{capture:true});
 svg.addEventListener("pointerdown",event=>{
  if(event.button!==0||event.pointerType==="touch"&&graphTouchPoints.size>=2)return;
  if(event.target===svg||event.target.id==="graph-viewport"||event.target.id==="graph-edges"){
   event.preventDefault();const point=graphPointerPosition(svg,event);
   graphDrag={kind:"pan",x:point.x,y:point.y,moved:false};
   svg.setPointerCapture(event.pointerId);
  }
 });
 svg.addEventListener("pointermove",event=>{
  if(event.pointerType==="touch"&&graphTouchPoints.has(event.pointerId))graphTouchPoints.set(event.pointerId,{x:event.clientX,y:event.clientY});
  if(!graphDrag)return;
  if(graphDrag.kind==="pinch"){
   const points=[...graphTouchPoints.values()];
   if(points.length<2)return;
   const centerClient={x:(points[0].x+points[1].x)/2,y:(points[0].y+points[1].y)/2};
   const center=graphPointerPosition(svg,{clientX:centerClient.x,clientY:centerClient.y});
   const distance=Math.max(1,Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y));
   const nextScale=Math.max(.035,Math.min(2.5,graphDrag.startScale*distance/graphDrag.startDistance));
   graphScale=nextScale;
   graphPan={x:center.x-(graphDrag.startCenter.x-graphDrag.startPan.x)*(nextScale/graphDrag.startScale),y:center.y-(graphDrag.startCenter.y-graphDrag.startPan.y)*(nextScale/graphDrag.startScale)};
   graphApplyTransform();return;
  }
  const point=graphPointerPosition(svg,event),dx=point.x-graphDrag.x,dy=point.y-graphDrag.y;
  graphDrag.x=point.x;graphDrag.y=point.y;
  if(Math.abs(dx)+Math.abs(dy)>.5)graphDrag.moved=true;
  if(graphDrag.kind==="pan"){graphPan.x+=dx;graphPan.y+=dy;graphApplyTransform();}
  else{
   (graphDrag.positions||[]).forEach(position=>{
    const node=graphData.nodes.find(item=>item.id===position.id);
    if(node){node.x=Math.max(-100000,Math.min(100000,node.x+dx/graphScale));node.y=Math.max(-100000,Math.min(100000,node.y+dy/graphScale));}
   });
   graphRender();
  }
 });
 const stop=async event=>{
  if(event?.pointerType==="touch")graphTouchPoints.delete(event.pointerId);
  const wasNodeDrag=graphDrag?.kind==="node"&&graphDrag?.moved;
  graphDrag=null;
  if(wasNodeDrag){try{await persistCurrent();if(status)status.textContent="Положение объектов сохранено.";}catch(error){if(status)status.textContent="Не удалось сохранить расположение узлов: "+(error.message||"ошибка");}}
 };
 svg.addEventListener("pointerup",stop);svg.addEventListener("pointercancel",stop);svg.addEventListener("lostpointercapture",event=>{if(event.pointerType==="touch")graphTouchPoints.delete(event.pointerId);graphDrag=null;});
 document.addEventListener("graph:delete-node",async event=>{
  const id=event.detail?.id,node=graphData.nodes.find(item=>item.id===id);
  if(!node)return;
  if(!window.confirm("Удалить объект «"+node.label+"» и все его связи?"))return;
  const next={nodes:graphData.nodes.filter(item=>item.id!==id),edges:graphData.edges.filter(edge=>edge.source!==id&&edge.target!==id)};
  try{
   const saved=await requestGraph("PUT",next);
   serverGraph=graphValidate(saved);serverUpdatedAt=saved.updated_at||null;graphData=serverGraph;
   graphSelected=null;graphSelectedIds.clear();graphPathNodeIds.clear();graphPathEdgeIds.clear();
   const panel=document.getElementById("graph-node-details");
   if(panel)panel.innerHTML='<span class="graph-detail-type">ОБЪЕКТ НЕ ВЫБРАН</span><strong>Выберите узел на карте</strong><p>Здесь появятся тип сущности, описание и связанные объекты.</p>';
   graphRender();if(status)status.textContent="Объект и его связи удалены из общей карты.";
  }catch(error){if(status)status.textContent="Не удалось удалить объект: "+(error.message||"ошибка");}
 });
 document.getElementById("graph-import-button")?.addEventListener("click",async()=>{
  try{
   const parsed=graphValidate(JSON.parse(input?.value||""));
   const saved=await requestGraph("PUT",parsed);
   serverGraph=graphValidate(saved);serverUpdatedAt=saved.updated_at||null;
   setMode();
   if(status)status.textContent="Импортировано в постоянное хранилище: "+parsed.nodes.length+" узлов, "+parsed.edges.length+" связей.";
  }catch(error){if(status)status.textContent="Ошибка: "+(error.message||"неверный JSON");}
 });
 document.getElementById("graph-export-button")?.addEventListener("click",()=>{
  const data=graphData;
  const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});const url=URL.createObjectURL(blob);const link=document.createElement("a");link.href=url;link.download="osint-relationship-graph.json";link.click();URL.revokeObjectURL(url);if(status)status.textContent="JSON подготовлен для экспорта.";
 });
 document.getElementById("graph-clear-button")?.addEventListener("click",async()=>{

  try{
   const cleared=await requestGraph("DELETE");
   serverGraph=graphValidate(cleared);serverUpdatedAt=null;localStorage.removeItem(GRAPH_STORAGE_KEY);
   graphData=serverGraph;setMode();if(status)status.textContent="Общая карта связей очищена.";
  }catch(error){if(status)status.textContent="Не удалось очистить граф: "+(error.message||"ошибка");}
 });

 setMode();
 await loadNotes();
}

async function init(){
 if(GRAPH_EMBED_MODE){
  await graphWire();
  if(window.parent!==window)window.parent.postMessage({type:"osint-panel:graph-embed-ready"},window.location.origin);
  return;
 }
 // Keep the header and updater usable if a catalogue endpoint is temporarily unavailable.
 wireHeader();
 wireUpdater();
 wireGitHubPush();
 document.getElementById("hub-search")?.addEventListener("input",renderHubCards);
 document.getElementById("saved-materials-search")?.addEventListener("input",renderSavedMaterials);
 wireFilters();
 wireActivity();
 wireShowAllTools();
 wireSavedMaterials();
 wireCaseProjects();
 await graphWire();
 const [toolsResult,navigationResult]=await Promise.allSettled([loadTools(),loadNavigation()]);
 const toolsAvailable=toolsResult.status==="fulfilled"&&Array.isArray(toolsResult.value);
 loadedTools=toolsAvailable?toolsResult.value:[];
 loadedNavigation=navigationResult.status==="fulfilled"&&Array.isArray(navigationResult.value)?navigationResult.value:[];
 applyNavigationModules(loadedNavigation);
 renderNav(loadedTools);
 renderHubCards();
 renderFavoritesPanel();
 document.getElementById("project-info-open")?.addEventListener("click",()=>{const modal=document.getElementById("project-info-modal");if(modal)modal.hidden=false;});
 document.querySelectorAll("[data-project-close]").forEach(button=>button.addEventListener("click",()=>{const modal=document.getElementById("project-info-modal");if(modal)modal.hidden=true;}));
 document.addEventListener("keydown",event=>{if(event.key==="Escape"){const modal=document.getElementById("project-info-modal");if(modal)modal.hidden=true;}});
 updateHubStatus(loadedTools,toolsAvailable);
 document.getElementById("system-health-refresh")?.addEventListener("click",loadSystemHealth);
 await loadSystemHealth();
 window.setInterval(loadSystemHealth,60000);
 if(!toolsAvailable)showInitNotice("Не удалось загрузить данные сервера. Локальный каталог остаётся доступен; проверьте подключение и попробуйте обновить страницу.");
}
init().catch(error=>showInitNotice("Ошибка главной страницы: "+(error?.message||"неизвестная ошибка")));
