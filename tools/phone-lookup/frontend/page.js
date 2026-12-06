(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const form=$("phone-form"),input=$("phone-input"),submit=$("phone-submit"),status=$("phone-status");
  const copy=$("phone-copy"),exportBtn=$("phone-export"),addPersonBtn=$("phone-add-person"),empty=$("phone-empty"),result=$("phone-result");
  if(!form||!input||!submit||!status)return;
  let requestId=0,lastReport=null,sessionHistory=[],peopleLookupId=0;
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
  const render=report=>{
    const m=report.metadata||{};empty.style.display="none";result.classList.add("is-visible");
    value("ph-e164",m.e164);value("ph-country",m.country_name||m.region_name||m.region);value("ph-code","+"+m.country_calling_code);
    value("ph-type",m.number_type);value("ph-region",m.region);value("ph-carrier",m.carrier);
    $("ph-flag").textContent=flagFor(m.region);value("ph-valid",m.valid?"✓ Номер соответствует плану нумерации":"⚠ Не подтверждён");
    showDetails(m);
    renderPhoneInfoga(report.phoneinfoga||{status:"not_requested"});
  };
  const renderPhoneInfoga=info=>{
    const details=$("ph-details");
    if(!details)return;
    let section=$("ph-phoneinfoga-result");
    if(!section){
      section=document.createElement("section");
      section.id="ph-phoneinfoga-result";
      section.style.cssText="margin:0 18px 18px;padding:14px;border:1px solid var(--ph-line);border-radius:11px;background:#0a1521";
      details.insertAdjacentElement("afterend",section);
    }
    section.replaceChildren();
    const heading=document.createElement("strong");
    heading.textContent="PHONEINFOGA · ДОПОЛНИТЕЛЬНЫЙ СКАНЕР";
    heading.style.cssText="display:block;margin-bottom:8px;color:#a9dfff;font-size:.78rem;letter-spacing:.04em";
    const message=document.createElement("p");
    message.textContent=info.message||"Нет данных от PhoneInfoga.";
    message.style.cssText="margin:0 0 8px;color:var(--ph-muted);font-size:.8rem;line-height:1.6";
    section.append(heading,message);
    if(info.status==="not_installed"&&info.install_url){
      const link=document.createElement("a");
      link.href=info.install_url;link.target="_blank";link.rel="noopener noreferrer";
      link.textContent="Официальная инструкция по установке";
      link.style.cssText="color:var(--ph-blue);font-size:.78rem";
      section.append(link);
    }
    if(info.output){
      const output=document.createElement("pre");
      output.textContent=String(info.output).slice(0,12000);
      output.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere;max-height:360px;overflow:auto;margin:10px 0 0;padding:10px;border-radius:8px;background:#050b12;color:#c5d8e9;font:12px/1.55 ui-monospace,monospace";
      section.append(output);
    }
    if(info.privacy_note){
      const note=document.createElement("small");
      note.textContent=info.privacy_note;
      note.style.cssText="display:block;margin-top:9px;color:#8298ad;font-size:.7rem;line-height:1.5";
      section.append(note);
    }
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
        detail.textContent="Профиль #"+person.id+" · "+(person.investigation_name||"Общая база")+" · Совпавший номер: "+(person.matched_phone||person.phone||"—");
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
  const graphHash=value=>{
    let hash=2166136261;
    for(let i=0;i<value.length;i++){hash^=value.charCodeAt(i);hash=Math.imul(hash,16777619);}
    return (hash>>>0).toString(16);
  };
  const persistGraph=async (metadata,peopleMatches=[])=>{
    const phone=metadata.e164||metadata.international||"";
    const phoneDigits=normalizePhoneDigits(phone);
    if(phoneDigits.length<7)return;
    const observedAt=new Date().toISOString();
    const nodes=[],edges=[],nodeIds=new Set(),edgeKeys=new Set();
    const addNode=node=>{if(!node||!node.id||nodeIds.has(node.id))return;nodeIds.add(node.id);nodes.push(node);};
    const addEdge=(source,target,label,evidence,confidence)=>{
      if(!source||!target||source===target)return;
      const key=[source,target,label].join("|");
      if(edgeKeys.has(key))return;
      edgeKeys.add(key);
      const provenance={source:"People Database / Phone",tool_id:"phone-lookup",observed_at:observedAt,evidence};
      if(typeof confidence==="number")provenance.confidence=confidence;
      edges.push({source,target,label,provenance});
    };
    const phoneDetails=[
      "Источник: Phone / libphonenumber",
      "Международный формат: "+(metadata.international||metadata.e164||"—"),
      "Национальный формат: "+(metadata.national||"—"),
      "Страна: "+(metadata.country_name||metadata.region||"—"),
      "Код страны: +"+(metadata.country_calling_code||"—"),
      "Регион плана нумерации: "+(metadata.region||"—"),
      "Географическое описание: "+(metadata.geographic_description||"Нет справочных данных"),
      "Тип номера: "+(metadata.number_type||"—")+" ("+(metadata.number_type_code||"—")+")",
      "Оператор исходного диапазона: "+(metadata.carrier||"—"),
      "Примечание: перенос номера может изменить фактического оператора.",
      "Часовые пояса: "+((metadata.time_zones||[]).join(", ")||"—"),
      "Статус плана нумерации: "+(metadata.is_valid?"Соответствует известному диапазону":"Не подтверждён"),
      "Владелец и текущее местоположение абонента не определяются."
    ].join("\n");
    const phoneNodeId="phone:"+phoneDigits;
    addNode({id:phoneNodeId,type:"phone",identity_key:"phone:"+phoneDigits,label:String(phone).slice(0,180),details:phoneDetails,provenance:{source:"Phone / libphonenumber",tool_id:"phone-lookup",observed_at:observedAt,evidence:"Технические метаданные номера; не подтверждают личность абонента."}});
    const profiles=Array.isArray(peopleMatches)?peopleMatches:[];
    profiles.forEach(person=>{
      const personId=Number(person?.id);
      if(!Number.isSafeInteger(personId)||personId<=0)return;
      const personNodeId="person:db:"+personId;
      const profile=person.graph_profile&&typeof person.graph_profile==="object"?person.graph_profile:{};
      const aliases=Array.isArray(profile.aliases)?profile.aliases.filter(Boolean):[];
      const personDetails=[
        "Источник: локальная база людей",
        "ID профиля: "+personId,
        "Совпавший номер: "+String(person.matched_phone||person.phone||phone),
        "Основной номер профиля: "+String(person.phone||"не указан"),
        profile.email?"Email: "+profile.email:"",
        profile.city||profile.region||profile.country?"География: "+[profile.city,profile.region,profile.country].filter(Boolean).join(", "):"",
        profile.operator?"Оператор из досье: "+profile.operator:"",
        aliases.length?"Псевдонимы: "+aliases.join(", "):"",
        "Источников в досье: "+Number(profile.source_count||0),
        "Записей в досье: "+Number(profile.record_count||0),
        "Совпадение означает, что номер сохранён в карточке; это не независимое подтверждение личности."
      ].filter(Boolean).join("\n").slice(0,1200);
      addNode({id:personNodeId,type:"person",identity_key:"person-db:"+personId,label:String(person.full_name||("Профиль #"+personId)).slice(0,180),details:personDetails,provenance:{source:"People Database",tool_id:"phone-lookup",person_id:personId,observed_at:observedAt,evidence:"Номер найден среди сохранённых идентификаторов профиля. Принадлежность номера человеку отдельно не подтверждена."}});
      addEdge(phoneNodeId,personNodeId,"номер сохранён в профиле","Точное совпадение нормализованного номера с записью в общей базе. Это не независимая проверка владельца.");
      const addPhone=(raw,label,relation)=>{
        const value=String(raw||"").trim(),digits=normalizePhoneDigits(value);
        if(digits.length<7)return;
        const id="phone:"+digits;
        addNode({id,type:"phone",identity_key:"phone:"+digits,label:(value.startsWith("+")?value:"+"+digits).slice(0,180),details:"Номер из досье профиля #"+personId+(label?" · "+label:"")+"\nИсточник: People Database\nНаличие номера в досье не доказывает текущего владельца.",provenance:{source:"People Database",tool_id:"phone-lookup",person_id:personId,observed_at:observedAt,evidence:"Номер сохранён в локальной карточке человека; независимая принадлежность не установлена."}});
        addEdge(personNodeId,id,relation||"номер указан в досье","Номер присутствует в локальном профиле; это не подтверждает его текущего владельца.");
      };
      (Array.isArray(profile.extra_phones)?profile.extra_phones:[]).forEach(item=>addPhone(item.phone,item.label,"дополнительный номер"));
      const emailValues=new Set();
      const addEmail=value=>{
        const email=String(value||"").trim().toLowerCase();
        if(!email||!email.includes("@")||emailValues.has(email))return;
        emailValues.add(email);
        const key="email:"+email,id="email:"+graphHash(key);
        addNode({id,type:"email",identity_key:key,label:email.slice(0,180),details:"Email сохранён в профиле #"+personId+"\nИсточник: People Database",provenance:{source:"People Database",tool_id:"phone-lookup",person_id:personId,observed_at:observedAt,evidence:"Адрес электронной почты указан в локальном профиле; контроль над почтовым ящиком не проверен."}});
        addEdge(personNodeId,id,"email указан в досье","Email записан в локальном профиле; владение адресом не подтверждено.");
      };
      (Array.isArray(profile.identifiers)?profile.identifiers:[]).forEach(item=>{
        const kind=String(item.kind||"").toLowerCase(),value=String(item.value||"").trim();
        if(kind==="phone")addPhone(value,"идентификатор","номер указан в досье");
        if(kind==="email"&&value.includes("@"))addEmail(value);
        if(kind==="username"&&value){
          const key="username:"+personId+":"+value.toLocaleLowerCase("ru");
          const id="account:db:"+personId+":u:"+graphHash(key);
          addNode({id,type:"account",identity_key:key,label:value.slice(0,180),details:"Username из идентификаторов профиля #"+personId+"\nПлатформа не указана; автоматическая привязка к конкретной соцсети не выполняется.",provenance:{source:"People Database",tool_id:"phone-lookup",person_id:personId,observed_at:observedAt,evidence:"Username сохранён в локальном досье; принадлежность аккаунта не подтверждена."}});
          addEdge(personNodeId,id,"username указан в досье","Платформа и принадлежность username не подтверждены.");
        }
      });
      addEmail(profile.email);
      const socialProfiles=Array.isArray(profile.social_profiles)?profile.social_profiles:[];
      socialProfiles.forEach(item=>{
        const platform=String(item.platform||"Аккаунт").trim().slice(0,40),url=String(item.url||"").trim(),title=String(item.title||"").trim();
        let safeUrl="";
        try{const parsed=new URL(url);if(parsed.protocol==="http:"||parsed.protocol==="https:")safeUrl=parsed.href;}catch(_){}
        if(!safeUrl&&!title)return;
        const identity="social:"+platform.toLowerCase()+":"+(safeUrl||title.toLowerCase());
        const id="account:db:"+personId+":s:"+String(item.id||graphHash(identity));
        addNode({id,type:"account",identity_key:identity,label:(title||platform).slice(0,180),details:["Платформа: "+platform,title?"Имя профиля: "+title:"",safeUrl?"URL профиля: "+safeUrl:"","Источник: People Database · профиль сохранён в досье #"+personId].filter(Boolean).join("\n"),provenance:{source:"People Database",tool_id:"phone-lookup",person_id:personId,observed_at:observedAt,evidence:"Ссылка или имя аккаунта сохранены в локальном досье. Владение аккаунтом не подтверждено.",source_url:safeUrl||undefined}});
        addEdge(personNodeId,id,"аккаунт сохранён в досье","Сведения об аккаунте взяты из локального профиля; связь с человеком требует независимой проверки.");
      });
      const locationParts=[profile.city,profile.region,profile.country].map(value=>String(value||"").trim()).filter(Boolean);
      if(locationParts.length){
        const label=[...new Set(locationParts)].join(", ").slice(0,180),identity="location:"+locationParts.join("|").toLocaleLowerCase("ru"),id="location:"+graphHash(identity);
        addNode({id,type:"location",identity_key:identity,label,details:"География, указанная в локальном досье #"+personId+"\nТочный адрес не отображается.",provenance:{source:"People Database",tool_id:"phone-lookup",person_id:personId,observed_at:observedAt,evidence:"Город, регион или страна из локальной карточки; актуальность не проверена."}});
        addEdge(personNodeId,id,"география указана в досье","В граф добавлены только город, регион и страна; точный адрес исключён.");
      }
      (Array.isArray(profile.relationships)?profile.relationships:[]).forEach(relation=>{
        const relatedId=Number(relation.person_id);
        if(!Number.isSafeInteger(relatedId)||relatedId<=0||relatedId===personId)return;
        const relatedNodeId="person:db:"+relatedId;
        addNode({id:relatedNodeId,type:"person",identity_key:"person-db:"+relatedId,label:String(relation.name||("Профиль #"+relatedId)).slice(0,180),details:"Связанный профиль общей базы #"+relatedId+"\nДетали откройте в Базе людей.",provenance:{source:"People Database",tool_id:"phone-lookup",person_id:relatedId,observed_at:observedAt,evidence:"Профиль указан как связанный в локальной базе; характер связи не проверен независимо."}});
        addEdge(personNodeId,relatedNodeId,String(relation.type||"связанный профиль").slice(0,100),"Тип связи и её основание взяты из локального досье; независимо не подтверждены.");
      });
    });
    const response=await fetchWithTimeout("/api/graph/merge",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({nodes,edges})},15000);
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.error||"Не удалось сохранить данные профиля в граф.");
    return {nodes:nodes.length,edges:edges.length};
  };
  const renderHistory=()=>{
    const host=$("phone-history");host.replaceChildren();
    if(!sessionHistory.length){const emptyNode=document.createElement("div");emptyNode.className="ph-empty";emptyNode.style.padding="12px";emptyNode.textContent="Сохранённых проверок пока нет.";host.append(emptyNode);return;}
    sessionHistory.forEach(item=>{
      const row=document.createElement("div"),btn=document.createElement("button"),time=document.createElement("small");
      row.className="ph-history-item";btn.type="button";btn.textContent=item.number||"Номер не указан";
      btn.addEventListener("click",()=>{
        requestId++;peopleLookupId++;submit.disabled=false;input.value=normalizePhoneInput(item.input||item.number||"");updatePhoneStatus();
        if(!item.report){setStatus(item.error||"Эта проверка завершилась ошибкой.","error");return;}
        render(item.report);lastReport=item.report;copy.disabled=false;exportBtn.disabled=false;if(addPersonBtn)addPersonBtn.disabled=false;
        lookupSavedPeopleByPhone(item.report.metadata?.e164||item.input);
        setStatus("Результат восстановлен из сохранённой истории","success");
      });
      time.textContent=item.time+(item.error?" · ошибка":"");row.append(btn,time);host.append(row);
    });
  };
  const loadHistory=async()=>{
    const response=await fetchWithTimeout("/api/history?tool_id=phone-lookup&limit=50&offset=0",{headers:{Accept:"application/json"},cache:"no-store"},15000);
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.error||"Не удалось загрузить историю проверок.");
    const rows=Array.isArray(data)?data:(Array.isArray(data.items)?data.items:[]);
    sessionHistory=rows.map(item=>{
      const params=item.params||{},result=item.result||{},metadata=result.metadata||{};
      const phone=metadata.e164||params.phone||"";
      const report=item.result&&Object.keys(metadata).length?{
        metadata,output:result.output||"",phoneinfoga:result.phoneinfoga||{status:"not_requested"},
        input:params.phone||phone,analyzed_at:item.created_at||""
      }:null;
      let time="—";
      if(item.created_at){const parsed=new Date(item.created_at);if(!Number.isNaN(parsed.getTime()))time=parsed.toLocaleString("ru-RU",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"});}
      return {number:phone,input:params.phone||phone,report,time,error:item.error||(!report&&result.error)||""};
    });
    renderHistory();
    return sessionHistory.length;
  };
  form.addEventListener("submit",async event=>{
    event.preventDefault();updatePhoneStatus();const phone="+"+normalizePhoneInput(input.value);
    if(!/^\+[0-9().\s-]{6,30}$/.test(phone)){setStatus("Введите номер в международном формате, начиная с +.","error");input.focus();return;}
    const current=++requestId;submit.disabled=true;copy.disabled=true;exportBtn.disabled=true;if(addPersonBtn)addPersonBtn.disabled=true;lastReport=null;peopleLookupId++;peopleMatchSection.list.replaceChildren();peopleMatchSection.message.textContent="Поиск будет выполнен после анализа номера.";
    setStatus($("phoneinfoga-enable")?.checked?"Шаг 1/2 · локальный анализ и дополнительный запуск PhoneInfoga…":"Шаг 1/2 · анализ номера и технических метаданных…","loading");empty.style.display="block";result.classList.remove("is-visible");
    try{
      const response=await fetchWithTimeout("/api/tools/phone-lookup/run",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({phone,phoneinfoga:$("phoneinfoga-enable")?.checked===true})},60000);
      const data=await response.json().catch(()=>({}));
      if(!response.ok||!data.success)throw new Error(data.error||"Не удалось проверить номер.");
      if(current!==requestId)return;
      lastReport={metadata:data.metadata||{},output:data.output||"",phoneinfoga:data.phoneinfoga||{status:"not_requested"},input:phone,analyzed_at:new Date().toISOString()};
      render(lastReport);copy.disabled=false;exportBtn.disabled=false;if(addPersonBtn)addPersonBtn.disabled=false;
      const peopleLookup=await lookupSavedPeopleByPhone(lastReport.metadata.e164||phone,current);
      if(current!==requestId)return;
      let completionMessage="Технический анализ завершён";
      let completionState="success";
      try{await loadHistory();}catch(historyError){completionMessage="Проверка завершена · не удалось обновить историю: "+historyError.message;completionState="error";}
      if(peopleLookup&&!peopleLookup.ok&&!peopleLookup.stale){completionMessage+=" · поиск в базе людей недоступен";completionState="error";}
      try{await persistGraph(lastReport.metadata,peopleLookup?.graphMatches||[]);}catch(error){completionMessage+=" · граф не обновлён: "+error.message;completionState="error";}
      if(current===requestId)setStatus(completionMessage,completionState);
    }catch(error){if(current!==requestId)return;setStatus(error.message||"Ошибка проверки.","error");empty.style.display="block";empty.textContent=error.message||"Проверка не выполнена.";}
    finally{if(current===requestId)submit.disabled=false;}
  });
  copy?.addEventListener("click",async()=>{if(!lastReport)return;const m=lastReport.metadata;const text=lastReport.output||JSON.stringify(m,null,2);try{await navigator.clipboard.writeText(text);copy.textContent="Скопировано";setTimeout(()=>copy.textContent="Копировать",1400);}catch(_){setStatus("Копирование недоступно в этом браузере.","error");}});
  exportBtn?.addEventListener("click",()=>{if(!lastReport)return;const blob=new Blob([JSON.stringify({schema_version:1,tool:"phone",exported_at:new Date().toISOString(),analyzed_at:lastReport.analyzed_at||null,input:lastReport.input||"",metadata:lastReport.metadata||{},output:lastReport.output||"",phoneinfoga:lastReport.phoneinfoga||{},limitations:["Технические метаданные не подтверждают владельца или активность номера.","Оператор и географическое описание могут относиться к исходному диапазону номера."]},null,2)],{type:"application/json"});const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="phone-"+(lastReport.metadata.e164||"report").replace(/[^+0-9a-z-]/gi,"")+".json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  document.querySelectorAll("[data-example]").forEach(btn=>btn.addEventListener("click",()=>{input.value=normalizePhoneInput(btn.dataset.example);updatePhoneStatus();input.focus();}));
  $("phone-clear")?.addEventListener("click",()=>{requestId++;peopleLookupId++;peopleMatchSection.list.replaceChildren();peopleMatchSection.message.textContent="Поиск будет выполнен после анализа номера.";input.value="";updatePhoneStatus();lastReport=null;copy.disabled=true;exportBtn.disabled=true;if(addPersonBtn)addPersonBtn.disabled=true;submit.disabled=false;result.classList.remove("is-visible");empty.style.display="block";empty.textContent="После анализа здесь появятся доступные характеристики номера.";setStatus("Форма очищена");input.focus();});
  $("phone-history-clear")?.addEventListener("click",async()=>{
    const button=$("phone-history-clear");if(button)button.disabled=true;
    try{
      const response=await fetchWithTimeout("/api/history/clear",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({tool_id:"phone-lookup"})},15000);
      const data=await response.json().catch(()=>({}));
      if(!response.ok||!data.success)throw new Error(data.error||"Не удалось очистить историю в базе данных.");
      sessionHistory=[];renderHistory();setStatus("История проверок удалена из базы данных","success");
    }catch(error){setStatus(error.message,"error");}
    finally{if(button)button.disabled=false;}
  });
  loadHistory().catch(error=>setStatus("Не удалось загрузить сохранённую историю: "+error.message,"error"));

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
      const lookup=await lookupSavedPeopleByPhone(phone);if(lookup.ok)await persistGraph(lastReport?.metadata||{e164:phone},lookup.matches||[]);}catch(error){$("ph-person-status").textContent=error.message;}finally{button.disabled=false;}});
  let peopleSearchTimer=0,peopleSearchRequest=0;
  $("ph-person-query")?.addEventListener("input",event=>{clearTimeout(peopleSearchTimer);const searchRequest=++peopleSearchRequest,query=event.target.value.trim(),host=$("ph-person-matches");if(query.length<2){host.textContent="Введите не менее двух символов.";return;}peopleSearchTimer=setTimeout(async()=>{host.textContent="Поиск профилей…";try{const response=await fetchWithTimeout("/api/people?q="+encodeURIComponent(query)+"&limit=12",{headers:{Accept:"application/json"}},12000);const data=await response.json();if(!response.ok)throw new Error(data.error||"Поиск недоступен.");if(searchRequest!==peopleSearchRequest||query!==$("ph-person-query").value.trim())return;host.replaceChildren();(data.items||[]).forEach(person=>{const button=document.createElement("button"),small=document.createElement("small");button.type="button";button.textContent=person.full_name||("Профиль #"+person.id);small.textContent="ID #"+person.id;button.append(small);button.addEventListener("click",async()=>{host.querySelectorAll("button").forEach(b=>b.disabled=true);$("ph-person-status").textContent="Прикрепляем номер…";try{const phone=lastReport?.metadata?.e164||lastReport?.metadata?.international||lastReport?.input;const saved=await fetchWithTimeout("/api/people/"+person.id+"/phones",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({phone,label:"Phone"})},15000);const result=await saved.json().catch(()=>({}));if(!saved.ok||!result.success)throw new Error(result.error||"Не удалось прикрепить номер.");$("ph-person-status").textContent=result.already_exists?"Этот номер уже сохранён в профиле. Дубликат не добавлен.":"Номер прикреплён к профилю "+(person.full_name||("#"+person.id))+".";
          const lookup=await lookupSavedPeopleByPhone(phone);if(lookup.ok)await persistGraph(lastReport?.metadata||{e164:phone},lookup.matches||[]);}catch(error){$("ph-person-status").textContent=error.message;}finally{host.querySelectorAll("button").forEach(b=>b.disabled=false);}});host.append(button);});if(!host.children.length)host.textContent="Профили не найдены.";}catch(error){if(searchRequest===peopleSearchRequest)host.textContent=error.message;}},250);});
  document.addEventListener("keydown",event=>{
    const activeModal=personModal&&!personModal.hidden?personModal:helpModal&&!helpModal.hidden?helpModal:null;
    if(!activeModal)return;
    if(event.key==="Escape"){
      event.preventDefault();
      closeModal(activeModal,activeModal===personModal?personTrigger:helpTrigger);
    }else if(event.key==="Tab")trapModalFocus(activeModal,event);
  });

})();