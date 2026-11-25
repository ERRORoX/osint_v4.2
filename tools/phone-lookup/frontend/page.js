(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const form=$("phone-form"),input=$("phone-input"),submit=$("phone-submit"),status=$("phone-status");
  const copy=$("phone-copy"),exportBtn=$("phone-export"),addPersonBtn=$("phone-add-person"),empty=$("phone-empty"),result=$("phone-result");
  if(!form||!input||!submit||!status)return;
  let requestId=0,lastReport=null,sessionHistory=[];
  const setStatus=(message,state="idle")=>{status.textContent=message;status.dataset.state=state;};
  const normalizePhoneInput=raw=>String(raw||"").replace(/^\s*\+/,"").trim();
  const callingCodes=[
    ["992","Таджикистан"],["998","Узбекистан"],["996","Кыргызстан"],["995","Грузия"],["994","Азербайджан"],["993","Туркменистан"],
    ["7","Россия"],["1","США / Канада"],["44","Великобритания"],["49","Германия"],["33","Франция"],["39","Италия"],["34","Испания"],
    ["90","Турция"],["971","ОАЭ"],["966","Саудовская Аравия"],["91","Индия"],["92","Пакистан"],["86","Китай"],["81","Япония"],["82","Южная Корея"],
    ["61","Австралия"],["64","Новая Зеландия"],["380","Украина"],["375","Беларусь"],["373","Молдова"],["40","Румыния"],["48","Польша"],
    ["31","Нидерланды"],["32","Бельгия"],["41","Швейцария"],["43","Австрия"],["46","Швеция"],["47","Норвегия"],["45","Дания"],
    ["351","Португалия"],["30","Греция"],["972","Израиль"],["20","Египет"],["27","ЮАР"],["55","Бразилия"],["52","Мексика"]
  ];
  const updatePhoneStatus=()=>{
    const raw=normalizePhoneInput(input.value);
    if(raw!==input.value)input.value=raw;
    const digits=raw.replace(/\D/g,"");
    const match=callingCodes.slice().sort((a,b)=>b[0].length-a[0].length).find(([code])=>digits.startsWith(code));
    if(match){setStatus("Готово к анализу • Код страны: "+match[1]+" (+"+match[0]+")","success");return;}
    setStatus(digits?"Определите международный код страны…":"Ожидание номера...","idle");
  };
  input.addEventListener("input",updatePhoneStatus);
  input.addEventListener("paste",()=>requestAnimationFrame(updatePhoneStatus));
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",updatePhoneStatus,{once:true});else updatePhoneStatus();
  const value=(id,text)=>{const el=$(id);if(el)el.textContent=text==null||text===""?"—":String(text);};
  const flagFor=region=>{if(!region||region.length!==2||region==="001")return "🌐";return String.fromCodePoint(...region.toUpperCase().split("").map(c=>127397+c.charCodeAt(0)));};
  const showDetails=metadata=>{
    const host=$("ph-details");host.replaceChildren();
    const rows=[
      ["Международный формат",metadata.international],
      ["Национальный формат",metadata.national],
      ["Страна",metadata.country_name],
      ["Описание региона",metadata.geographic_description],
      ["Часовые пояса",(metadata.time_zones||[]).join(", ")],
      ["Расширение",metadata.extension],
      ["Значащая часть номера",metadata.national_significant_number],
      ["Код типа номера",metadata.number_type_code&&metadata.number_type_code!=="UNKNOWN"?metadata.number_type_code:"Не определен"],
      ["Причина проверки",metadata.possible_reason],
      ["Статус плана нумерации",metadata.is_valid?"Номер соответствует известному диапазону":"Не подтверждён"],
      ["Источник данных","Локальная база libphonenumber"]
    ];
    rows.forEach(([label,val])=>{if(val===undefined||val===null||val===""||(Array.isArray(val)&&!val.length))return;const row=document.createElement("div"),name=document.createElement("span"),data=document.createElement("strong");row.className="ph-detail";name.textContent=label;data.textContent=Array.isArray(val)?val.join(", "):String(val);row.append(name,data);host.append(row);});
  };
  const render=report=>{
    const m=report.metadata||{};empty.style.display="none";result.classList.add("is-visible");
    value("ph-e164",m.e164);value("ph-country",m.country_name||m.region_name||m.region);value("ph-code","+"+m.country_calling_code);
    value("ph-type",m.number_type);value("ph-region",m.region);value("ph-carrier",m.carrier);
    $("ph-flag").textContent=flagFor(m.region);value("ph-valid",m.valid?"✓ Номер соответствует плану нумерации":"⚠ Не подтверждён");
    showDetails(m);
  };
  const peopleMatchSection=(()=>{
    const section=document.createElement("section");
    section.id="ph-people-matches";
    section.setAttribute("aria-live","polite");
    section.style.cssText="margin-top:18px;padding:16px;border:1px solid var(--ph-line);border-radius:12px;background:rgba(255,255,255,.02)";
    const heading=document.createElement("h3");
    heading.textContent="Совпадения в базе людей";
    heading.style.cssText="margin:0 0 8px;font-size:15px";
    const message=document.createElement("p");
    message.id="ph-people-match-status";
    message.style.cssText="margin:0;color:var(--ph-muted,#9aafc4);font-size:13px";
    const list=document.createElement("div");
    list.id="ph-people-match-list";
    list.style.cssText="display:grid;gap:8px;margin-top:10px";
    section.append(heading,message,list);
    const raw=$("ph-raw");
    if(raw&&raw.parentNode)raw.parentNode.insertBefore(section,raw);
    return {section,message,list};
  })();
  const normalizePhoneDigits=value=>String(value||"").replace(/\\D/g,"");
  const lookupSavedPeopleByPhone=async phone=>{
    const digits=normalizePhoneDigits(phone);
    peopleMatchSection.list.replaceChildren();
    if(digits.length<7){peopleMatchSection.message.textContent="Недостаточно цифр для поиска в базе людей.";return;}
    peopleMatchSection.message.textContent="Ищем точные совпадения среди сохранённых профилей…";
    try{
      const response=await fetch("/api/people?q="+encodeURIComponent(digits.slice(-7))+"&limit=100",{headers:{Accept:"application/json"},cache:"no-store"});
      const data=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(data.error||"Не удалось выполнить поиск по базе людей.");
      const candidates=Array.isArray(data.items)?data.items:[];
      const details=await Promise.all(candidates.map(async candidate=>{
        const item=await fetch("/api/people/"+encodeURIComponent(candidate.id),{headers:{Accept:"application/json"},cache:"no-store"});
        if(!item.ok)return null;
        return item.json();
      }));
      const matches=details.filter(person=>{
        if(!person||!person.id)return false;
        const values=[
          person.phone,
          ...(Array.isArray(person.phone_numbers)?person.phone_numbers.map(item=>typeof item==="string"?item:item?.phone):[]),
          ...(Array.isArray(person.extra_phones)?person.extra_phones.map(item=>item?.phone):[]),
          ...(Array.isArray(person.identifiers)?person.identifiers.filter(item=>item?.kind==="phone").map(item=>item.value):[])
        ];
        return values.some(value=>normalizePhoneDigits(value)===digits);
      });
      if(!matches.length){
        peopleMatchSection.message.textContent="Точных совпадений в текущей базе людей не найдено. Внешний поиск владельца номера не выполняется.";
        return;
      }
      peopleMatchSection.message.textContent="Найдено точных совпадений: "+matches.length+". Откройте нужную карточку для просмотра данных.";
      matches.forEach(person=>{
        const link=document.createElement("a");
        link.href="/modules/people-database/profile/?id="+encodeURIComponent(person.id);
        link.textContent=person.full_name||("Профиль #"+person.id);
        link.target="_blank";
        link.rel="noopener noreferrer";
        link.style.cssText="display:block;padding:10px 12px;border:1px solid var(--ph-line);border-radius:9px;color:var(--ph-accent,#62b9f4);text-decoration:none;font-weight:600";
        const detail=document.createElement("small");
        detail.textContent="Профиль #"+person.id+" · "+(person.phone||"номер указан в дополнительных данных");
        detail.style.cssText="display:block;margin-top:3px;color:var(--ph-muted,#9aafc4);font-weight:400";
        link.append(detail);
        peopleMatchSection.list.append(link);
      });
    }catch(error){
      peopleMatchSection.message.textContent="Поиск по локальной базе временно недоступен: "+error.message;
    }
  };
  const persistGraph=async metadata=>{
    const phone=metadata.e164||metadata.international||"";
    const idHash=Array.from(phone.toLowerCase()).reduce((hash,char)=>Math.imul(hash^char.charCodeAt(0),16777619)>>>0,2166136261);
    const details=[
      "Источник: Phone Number Intelligence / libphonenumber",
      "Страна: "+(metadata.country_name||metadata.region||"—"),
      "Регион: "+(metadata.region||"—"),
      "Тип: "+(metadata.number_type||"—"),
      "Оператор исходного диапазона: "+(metadata.carrier||"—"),
      "Код вызова: +"+(metadata.country_calling_code||"—"),
      "Часовые пояса: "+((metadata.time_zones||[]).join(", ")||"—"),
      "Владелец и местоположение абонента не определяются."
    ].join("\n");
    const response=await fetch("/api/graph/merge",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({nodes:[{id:"phone:"+idHash.toString(16),type:"phone",label:String(phone).slice(0,180),details}],edges:[]})});
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.error||"Не удалось сохранить телефонный узел.");
  };
  const renderHistory=()=>{
    const host=$("phone-history");host.replaceChildren();
    if(!sessionHistory.length){const emptyNode=document.createElement("div");emptyNode.className="ph-empty";emptyNode.style.padding="12px";emptyNode.textContent="В этой сессии проверок пока нет.";host.append(emptyNode);return;}
    sessionHistory.slice().reverse().forEach(item=>{const row=document.createElement("div"),btn=document.createElement("button"),time=document.createElement("small");row.className="ph-history-item";btn.type="button";btn.textContent=item.number;btn.addEventListener("click",()=>{input.value=normalizePhoneInput(item.input);updatePhoneStatus();render(item.report);lastReport=item.report;copy.disabled=false;exportBtn.disabled=false;if(addPersonBtn)addPersonBtn.disabled=false;lookupSavedPeopleByPhone(item.report.metadata?.e164||item.input);setStatus("Результат восстановлен из истории текущей сессии","success");});time.textContent=item.time;row.append(btn,time);host.append(row);});
  };
  const sfState=$("phone-sf-state"),sfTime=$("phone-sf-time"),sfCount=$("phone-sf-count"),sfNote=$("phone-sf-note"),sfEvents=$("phone-sf-events"),sfStop=$("phone-sf-stop"),sfProgress=$("phone-sf-progress");
  const sfProfile=$("phone-sf-profile"),sfProfileHelp=$("phone-sf-profile-help");
  const sfProfileDescriptions={
    passive:"Passive: использует внешние источники и не выполняет активное сканирование самой цели. Рекомендуемый стартовый режим для номера.",
    footprint:"Footprint: изучает цифровой след и связанные ресурсы. Многие модули ориентированы на домены и IP, поэтому для номера результаты ограничены.",
    investigate:"Investigate: добавляет проверки репутации и угроз. Применимость к телефонным номерам зависит от поддержки конкретными модулями.",
    all:"All: запускает все доступные модули. Это дольше и может включать активные проверки; больше результатов для номера не гарантирует."
  };
  sfProfile?.addEventListener("change",()=>{if(sfProfileHelp)sfProfileHelp.textContent=sfProfileDescriptions[sfProfile.value]||sfProfileDescriptions.passive;});
  let sfScanId=null,sfPollTimer=null,sfClockTimer=null,sfStartedAt=0,sfEventTotal=0;
  const sfLabels={queued:"В очереди",running:"SpiderFoot сканирует номер",stopping:"Остановка сканирования…",completed:"Сканирование завершено",failed:"Ошибка сканирования",cancelled:"Сканирование остановлено"};
  const formatElapsed=seconds=>{const s=Math.max(0,Math.floor(seconds));return String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0");};
  const sfStatus=(message,error=false)=>{sfState.textContent=message;sfState.style.color=error?"#ff9aa8":"#a9bfd3";};
  const sfApi=async(path,options={})=>{const response=await fetch("/api/spiderfoot"+path,{cache:"no-store",headers:{"Accept":"application/json",...(options.body?{"Content-Type":"application/json"}:{})},...options});const data=await response.json().catch(()=>({}));if(!response.ok||data.success===false)throw new Error(data.error||("HTTP "+response.status));return data;};
  const renderSfEvents=events=>{
    sfEvents.replaceChildren();
    if(!events.length){const row=document.createElement("tr"),cell=document.createElement("td");cell.colSpan=3;cell.textContent="События пока не получены. SpiderFoot продолжает проверку.";row.append(cell);sfEvents.append(row);return;}
    events.forEach(item=>{const row=document.createElement("tr");[item.type,typeof item.data==="string"?item.data:JSON.stringify(item.data??""),[item.source,item.module].filter(Boolean).join(" · ")||"—"].forEach(value=>{const cell=document.createElement("td");cell.textContent=String(value??"—");row.append(cell);});sfEvents.append(row);});
  };
  const renderSfScan=scan=>{
    const events=scan.events||[];sfEventTotal=scan.event_count??events.length;
    sfCount.textContent="Найдено событий: "+sfEventTotal;
    sfProgress.style.width=scan.status==="completed"?"100%":["queued","running","stopping"].includes(scan.status)?"35%":"0%";
    sfStatus((sfLabels[scan.status]||scan.status)+(scan.error?" · "+scan.error:""),scan.status==="failed");
    sfStop.disabled=!["queued","running","stopping"].includes(scan.status);
    submit.disabled=!sfStop.disabled;
    renderSfEvents(events);
    if(!sfStop.disabled){sfNote.textContent="Сканирование выполняется. События обновляются автоматически; точный процент завершения SpiderFoot не предоставляет.";}
    else if(scan.status==="completed"){sfNote.textContent="Проверка завершена. Собрано "+sfEventTotal+" событий. Совпадения требуют ручной оценки и не доказывают принадлежность номера человеку.";sfProgress.style.width="100%";}
    else if(scan.status==="failed"){sfNote.textContent="SpiderFoot не смог завершить проверку. Технический анализ номера сохранён отдельно.";}
    else if(scan.status==="cancelled"){sfNote.textContent="Сканирование остановлено. Уже полученные события сохранены на экране.";}
    if(sfStop.disabled){if(sfPollTimer){clearInterval(sfPollTimer);sfPollTimer=null;}if(sfClockTimer){clearInterval(sfClockTimer);sfClockTimer=null;}}
  };
  const pollSpiderFoot=async()=>{
    if(!sfScanId)return;
    try{const data=await sfApi("/scans/"+encodeURIComponent(sfScanId)+"?offset=0&limit=250");renderSfScan(data.scan);}
    catch(error){sfStatus("Ошибка обновления: "+error.message,true);sfNote.textContent="Не удалось получить новые события. Попробуйте обновить страницу позже.";}
  };
  const startSpiderFoot=async metadata=>{
    if(sfPollTimer){clearInterval(sfPollTimer);sfPollTimer=null;}if(sfClockTimer){clearInterval(sfClockTimer);sfClockTimer=null;}
    sfScanId=null;sfStartedAt=Date.now();sfEventTotal=0;sfCount.textContent="Найдено событий: 0";sfTime.textContent="Время: 00:00";sfProgress.style.width="0%";renderSfEvents([]);sfStop.disabled=true;sfStatus("Подготовка SpiderFoot…");sfNote.textContent="Проверяется готовность движка и запускается пассивный профиль.";
    sfClockTimer=setInterval(()=>{sfTime.textContent="Время: "+formatElapsed((Date.now()-sfStartedAt)/1000);},1000);
    try{
      const data=await sfApi("/scans",{method:"POST",body:JSON.stringify({target:metadata.e164||metadata.international,profile:sfProfile?.value||"passive",timeout:3600,max_threads:3})});
      sfScanId=data.scan.id;renderSfScan(data.scan);await pollSpiderFoot();
      if(!sfStop.disabled)sfPollTimer=setInterval(pollSpiderFoot,2500);
    }catch(error){sfStatus("Не удалось запустить SpiderFoot: "+error.message,true);sfNote.textContent="Локальный анализ номера выполнен. Проверьте установку SpiderFoot и его зависимости.";sfStop.disabled=true;if(sfClockTimer){clearInterval(sfClockTimer);sfClockTimer=null;}}
  };
  sfStop?.addEventListener("click",async()=>{if(!sfScanId)return;sfStop.disabled=true;sfStatus("Отправка команды остановки…");try{await sfApi("/scans/"+encodeURIComponent(sfScanId)+"/stop",{method:"POST"});await pollSpiderFoot();}catch(error){sfStatus("Не удалось остановить: "+error.message,true);sfStop.disabled=false;}});
  form.addEventListener("submit",async event=>{
    event.preventDefault();updatePhoneStatus();const phone="+"+normalizePhoneInput(input.value);
    if(!/^\+[0-9().\s-]{6,30}$/.test(phone)){setStatus("Введите номер в международном формате, начиная с +.","error");input.focus();return;}
    const current=++requestId;submit.disabled=true;copy.disabled=true;exportBtn.disabled=true;if(addPersonBtn)addPersonBtn.disabled=true;lastReport=null;
    setStatus("Шаг 1/2 · анализ номера и технических метаданных…","loading");empty.style.display="block";result.classList.remove("is-visible");
    try{
      const response=await fetch("/api/tools/phone-lookup/run",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({phone})});
      const data=await response.json().catch(()=>({}));
      if(!response.ok||!data.success)throw new Error(data.error||"Не удалось проверить номер.");
      if(current!==requestId)return;
      lastReport={metadata:data.metadata||{},output:data.output||"",input:phone};
      render(lastReport);copy.disabled=false;exportBtn.disabled=false;if(addPersonBtn)addPersonBtn.disabled=false;
      await lookupSavedPeopleByPhone(lastReport.metadata.e164||phone);
      sessionHistory=sessionHistory.filter(item=>item.number!==lastReport.metadata.e164);
      sessionHistory.push({number:lastReport.metadata.e164||phone,input:phone,report:lastReport,time:new Date().toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"})});
      renderHistory();setStatus("Шаг 1/2 завершён · технические сведения получены · запуск SpiderFoot…","loading");
      try{await persistGraph(lastReport.metadata);}catch(error){setStatus("Технический анализ завершён; не удалось обновить граф: "+error.message,"error");}
      await startSpiderFoot(lastReport.metadata);
      if(current===requestId)setStatus("Технический анализ завершён · подробный статус SpiderFoot показан ниже","success");
    }catch(error){if(current!==requestId)return;setStatus(error.message||"Ошибка проверки.","error");empty.style.display="block";empty.textContent=error.message||"Проверка не выполнена.";}
    finally{if(current===requestId)submit.disabled=!!sfScanId&&!sfStop.disabled;}
  });
  copy?.addEventListener("click",async()=>{if(!lastReport)return;const m=lastReport.metadata;const text=lastReport.output||JSON.stringify(m,null,2);try{await navigator.clipboard.writeText(text);copy.textContent="Скопировано";setTimeout(()=>copy.textContent="Копировать",1400);}catch(_){setStatus("Копирование недоступно в этом браузере.","error");}});
  exportBtn?.addEventListener("click",()=>{if(!lastReport)return;const blob=new Blob([JSON.stringify({tool:"Phone Intelligence",created_at:new Date().toISOString(),...lastReport},null,2)],{type:"application/json"});const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="phone-intelligence-"+(lastReport.metadata.e164||"report").replace(/[^+0-9a-z-]/gi,"")+".json";document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);});
  document.querySelectorAll("[data-example]").forEach(btn=>btn.addEventListener("click",()=>{input.value=normalizePhoneInput(btn.dataset.example);updatePhoneStatus();input.focus();}));
  $("phone-clear")?.addEventListener("click",()=>{requestId++;input.value="";updatePhoneStatus();lastReport=null;copy.disabled=true;exportBtn.disabled=true;if(addPersonBtn)addPersonBtn.disabled=true;submit.disabled=false;result.classList.remove("is-visible");empty.style.display="block";empty.textContent="После анализа здесь появятся доступные характеристики номера.";setStatus("Форма очищена");input.focus();});
  $("phone-history-clear")?.addEventListener("click",()=>{sessionHistory=[];renderHistory();setStatus("История текущей сессии очищена");});

  const helpModal=$("phone-help-modal"),personModal=$("phone-person-modal");
  $("phone-help")?.addEventListener("click",()=>{if(helpModal)helpModal.hidden=false;});
  helpModal?.querySelectorAll("[data-help-close]").forEach(button=>button.addEventListener("click",()=>helpModal.hidden=true));
  $("phone-add-person")?.addEventListener("click",()=>{if(!lastReport)return;const m=lastReport.metadata||{};$("ph-person-number").textContent=m.e164||m.international||lastReport.input;$("ph-person-name").value="";$("ph-person-query").value="";$("ph-person-matches").textContent="Введите запрос для поиска профиля.";$("ph-person-status").textContent="";personModal.hidden=false;});
  personModal?.querySelectorAll("[data-person-close]").forEach(button=>button.addEventListener("click",()=>personModal.hidden=true));
  $("ph-person-create")?.addEventListener("click",async()=>{const m=lastReport?.metadata||{},name=$("ph-person-name").value.trim(),phone=m.e164||m.international||lastReport?.input;if(name.length<2){$("ph-person-status").textContent="Введите ФИО или имя не короче двух символов.";return;}const button=$("ph-person-create");button.disabled=true;$("ph-person-status").textContent="Создаём профиль…";try{const payload={full_name:name,phone,country:m.country_name||m.region_name||m.region||"",operator:m.carrier||"",identifiers:[{kind:"phone",value:phone,confidence:"unverified"}],notes:"Номер добавлен из Phone Intelligence. Технические сведения не подтверждают владельца номера."};const response=await fetch("/api/people",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify(payload)});const data=await response.json().catch(()=>({}));if(!response.ok||!data.success)throw new Error(data.error||"Не удалось создать профиль.");$("ph-person-status").textContent="Профиль создан. Номер сохранён в базе людей.";}catch(error){$("ph-person-status").textContent=error.message;}finally{button.disabled=false;}});
  let peopleSearchTimer=0;
  $("ph-person-query")?.addEventListener("input",event=>{clearTimeout(peopleSearchTimer);const query=event.target.value.trim(),host=$("ph-person-matches");if(query.length<2){host.textContent="Введите не менее двух символов.";return;}peopleSearchTimer=setTimeout(async()=>{host.textContent="Поиск профилей…";try{const response=await fetch("/api/people?q="+encodeURIComponent(query)+"&limit=12",{headers:{Accept:"application/json"}});const data=await response.json();if(!response.ok)throw new Error(data.error||"Поиск недоступен.");host.replaceChildren();(data.items||[]).forEach(person=>{const button=document.createElement("button"),small=document.createElement("small");button.type="button";button.textContent=person.full_name||("Профиль #"+person.id);small.textContent="ID #"+person.id;button.append(small);button.addEventListener("click",async()=>{host.querySelectorAll("button").forEach(b=>b.disabled=true);$("ph-person-status").textContent="Прикрепляем номер…";try{const phone=lastReport?.metadata?.e164||lastReport?.metadata?.international||lastReport?.input;const saved=await fetch("/api/people/"+person.id+"/phones",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({phone,label:"Phone Intelligence"})});const result=await saved.json().catch(()=>({}));if(!saved.ok||!result.success)throw new Error(result.error||"Не удалось прикрепить номер.");$("ph-person-status").textContent="Номер прикреплён к профилю "+(person.full_name||("#"+person.id))+".";}catch(error){$("ph-person-status").textContent=error.message;}finally{host.querySelectorAll("button").forEach(b=>b.disabled=false);}});host.append(button);});if(!host.children.length)host.textContent="Профили не найдены.";}catch(error){host.textContent=error.message;}},250);});
  document.addEventListener("keydown",event=>{if(event.key==="Escape"){if(helpModal)helpModal.hidden=true;if(personModal)personModal.hidden=true;}});

})();