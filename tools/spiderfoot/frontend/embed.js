(() => {
  "use strict";
  const API = "/api/spiderfoot";
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const style = `
    .sf-embed{margin:18px 0;padding:18px;border:1px solid rgba(83,157,235,.28);border-radius:13px;background:linear-gradient(145deg,rgba(13,28,45,.96),rgba(8,15,25,.96));color:#e5edf8}
    .sf-embed__head{display:flex;justify-content:space-between;gap:12px;align-items:center;flex-wrap:wrap}
    .sf-embed__head h2{font-size:16px;margin:0}.sf-embed__sub{font-size:11px;color:#8fa5bf;margin:5px 0 14px}
    .sf-embed__row{display:flex;gap:9px;flex-wrap:wrap;align-items:center}
    .sf-embed input,.sf-embed select{background:#091522;border:1px solid #29405a;border-radius:7px;color:#e5edf8;padding:9px 10px;font:inherit}
    .sf-embed input[type=text]{flex:1;min-width:180px}.sf-embed button{border:1px solid #315b85;border-radius:7px;background:#15385d;color:#e8f3ff;padding:9px 13px;font-weight:700;cursor:pointer}
    .sf-embed button:disabled{opacity:.45;cursor:not-allowed}.sf-embed__status{font-size:12px;color:#9db4cf;margin:12px 0}
    .sf-embed__results{max-height:420px;overflow:auto;border:1px solid #20354c;border-radius:8px}
    .sf-embed table{border-collapse:collapse;width:100%;font-size:11px}.sf-embed th,.sf-embed td{text-align:left;padding:8px;border-bottom:1px solid #1c2e42;vertical-align:top;overflow-wrap:anywhere}
    .sf-embed th{position:sticky;top:0;background:#101f30;color:#9fc9f4}.sf-embed code{color:#9fc9f4}
    .sf-embed__consent{display:flex;gap:8px;align-items:center;font-size:11px;color:#c5d2e1;margin:12px 0}.sf-embed__profile-help{font-size:11px;line-height:1.55;color:#91a8c1;margin:8px 0 12px;max-width:900px}
    @media(max-width:600px){.sf-embed{padding:13px}.sf-embed__row>*{width:100%}}
  `;
  function mount() {
    if (document.querySelector(".sf-embed")) return;
    const host = document.createElement("section");
    host.className = "sf-embed";
    host.innerHTML = `
      <div class="sf-embed__head"><h2>SpiderFoot · расширенная разведка</h2><span id="sf-embed-count">встроенный движок</span></div>
      <p class="sf-embed__sub">Дополнительный анализ цели модулями SpiderFoot. Результаты появятся здесь, без перехода на отдельную страницу.</p>
      <div class="sf-embed__row"><input id="sf-embed-target" type="text" maxlength="300" placeholder="Домен, IP, email или username"><select id="sf-embed-profile"><option value="passive" selected>Passive — пассивный сбор</option><option value="footprint">Footprint — цифровой след</option><option value="investigate">Investigate — расследование</option><option value="all">All — полный профиль</option></select><button id="sf-embed-start" type="button">Запустить SpiderFoot</button><button id="sf-embed-stop" type="button" disabled>Остановить</button></div>
      <p class="sf-embed__profile-help" id="sf-embed-profile-help">Passive: сбор через внешние источники без активного сканирования самой цели. Рекомендуется для первичной проверки.</p>\n      <label class="sf-embed__consent"><input id="sf-embed-authorized" type="checkbox"> Подтверждаю, что имею право проверять эту цель</label>
      <div class="sf-embed__status" id="sf-embed-status" aria-live="polite">Готов к запуску. По умолчанию используется пассивный профиль.</div>
      <div class="sf-embed__results"><table><thead><tr><th>Тип</th><th>Данные</th><th>Источник</th><th>Модуль</th></tr></thead><tbody id="sf-embed-events"><tr><td colspan="4">Пока нет результатов.</td></tr></tbody></table></div>`;
    const css = document.createElement("style"); css.textContent = style; document.head.append(css);
    const anchor = document.querySelector("#mainArea") || document.querySelector("#username-app") || document.querySelector("main");
    if (!anchor) return;
    anchor.append(host);
    const $ = (id) => host.querySelector("#" + id);
    const state = {id:null,timer:null,active:false};
    const profileHelp = {
      passive:"Passive: сбор через внешние источники без активного сканирования самой цели. Рекомендуется для первичной проверки.",
      footprint:"Footprint: изучает цифровой след, связанные домены, IP-адреса и инфраструктуру. Лучше подходит для доменов и сетевых целей.",
      investigate:"Investigate: дополняет сбор проверками репутации, угроз и подозрительной активности. Особенно полезен для IP и доменов.",
      all:"All: запускает все доступные модули SpiderFoot. Самый широкий и обычно самый долгий режим; может включать активные проверки."
    };
    $("sf-embed-profile").addEventListener("change", () => {
      $("sf-embed-profile-help").textContent = profileHelp[$("sf-embed-profile").value] || profileHelp.passive;
    });
    const status = (message, error=false) => { $("sf-embed-status").textContent=message; $("sf-embed-status").style.color=error?"#ff9aa8":"#9db4cf"; };
    async function api(path, options={}) {
      const response = await fetch(API+path,{cache:"no-store",headers:{"Accept":"application/json",...(options.body?{"Content-Type":"application/json"}:{})},...options});
      const data=await response.json().catch(()=>({}));
      if(!response.ok||data.success===false) throw new Error(data.error||("HTTP "+response.status));
      return data;
    }
    function render(scan) {
      const events=scan.events||[];
      $("sf-embed-count").textContent=(scan.event_count??events.length)+" событий";
      $("sf-embed-events").innerHTML=events.length?events.map(e=>"<tr><td><code>"+esc(e.type)+"</code></td><td>"+esc(typeof e.data==="string"?e.data:JSON.stringify(e.data))+"</td><td>"+esc(e.source)+"</td><td>"+esc(e.module)+"</td></tr>").join(""):"<tr><td colspan='4'>События пока не получены.</td></tr>";
      const labels={queued:"В очереди",running:"Сканирование выполняется",stopping:"Остановка…",completed:"Завершено",failed:"Ошибка",cancelled:"Остановлено"};
      status((labels[scan.status]||scan.status)+" · "+(scan.event_count||0)+" событий"+(scan.error?" · "+scan.error:""),scan.status==="failed");
      state.active=["queued","running","stopping"].includes(scan.status);
      $("sf-embed-start").disabled=state.active;
      $("sf-embed-stop").disabled=!state.active;
      if(!state.active&&state.timer){clearInterval(state.timer);state.timer=null;}
    }
    async function poll(){
      if(!state.id)return;
      try{const data=await api("/scans/"+encodeURIComponent(state.id)+"?offset=0&limit=250");render(data.scan);}
      catch(error){status(error.message,true);}
    }
    $("sf-embed-start").addEventListener("click",async()=>{
      const target=$("sf-embed-target").value.trim();
      if(!target){status("Укажите цель сканирования.",true);return;}
      if(!$("sf-embed-authorized").checked){status("Подтвердите право на проверку этой цели.",true);return;}
      $("sf-embed-start").disabled=true;status("Проверка движка и запуск сканирования…");
      try{
        const data=await api("/scans",{method:"POST",body:JSON.stringify({target,profile:$("sf-embed-profile").value})});
        state.id=data.scan.id;render(data.scan);await poll();
        if(state.active)state.timer=setInterval(poll,2500);
      }catch(error){$("sf-embed-start").disabled=false;status(error.message,true);}
    });
    $("sf-embed-stop").addEventListener("click",async()=>{
      if(!state.id)return;
      try{await api("/scans/"+encodeURIComponent(state.id)+"/stop",{method:"POST"});status("Отправлена команда остановки…");await poll();}
      catch(error){status(error.message,true);}
    });
    const source=document.querySelector("#domainInput, #searchInput, #ip-address, #phone-input");
    if(source){$("sf-embed-target").value=source.value||"";source.addEventListener("input",()=>{if(!state.active)$("sf-embed-target").value=source.value||"";});}
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",mount,{once:true});else mount();
})();