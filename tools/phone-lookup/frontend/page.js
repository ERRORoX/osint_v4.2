(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const form=$("phone-form"),input=$("phone-input"),submit=$("phone-submit"),status=$("phone-status");
  const copy=$("phone-copy"),exportBtn=$("phone-export"),addPersonBtn=$("phone-add-person"),empty=$("phone-empty"),result=$("phone-result");
  if(!form||!input||!submit||!status)return;
  let requestId=0,lastReport=null,sessionHistory=[],peopleLookupId=0,phoneInfogaRequested=false;
  const setStatus=(message,state="idle")=>{status.textContent=message;status.dataset.state=state;};
  const fetchWithTimeout=async(url,options={},timeoutMs=15000)=>{
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),timeoutMs);
    try{
      return await fetch(url,{...options,signal:controller.signal});
    }catch(error){
      if(error&&error.name==="AbortError")throw new Error("Превышено время ожидания ответа сервера. Повторите попытку.");
      throw error;
    }finally{
      clearTimeout(timeout);
    }
  };
  const normalizePhoneInput=raw=>String(raw||"").replace(/^\s*\+/,"").trim();
  const updatePhoneStatus=()=>{
    const raw=normalizePhoneInput(input.value);
    if(raw!==input.value)input.value=raw;
    const digits=raw.replace(/\\D/g,"");
    if(!digits){setStatus("Ожидание номера · введите код страны и номер абонента.","idle");return;}
    if(digits.length<=3){setStatus("Международный код введён или начинается ввод номера. Добавьте полный номер абонента.","idle");return;}
    setStatus("Номер введён · страна и соответствие плану нумерации определяются после анализа.","idle");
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
  const updatePublicSearchLinks=phone=>{
    const raw=String(phone||"").trim();
    const query=raw?encodeURIComponent('"'+raw+'"'):"";
    const targets={
      google:"https://www.google.com/search?q=",
      bing:"https://www.bing.com/search?q=",
      duckduckgo:"https://duckduckgo.com/?q=",
      yandex:"https://yandex.com/search/?text="
    };
    document.querySelectorAll("[data-phone-search]").forEach(link=>{
      const engine=link.getAttribute("data-phone-search");
      if(targets[engine])link.href=targets[engine]+query;
    });
  };
  const renderPhoneInfoga=report=>{
    const data=report?.phoneinfoga||{};
    const host=$("ph-phoneinfoga-result"),output=$("ph-phoneinfoga-output");
    if(host)host.textContent="PhoneInfoga: "+(data.message||"Сканирование не запрашивалось.");
    if(output){
      const text=String(data.output||"").trim();
      output.textContent=text;
      output.hidden=!text;
    }
  };
  const render=report=>{
    const m=report.metadata||{};empty.style.display="none";result.classList.add("is-visible");
    value("ph-e164",m.e164);value("ph-country",m.country_name||m.region_name||m.region);value("ph-code","+"+m.country_calling_code);
    value("ph-type",m.number_type);value("ph-region",m.region);value("ph-carrier",m.carrier);
    $("ph-flag").textContent=flagFor(m.region);value("ph-valid",m.valid?"✓ Номер соответствует плану нумерации":"⚠ Не подтверждён");
    showDetails(m);
    updatePublicSearchLinks(m.e164||report.input||"");
    renderPhoneInfoga(report);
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
    const details=$("ph-details");
    if(details&&details.parentNode)details.insertAdjacentElement("afterend",section);
    return {section,message,list};
  })();
  const normalizePhoneDigits=value=>String(value||"").replace(/\D/g,"");
  const lookupSavedPeopleByPhone=async (phone,expectedRequestId=requestId)=>{
    const lookupId=++peopleLookupId;
    const digits=normalizePhoneDigits(phone);
    peopleMatchSection.list.replaceChildren();
    if(digits.length<7){peopleMatchSection.message.textContent="Недостаточно цифр для поиска в базе людей.";return {ok:false};}
    peopleMatchSection.message.textContent="Ищем точные совпадения среди сохранённых профилей…";
    try{
      const response=await fetchWithTimeout("/api/people/by-phone?scope=all&phone="+encodeURIComponent(phone),{headers:{Accept:"application/json"},cache:"no-store"},12000);
      const data=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(data.error||"Не удалось выполнить поиск по базе людей.");
      if(expectedRequestId!==requestId||lookupId!==peopleLookupId)return {ok:false,stale:true};
      const matches=Array.isArray(data.items)?data.items:[];
      // People Database is global. Do not filter matches by a legacy investigation_id:
      // profiles without that metadata must still be represented in the graph.
      const graphMatches=matches;
      if(!matches.length){
        peopleMatchSection.message.textContent="Точных совпадений в текущей базе людей не найдено. Внешний поиск владельца номера не выполняется.";
        return {ok:true,count:0,matches:[]};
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
        detail.textContent="Профиль #"+person.id+" · "+(person.investigation_name||"Расследование")+" · Совпавший номер: "+(person.matched_phone||person.phone||"—");
        detail.style.cssText="display:block;margin-top:3px;color:var(--ph-muted,#9aafc4);font-weight:400";
        link.append(detail);
        peopleMatchSection.list.append(link);
      });
      return {ok:true,count:matches.length,matches,graphMatches};
    }catch(error){
      if(expectedRequestId!==requestId||lookupId!==peopleLookupId)return {ok:false,stale:true};
      peopleMatchSection.message.textContent="Поиск по локальной базе временно недоступен: "+error.message;
      return {ok:false,error:error.message};
    }
  };
  const persistGraph=async (metadata,peopleMatches=[])=>{
    const phone=metadata.e164||metadata.international||"";
    const idHash=Array.from(phone.toLowerCase()).reduce((hash,char)=>Math.imul(hash^char.charCodeAt(0),16777619)>>>0,2166136261);
    const details=[
      "Источник: Phone / libphonenumber",
      "Международный формат: "+(metadata.international||metadata.e164||"—"),
      "Национальный формат: "+(metadata.national||"—"),
      "Страна: "+(metadata.country_name||metadata.region||"—"),
      "Код страны: +"+(metadata.country_calling_code||"—"),
      "Регион плана нумерации: "+(metadata.region||"—"),
      "Географическое описание: "+(metadata.geographic_description||"Нет справочных данных"),
      "Тип номера: "+(metadata.number_type||"—")+" ("+(metadata.number_type_code||"—")+")",
      "Значащая часть номера: "+(metadata.national_significant_number||"—"),
      "Оператор исходного диапазона: "+(metadata.carrier||"—"),
      "Примечание об операторе: "+(metadata.carrier_note||"Перенос номера может изменить фактического оператора."),
      "Часовые пояса: "+((metadata.time_zones||[]).join(", ")||"—"),
      "Статус плана нумерации: "+(metadata.is_valid?"Номер соответствует известному диапазону":"Не подтверждён"),
      "Владелец и текущее местоположение абонента не определяются."
    ].join("\n");
    const phoneNodeId="phone:"+idHash.toString(16);
    const observedAt=new Date().toISOString();
    const nodes=[{id:phoneNodeId,type:"phone",label:String(phone).slice(0,180),details,provenance:{source:"Phone / libphonenumber",tool_id:"phone-lookup",observed_at:observedAt,evidence:"Технические метаданные номера; не подтверждают личность абонента."}}];
    const edges=[];
    (Array.isArray(peopleMatches)?peopleMatches:[]).forEach(person=>{
      const personId=Number(person?.id);
      if(!Number.isSafeInteger(personId)||personId<=0)return;
      const personNodeId="person:db:"+personId;
      const fullName=String(person.full_name||("Профиль #"+personId)).trim().slice(0,180);
      nodes.push({
        id:personNodeId,
        type:"person",
        label:fullName,
        details:["Источник: локальная база людей","ID профиля: "+personId,"Совпавший номер: "+String(person.matched_phone||person.phone||phone),"Основной номер профиля: "+String(person.phone||"не указан"),"Совпадение означает, что этот номер сохранён в карточке; это не независимое подтверждение личности."].join("\n"),
        provenance:{source:"Phone / локальная база людей",tool_id:"phone-lookup",observed_at:observedAt,evidence:"Точное совпадение нормализованного номера с номером, сохранённым в профиле."}
      });
      edges.push({
        source:phoneNodeId,
        target:personNodeId,
        label:"номер сохранён в профиле",
        provenance:{source:"Phone / локальная база людей",tool_id:"phone-lookup",observed_at:observedAt,evidence:"Точное совпадение номера с записью в базе людей; связь отражает данные базы, а не независимое подтверждение владельца."}
      });
    });
    const response=await fetchWithTimeout("/api/graph/merge",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({nodes,edges})},12000);
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.error||"Не удалось сохранить телефонный узел.");
  };
  const renderHistory=()=>{
    const host=$("phone-history");host.replaceChildren();
    if(!sessionHistory.length){const emptyNode=document.createElement("div");emptyNode.className="ph-empty";emptyNode.style.padding="12px";emptyNode.textContent="В этой сессии проверок пока нет.";host.append(emptyNode);return;}
    sessionHistory.slice().reverse().forEach(item=>{const row=document.createElement("div"),btn=document.createElement("button"),time=document.createElement("small");row.className="ph-history-item";btn.type="button";btn.textContent=item.number;btn.addEventListener("click",()=>{requestId++;peopleLookupId++;submit.disabled=false;input.value=normalizePhoneInput(item.input);updatePhoneStatus();render(item.report);lastReport=item.report;copy.disabled=false;exportBtn.disabled=false;if(addPersonBtn)addPersonBtn.disabled=false;lookupSavedPeopleByPhone(item.report.metadata?.e164||item.input);setStatus("Результат восстановлен из истории текущей сессии","success");});time.textContent=item.time;row.append(btn,time);host.append(row);});
  };
  form.addEventListener("submit",async event=>{
    event.preventDefault();updatePhoneStatus();const phone="+"+normalizePhoneInput(input.value);
    if(!/^\+[0-9().\s-]{6,30}$/.test(phone)){setStatus("Введите номер в международном формате, начиная с +.","error");input.focus();return;}
    const current=++requestId;submit.disabled=true;copy.disabled=true;exportBtn.disabled=true;if(addPersonBtn)addPersonBtn.disabled=true;lastReport=null;peopleLookupId++;peopleMatchSection.list.replaceChildren();peopleMatchSection.message.textContent="Поиск будет выполнен после анализа номера.";
    setStatus("Шаг 1/2 · анализ номера и технических метаданных…","loading");empty.style.display="block";result.classList.remove("is-visible");
    try{
      const phoneInfogaOptIn=phoneInfogaRequested;
      phoneInfogaRequested=false;
      const response=await fetchWithTimeout("/api/tools/phone-lookup/run",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({phone,phoneinfoga:phoneInfogaOptIn})},25000);
      const data=await response.json().catch(()=>({}));
      if(!response.ok||!data.success)throw new Error(data.error||"Не удалось проверить номер.");
      if(current!==requestId)return;
      lastReport={metadata:data.metadata||{},output:data.output||"",phoneinfoga:data.phoneinfoga||{status:"not_requested"},input:phone,analyzed_at:new Date().toISOString()};
      render(lastReport);copy.disabled=false;exportBtn.disabled=false;if(addPersonBtn)addPersonBtn.disabled=false;
      const peopleLookup=await lookupSavedPeopleByPhone(lastReport.metadata.e164||phone,current);
      if(current!==requestId)return;
      const normalizedResultNumber=lastReport.metadata.e164||phone;
      sessionHistory=sessionHistory.filter(item=>item.number!==normalizedResultNumber);
      sessionHistory.push({number:lastReport.metadata.e164||phone,input:phone,report:lastReport,time:new Date().toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"})});
      if(sessionHistory.length>20)sessionHistory=sessionHistory.slice(-20);
      renderHistory();
      let completionMessage="Технический анализ завершён";
      let completionState="success";
      if(peopleLookup&&!peopleLookup.ok&&!peopleLookup.stale){completionMessage+=" · поиск в базе людей недоступен";completionState="error";}
      try{await persistGraph(lastReport.metadata,peopleLookup?.graphMatches||[]);}catch(error){completionMessage+=" · граф не обновлён: "+error.message;completionState="error";}
      if(current===requestId)setStatus(completionMessage,completionState);
    }catch(error){if(current!==requestId)return;setStatus(error.message||"Ошибка проверки.","error");empty.style.display="block";empty.textContent=error.message||"Проверка не выполнена.";}
    finally{if(current===requestId)submit.disabled=false;}
  });
  copy?.addEventListener("click",async()=>{if(!lastReport)return;const m=lastReport.metadata;const text=lastReport.output||JSON.stringify(m,null,2);try{await navigator.clipboard.writeText(text);copy.textContent="Скопировано";setTimeout(()=>copy.textContent="Копировать",1400);}catch(_){setStatus("Копирование недоступно в этом браузере.","error");}});
  exportBtn?.addEventListener("click",()=>{if(!lastReport)return;const blob=new Blob([JSON.stringify({schema_version:1,tool:"phone",exported_at:new Date().toISOString(),analyzed_at:lastReport.analyzed_at||null,input:lastReport.input||"",metadata:lastReport.metadata||{},output:lastReport.output||"",phoneinfoga:lastReport.phoneinfoga||{},limitations:["Технические метаданные не подтверждают владельца или активность номера.","Оператор и географическое описание могут относиться к исходному диапазону номера."]},null,2)],{type:"application/json"});const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="phone-"+(lastReport.metadata.e164||"report").replace(/[^+0-9a-z-]/gi,"")+".json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  document.querySelectorAll("[data-example]").forEach(btn=>btn.addEventListener("click",()=>{input.value=normalizePhoneInput(btn.dataset.example);updatePhoneStatus();input.focus();}));
  $("phoneinfoga-run")?.addEventListener("click",()=>{if(!input.value.trim()){setStatus("Сначала введите номер телефона.","error");input.focus();return;}phoneInfogaRequested=true;form.requestSubmit();});
  $("phone-clear")?.addEventListener("click",()=>{requestId++;peopleLookupId++;phoneInfogaRequested=false;renderPhoneInfoga({phoneinfoga:{message:"Сканирование не запрашивалось."}});updatePublicSearchLinks("");peopleMatchSection.list.replaceChildren();peopleMatchSection.message.textContent="Поиск будет выполнен после анализа номера.";input.value="";updatePhoneStatus();lastReport=null;copy.disabled=true;exportBtn.disabled=true;if(addPersonBtn)addPersonBtn.disabled=true;submit.disabled=false;result.classList.remove("is-visible");empty.style.display="block";empty.textContent="После анализа здесь появятся доступные характеристики номера.";setStatus("Форма очищена");input.focus();});
  $("phone-history-clear")?.addEventListener("click",()=>{sessionHistory=[];renderHistory();setStatus("История текущей сессии очищена");});

  const helpModal=$("phone-help-modal"),personModal=$("phone-person-modal");
  const openModal=(modal,focusTarget)=>{
    if(!modal)return;
    modal.hidden=false;
    const target=focusTarget||modal.querySelector("button,input,[href],[tabindex]:not([tabindex='-1'])");
    target?.focus();
  };
  const closeModal=(modal,returnTarget)=>{
    if(!modal)return;
    modal.hidden=true;
    returnTarget?.focus();
  };
  const trapModalFocus=(modal,event)=>{
    const focusable=Array.from(modal.querySelectorAll("button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),a[href],[tabindex]:not([tabindex='-1'])")).filter(el=>el.getClientRects().length);
    if(!focusable.length){event.preventDefault();return;}
    const first=focusable[0],last=focusable[focusable.length-1];
    if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
    else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
  };
  const helpTrigger=$("phone-help"),personTrigger=$("phone-add-person");
  helpTrigger?.addEventListener("click",()=>openModal(helpModal));
  helpModal?.querySelectorAll("[data-help-close]").forEach(button=>button.addEventListener("click",()=>closeModal(helpModal,helpTrigger)));
  personTrigger?.addEventListener("click",()=>{if(!lastReport)return;const m=lastReport.metadata||{};$("ph-person-number").textContent=m.e164||m.international||lastReport.input;$("ph-person-name").value="";$("ph-person-query").value="";$("ph-person-matches").textContent="Введите запрос для поиска профиля.";$("ph-person-status").textContent="";openModal(personModal,$("ph-person-name"));});
  personModal?.querySelectorAll("[data-person-close]").forEach(button=>button.addEventListener("click",()=>closeModal(personModal,personTrigger)));
  $("ph-person-create")?.addEventListener("click",async()=>{const m=lastReport?.metadata||{},name=$("ph-person-name").value.trim(),phone=m.e164||m.international||lastReport?.input;if(name.length<2){$("ph-person-status").textContent="Введите ФИО или имя не короче двух символов.";return;}const button=$("ph-person-create");button.disabled=true;$("ph-person-status").textContent="Создаём профиль…";try{const payload={full_name:name,phone,country:m.country_name||m.region_name||m.region||"",operator:m.carrier||"",notes:"Номер добавлен из Phone. Технические сведения не подтверждают владельца номера."};const response=await fetchWithTimeout("/api/people",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify(payload)},15000);const data=await response.json().catch(()=>({}));if(!response.ok||!data.success)throw new Error(data.error||"Не удалось создать профиль.");$("ph-person-status").textContent="Профиль создан. Номер сохранён в базе людей.";
      await lookupSavedPeopleByPhone(phone);}catch(error){$("ph-person-status").textContent=error.message;}finally{button.disabled=false;}});
  let peopleSearchTimer=0,peopleSearchRequest=0;
  $("ph-person-query")?.addEventListener("input",event=>{clearTimeout(peopleSearchTimer);const searchRequest=++peopleSearchRequest,query=event.target.value.trim(),host=$("ph-person-matches");if(query.length<2){host.textContent="Введите не менее двух символов.";return;}peopleSearchTimer=setTimeout(async()=>{host.textContent="Поиск профилей…";try{const response=await fetchWithTimeout("/api/people?q="+encodeURIComponent(query)+"&limit=12",{headers:{Accept:"application/json"}},12000);const data=await response.json();if(!response.ok)throw new Error(data.error||"Поиск недоступен.");if(searchRequest!==peopleSearchRequest||query!==$("ph-person-query").value.trim())return;host.replaceChildren();(data.items||[]).forEach(person=>{const button=document.createElement("button"),small=document.createElement("small");button.type="button";button.textContent=person.full_name||("Профиль #"+person.id);small.textContent="ID #"+person.id;button.append(small);button.addEventListener("click",async()=>{host.querySelectorAll("button").forEach(b=>b.disabled=true);$("ph-person-status").textContent="Прикрепляем номер…";try{const phone=lastReport?.metadata?.e164||lastReport?.metadata?.international||lastReport?.input;const saved=await fetchWithTimeout("/api/people/"+person.id+"/phones",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({phone,label:"Phone"})},15000);const result=await saved.json().catch(()=>({}));if(!saved.ok||!result.success)throw new Error(result.error||"Не удалось прикрепить номер.");$("ph-person-status").textContent=result.already_exists?"Этот номер уже сохранён в профиле. Дубликат не добавлен.":"Номер прикреплён к профилю "+(person.full_name||("#"+person.id))+".";
          await lookupSavedPeopleByPhone(phone);}catch(error){$("ph-person-status").textContent=error.message;}finally{host.querySelectorAll("button").forEach(b=>b.disabled=false);}});host.append(button);});if(!host.children.length)host.textContent="Профили не найдены.";}catch(error){if(searchRequest===peopleSearchRequest)host.textContent=error.message;}},250);});
  document.addEventListener("keydown",event=>{
    const activeModal=personModal&&!personModal.hidden?personModal:helpModal&&!helpModal.hidden?helpModal:null;
    if(!activeModal)return;
    if(event.key==="Escape"){
      event.preventDefault();
      closeModal(activeModal,activeModal===personModal?personTrigger:helpTrigger);
    }else if(event.key==="Tab")trapModalFocus(activeModal,event);
  });

})();