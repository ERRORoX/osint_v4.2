/**
 * Email Intelligence: проверки собственного или разрешённого адреса.
 * Результаты отображаются отдельно по каждому источнику; агрегаты не угадываются по тексту.
 */
import { apiRun } from "../app-core.js";
import { renderResultsCards } from "./results-cards.js";

const TOOL_ID = "google-osint";
const EMAIL_RE = /^[A-Z0-9.!#$%&'*+/=?^`{|}~-]+@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$/i;

function make(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function statusLabel(result) {
  return ({ completed: "Завершено", partial: "Частично · есть предупреждение", rate_limited: "Ограничение сервиса (429)", error: "Ошибка", skipped: "Пропущено" })[result?.status] || "Нет данных";
}

function renderSummary(root, email, results, summary, wallSeconds) {
  root.replaceChildren();
  const card = make("div", "go-summary");
  const heading = make("div", "go-summary__heading", "Результат проверки");
  const address = make("div", "go-summary__address", email);
  const row = make("div", "go-summary__row");
  [
    ["Завершено", summary?.completed ?? 0],
    ["Ошибки", summary?.errors ?? 0],
    ["Ограничения", summary?.rate_limited ?? 0],
    ["Частичные", summary?.partial ?? 0],
    ["Пропущено", summary?.skipped ?? 0],
    ["Время", wallSeconds.toFixed(1) + " с"],
  ].forEach(([label, value]) => {
    const pill = make("span", "go-pill");
    pill.append(make("strong", "", label), document.createTextNode(" " + value));
    row.append(pill);
  });
  const hint = make("p", "go-summary__hint", "Статусы отражают ответы источников. Успешный запуск не доказывает принадлежность адреса конкретному человеку.");
  card.append(heading, address, row, hint);

  const sourceGrid = make("div", "go-source-grid");
  [
    ["holehe", "Holehe · публичные сигналы регистрации"],
    ["h8mail", "h8mail · доступные источники экспозиции"],
    ["emailrep", "EmailRep · репутация адреса"],
  ].forEach(([key, label]) => {
    const result = results?.[key] || {};
    const item = make("div", "go-source-status " + (result.status || "unknown"));
    item.append(make("strong", "", label), make("span", "go-source-status__state", statusLabel(result)));
    if (key === "h8mail" && result.keys_present === false) {
      item.append(make("small", "", "API-ключи провайдеров не настроены; результаты могут быть ограничены."));
    }
    sourceGrid.append(item);
  });
  root.append(card, sourceGrid, make("div", "go-cards"));
}

function downloadReport(email, data) {
  const report = {
    product: "OSINT Panel — Email Intelligence",
    generated_at: new Date().toISOString(),
    email,
    summary: data.summary || {},
    results: data.results || {},
    notice: "Используйте только для собственного адреса или при наличии разрешения.",
  };
  const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "email-intelligence-report.json";
  document.body.append(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function initPanel(container) {
  if (container.dataset.inited) return;
  container.dataset.inited = "1";
  container.innerHTML = `
    <div class="tool-google-osint-page tool-view email-intel-page">
      <section class="email-workspace">
        <div class="email-section-heading">
          <div><span class="email-step">01</span><div><h2>Параметры проверки</h2><p>Укажите адрес и выберите источники данных</p></div></div>
          <span class="email-section-tag">SCAN CONFIGURATION</span>
        </div>
        <form id="form-google-osint" class="email-scan-form" novalidate>
          <div class="email-input-wrap">
            <label for="go-email">Целевой email</label>
            <div class="email-input-control">
              <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/></svg>
              <input type="email" id="go-email" name="email" placeholder="name@example.com" autocomplete="email" spellcheck="false" required>
              <span class="email-input-suffix">EMAIL</span>
            </div>
            <small id="go-email-hint" class="go-field-hint">Введите полный адрес, например name@example.com.</small>
          </div>

          <div class="email-source-heading"><div><strong>Источники анализа</strong><small>Можно включать и отключать независимо</small></div><span>03 SOURCES</span></div>
          <div class="go-options email-source-options">
            <label class="email-source-option" for="go-run-holehe"><span class="email-source-option__mark">H</span><span class="email-source-option__copy"><strong>Holehe</strong><small>Публичные сигналы регистрации</small></span><input type="checkbox" name="run_holehe" id="go-run-holehe" checked><span class="email-source-option__check"></span></label>
            <label class="email-source-option" for="go-run-h8mail"><span class="email-source-option__mark">8</span><span class="email-source-option__copy"><strong>h8mail</strong><small>Доступные источники экспозиции</small></span><input type="checkbox" name="run_h8mail" id="go-run-h8mail" checked><span class="email-source-option__check"></span></label>
            <label class="email-source-option" for="go-run-emailrep"><span class="email-source-option__mark">@</span><span class="email-source-option__copy"><strong>EmailRep</strong><small>Репутация адреса</small></span><input type="checkbox" name="run_emailrep" id="go-run-emailrep" checked><span class="email-source-option__check"></span></label>
          </div>
          <div class="email-form-bottom">
            <p class="email-privacy-note"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 6v5c0 5-3.4 8.2-8 10-4.6-1.8-8-5-8-10V6z"/><path d="m9 12 2 2 4-4"/></svg> Используйте только собственный адрес или адрес, на проверку которого у вас есть разрешение.</p>
            <div class="go-actions email-actions">
              <button type="submit" class="btn btn-primary" id="btn-go-run"><span>Запустить анализ</span><span aria-hidden="true">→</span></button>
              <button type="button" class="btn btn-secondary" id="btn-go-clear">Сбросить</button>
              <button type="button" class="btn btn-secondary" id="btn-go-export" disabled>Экспорт JSON</button>
            </div>
          </div>
        </form>
      </section>

      <section class="email-workspace email-permutator-workspace" aria-labelledby="go-permutator-title">
        <div class="email-section-heading">
          <div><span class="email-step">02</span><div><h2 id="go-permutator-title">Генератор вариантов email</h2><p>Локальная генерация по имени, фамилии и домену организации</p></div></div>
          <span class="email-section-tag">LOCAL · OFFLINE</span>
        </div>
        <form id="go-permutator-form" class="go-permutator-form">
          <label>Имя<input id="go-perm-first" type="text" maxlength="60" placeholder="Иван" required></label>
          <label>Фамилия<input id="go-perm-last" type="text" maxlength="60" placeholder="Иванов" required></label>
          <label>Отчество / второе имя<input id="go-perm-middle" type="text" maxlength="60" placeholder="Необязательно"></label>
          <label>Домен организации<input id="go-perm-domain" type="text" maxlength="120" placeholder="example.com" required></label>
          <button type="submit" class="btn btn-primary">Сгенерировать</button>
        </form>
        <div class="go-permutator-toolbar"><span id="go-permutator-status" role="status" aria-live="polite">Варианты создаются локально. Существование адресов не проверяется.</span><div><button type="button" class="btn btn-secondary" id="go-permutator-copy" disabled>Копировать всё</button><button type="button" class="btn btn-secondary" id="go-permutator-export" disabled>Экспорт TXT</button></div></div>
        <div id="go-permutator-results" class="go-permutator-results"></div>
      </section>

      <section class="email-workspace email-activity" aria-labelledby="email-activity-title">
        <div class="email-section-heading">
          <div><span class="email-step">02</span><div><h2 id="email-activity-title">Ход анализа</h2><p>Состояние выполнения и системные сообщения</p></div></div>
          <span id="go-status" class="tool-cli-status email-status" role="status" aria-live="polite">ОЖИДАНИЕ</span>
        </div>
        <div id="go-terminal" class="tool-terminal email-terminal" role="log" aria-live="polite"><span class="email-terminal-prompt">SYSTEM READY</span>\nОжидание запуска проверки…</div>
      </section>

      <section class="email-workspace email-domain-workspace" id="go-domain-section" hidden>
        <div class="email-section-heading">
          <div><span class="email-step">03</span><div><h2>Домен и DNS</h2><p>Инфраструктурные записи доменной части адреса</p></div></div>
          <button type="button" class="btn btn-secondary" id="go-domain-graph" disabled>Добавить в граф ↗</button>
        </div>
        <div id="go-domain-results" class="tool-google-osint-results email-domain-results"></div>
      </section>

      <section class="email-workspace email-results-workspace">
        <div class="email-section-heading">
          <div><span class="email-step">04</span><div><h2>Результаты источников</h2><p>Ответы провайдеров и сводка по выполненным проверкам</p></div></div>
          <span class="email-section-tag">EVIDENCE OVERVIEW</span>
        </div>
        <div id="go-results" class="tool-google-osint-results tool-results-overview email-results"></div>
      </section>
      <div class="email-footer-note"><span>OSINT PANEL / EMAIL INTELLIGENCE</span><span>Данные из открытых источников · результаты требуют независимой проверки</span></div>
    </div>
  `;

  const form = container.querySelector("#form-google-osint");
  const emailInput = form.querySelector("#go-email");
  const emailHint = form.querySelector("#go-email-hint");
  const statusEl = container.querySelector("#go-status");
  const terminalEl = container.querySelector("#go-terminal");
  const resultsEl = container.querySelector("#go-results");
  const btn = form.querySelector("#btn-go-run");
  const exportBtn = form.querySelector("#btn-go-export");
  const clearBtn = form.querySelector("#btn-go-clear");
  let lastReport = null;
  let lastDomainAnalysis = null;
  let lastEmailAnalysis = null;
  const domainSection = container.querySelector("#go-domain-section");
  const domainResults = container.querySelector("#go-domain-results");
  const domainGraphBtn = container.querySelector("#go-domain-graph");
  const permutatorForm = container.querySelector("#go-permutator-form");
  const permutatorResults = container.querySelector("#go-permutator-results");
  const permutatorStatus = container.querySelector("#go-permutator-status");
  const permutatorCopy = container.querySelector("#go-permutator-copy");
  const permutatorExport = container.querySelector("#go-permutator-export");
  let generatedEmailVariants = [];
  const transliterate = (value) => {
    const map = {
      а:"a",б:"b",в:"v",г:"g",д:"d",е:"e",ё:"e",ж:"zh",з:"z",и:"i",й:"y",к:"k",л:"l",м:"m",н:"n",о:"o",п:"p",р:"r",с:"s",т:"t",у:"u",ф:"f",х:"kh",ц:"ts",ч:"ch",ш:"sh",щ:"shch",ъ:"",ы:"y",ь:"",э:"e",ю:"yu",я:"ya",
      ғ:"gh",қ:"q",ҳ:"h",ҷ:"j",ӯ:"u",ӣ:"i"
    };
    return String(value || "").toLowerCase().trim()
      .replace(/[а-яёғқҳҷӯӣ]/g, (char) => map[char] ?? char)
      .normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, "");
  };
  const renderEmailVariants = (addresses) => {
    permutatorResults.replaceChildren();
    addresses.forEach((address) => {
      const row = make("div", "go-permutator-item");
      row.append(make("code", "", address));
      const copy = make("button", "btn btn-secondary", "Копировать");
      copy.type = "button";
      copy.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(address); copy.textContent = "Скопировано"; }
        catch (_) { copy.textContent = "Ошибка копирования"; }
      });
      row.append(copy);
      permutatorResults.append(row);
    });
  };
  permutatorForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const first = transliterate(permutatorForm.querySelector("#go-perm-first").value);
    const last = transliterate(permutatorForm.querySelector("#go-perm-last").value);
    const middle = transliterate(permutatorForm.querySelector("#go-perm-middle").value);
    const domain = permutatorForm.querySelector("#go-perm-domain").value.trim().toLowerCase().replace(/^@/, "");
    if (!first || !last || !EMAIL_RE.test("test@" + domain)) {
      permutatorStatus.textContent = "Проверьте имя, фамилию и домен (например, example.com).";
      generatedEmailVariants = [];
      permutatorResults.replaceChildren();
      permutatorCopy.disabled = true;
      permutatorExport.disabled = true;
      return;
    }
    const fi = first[0], li = last[0], mi = middle ? middle[0] : "";
    const localParts = new Set([
      first + "." + last, first + "_" + last, first + "-" + last, first + last,
      fi + "." + last, fi + "_" + last, fi + "-" + last,
      first + "." + li, first + "_" + li, last + "." + first,
      last + "_" + first, last + first, first, last
    ]);
    if (mi) {
      [first + "." + mi + "." + last, first + mi + last, fi + mi + "." + last,
       first + "." + mi + last, first + "." + last + mi].forEach((value) => localParts.add(value));
    }
    generatedEmailVariants = [...localParts].filter((local) => local.length <= 64).map((local) => local + "@" + domain);
    renderEmailVariants(generatedEmailVariants);
    permutatorStatus.textContent = "Сгенерировано вариантов: " + generatedEmailVariants.length + ". Проверка существования не выполнялась.";
    permutatorCopy.disabled = false;
    permutatorExport.disabled = false;
  });
  permutatorCopy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(generatedEmailVariants.join("\n"));
      permutatorStatus.textContent = "Список скопирован.";
    } catch (_) { permutatorStatus.textContent = "Не удалось скопировать список."; }
  });
  permutatorExport.addEventListener("click", () => {
    if (!generatedEmailVariants.length) return;
    const blob = new Blob([generatedEmailVariants.join("\n") + "\n"], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url; link.download = "email-variants.txt";
    document.body.append(link); link.click(); link.remove(); URL.revokeObjectURL(url);
  });


  function renderDomainAnalysis(data) {
    domainResults.replaceChildren();
    const box = make("div", "go-summary");
    box.append(make("strong", "", "Домен: " + data.domain));
    box.append(make("p", "go-summary__hint", "Источник: " + data.source + " · " + data.observed_at));
    const rows = [
      ["A", data.records?.A || []], ["AAAA", data.records?.AAAA || []],
      ["MX", (data.mx_hosts || []).map(x => x.priority + " " + x.host)],
      ["SPF", data.security?.spf ? [data.security.spf] : []],
      ["DMARC", data.security?.dmarc ? [data.security.dmarc] : []]
    ];
    rows.forEach(([label, values]) => {
      const row = make("div", "go-source-status " + (values.length ? "completed" : "skipped"));
      row.append(make("strong", "", label), make("span", "go-source-status__state", values.length ? values.join(" · ") : "Запись не найдена"));
      domainResults.append(row);
    });
    if (Object.keys(data.errors || {}).length) {
      const warning = make("p", "go-summary__hint", "Некоторые DNS-запросы завершились ошибкой: " + Object.keys(data.errors).join(", "));
      domainResults.append(warning);
    }
    domainResults.prepend(box);
  }

  domainGraphBtn.addEventListener("click", async () => {
    if (!lastEmailAnalysis) return;
    const scan = lastEmailAnalysis;
    const data = lastDomainAnalysis || { email: scan.email, domain: scan.email.split("@").pop(), records: {}, mx_hosts: [], security: {}, source: "Email Intelligence", observed_at: new Date().toISOString() };
    const nodes = [];
    const edges = [];
    const now = data.observed_at;
    const makeGraphId = (type, value) => {
      let hash = 2166136261;
      for (const char of String(value).toLowerCase()) {
        hash ^= char.charCodeAt(0);
        hash = Math.imul(hash, 16777619);
      }
      return type + ":" + (hash >>> 0).toString(36);
    };
    const emailId = makeGraphId("email", data.email);
    const domainId = makeGraphId("domain", data.domain);
    const provenance = { source: data.source, tool_id: "google-osint", observed_at: now, evidence: "Публичные DNS-записи домена; не подтверждают принадлежность email конкретному человеку.", confidence: 0.95 };
    nodes.push({ id: emailId, type: "email", label: data.email, details: "Адрес, указанный пользователем для проверки.", provenance });
    const dnsDetails = [
      data.security?.spf ? "SPF: " + data.security.spf : "SPF: запись не найдена",
      data.security?.dmarc ? "DMARC: " + data.security.dmarc : "DMARC: запись не найдена",
      "MX-серверы: " + ((data.mx_hosts || []).map(x => x.host + " (приоритет " + x.priority + ")").join(", ") || "не обнаружены"),
      "A: " + ((data.records?.A || []).join(", ") || "нет записей"),
      "AAAA: " + ((data.records?.AAAA || []).join(", ") || "нет записей")
    ].join("\\n");
    nodes.push({ id: domainId, type: "domain", label: data.domain, details: dnsDetails + "\\n\\nПримечание: MX и IP — инфраструктура домена, а не найденные аккаунты или личности.", provenance });
    edges.push({ source: emailId, target: domainId, label: "домен адреса", provenance });
    const sourceLabels = { holehe: "Holehe", h8mail: "h8mail", emailrep: "EmailRep" };
    const sourceSummary = Object.entries(scan.results || {})
      .filter(([, result]) => result && result.status !== "skipped")
      .map(([key, result]) => {
        const name = sourceLabels[key] || key;
        return name + ": " + (result.status || "unknown") + " — " + String(result.output || result.error || "без подробностей").slice(0, 260);
      }).join("\\n");
    nodes[0].details = "Email, переданный для проверки.\\n\\nРезультаты инструментов (подробности):\\n" + (sourceSummary || "Источники не вернули результатов.");
    // Convert Holehe [+] lines into distinct service nodes; never create one node per raw output line.
    const holeheOutput = String(scan.results?.holehe?.output || "");
    const serviceDomains = [...new Set(
      [...holeheOutput.matchAll(/^\s*\[\+\]\s+((?:[a-z0-9-]+\.)+[a-z]{2,})\s*$/gim)]
        .map(match => match[1].toLowerCase().replace(/^www\\./, ""))
    )];
    const knownServices = {
      "adobe.com": "Adobe",
      "duolingo.com": "Duolingo",
      "freelancer.com": "Freelancer",
      "replit.com": "Replit",
      "twitter.com": "X / Twitter",
      "x.com": "X",
      "facebook.com": "Facebook",
      "instagram.com": "Instagram",
      "linkedin.com": "LinkedIn",
      "github.com": "GitHub",
      "dropbox.com": "Dropbox",
      "spotify.com": "Spotify",
      "netflix.com": "Netflix",
      "discord.com": "Discord",
      "reddit.com": "Reddit"
    };
    serviceDomains.forEach(serviceDomain => {
      const serviceId = makeGraphId("organization", "holehe-service:" + serviceDomain);
      const serviceName = knownServices[serviceDomain] || serviceDomain.replace(/^www\\./, "").split(".")[0]
        .replace(/[-_]+/g, " ").replace(/\\b\\w/g, ch => ch.toUpperCase());
      const serviceProvenance = {
        source: "Holehe",
        tool_id: "holehe-service", source_url: "https://" + serviceDomain,
        observed_at: now,
        evidence: "Holehe вывел [+] для домена сервиса. Это сигнал возможной регистрации email, а не подтверждение активного аккаунта или личности.",
        confidence: 0.6
      };
      nodes.push({
        id: serviceId,
        type: "organization",
        label: serviceName,
        details: "Сервис: " + serviceName + "\\nДомен: " + serviceDomain + "\\nРезультат Holehe: [+] Email used.\\nЭто сигнал регистрации; он не доказывает, что аккаунт активен или принадлежит конкретному человеку.",
        provenance: serviceProvenance
      });
      edges.push({ source: emailId, target: serviceId, label: "сигнал регистрации", provenance: serviceProvenance });
    });
    // DNS infrastructure stays in the domain node details; it is not a list of registered services.
    try {
      const response = await fetch("/api/graph/merge", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nodes, edges })
      });
      const result = await response.json();
      if (!response.ok || result.error) throw new Error(result.error || "Не удалось обновить граф.");
      domainGraphBtn.textContent = "ДОБАВЛЕНО В ГРАФ";
      domainGraphBtn.disabled = true;
      const note = make("p", "go-summary__hint", "Добавлено узлов: " + nodes.length + "; связей: " + edges.length + ". Откройте Investigation Workspace → Graph 2.0.");
      domainResults.append(note);
    } catch (error) {
      domainResults.append(make("p", "go-summary__hint is-error", error.message || "Ошибка добавления в граф."));
    }
  });


  const validateEmail = () => {
    const email = emailInput.value.trim();
    const valid = EMAIL_RE.test(email);
    emailInput.setAttribute("aria-invalid", String(Boolean(email) && !valid));
    emailHint.textContent = !email ? "Введите полный адрес, например user@example.com." : valid ? "Формат адреса выглядит корректно." : "Проверьте формат адреса: нужен локальный адрес и домен.";
    emailHint.classList.toggle("is-error", Boolean(email) && !valid);
    return valid;
  };
  emailInput.addEventListener("input", validateEmail);

  clearBtn.addEventListener("click", () => {
    form.reset();
    validateEmail();
    terminalEl.textContent = "Ожидание запуска проверки…";
    statusEl.textContent = "ОЖИДАНИЕ";
    statusEl.className = "tool-cli-status email-status";
    resultsEl.replaceChildren();
    domainResults.replaceChildren();
    domainSection.hidden = true;
    domainGraphBtn.disabled = true;
    domainGraphBtn.textContent = "ДОБАВИТЬ В ГРАФ";
    lastReport = null;
    lastDomainAnalysis = null;
    lastEmailAnalysis = null;
    exportBtn.disabled = true;
  });

  exportBtn.addEventListener("click", () => {
    if (lastReport) downloadReport(lastReport.email, lastReport.data);
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = emailInput.value.trim();
    const run_holehe = form.querySelector("#go-run-holehe").checked;
    const run_h8mail = form.querySelector("#go-run-h8mail").checked;
    const run_emailrep = form.querySelector("#go-run-emailrep").checked;

    if (!validateEmail()) {
      statusEl.textContent = "Введите корректный email.";
      statusEl.className = "tool-cli-status email-status error";
      emailInput.focus();
      return;
    }
    if (!run_holehe && !run_h8mail && !run_emailrep) {
      statusEl.textContent = "Выберите хотя бы один источник.";
      statusEl.className = "tool-cli-status email-status error";
      return;
    }

    btn.disabled = true;
    exportBtn.disabled = true;
    btn.textContent = "ВЫПОЛНЯЕТСЯ…";
    btn.classList.add("is-loading");
    statusEl.className = "tool-cli-status email-status";
    statusEl.textContent = "Запуск источников…";
    terminalEl.textContent = "[+] Адрес: " + email + "\n[+] Подготовка проверок…";
    resultsEl.replaceChildren();
    lastReport = null;

    try {
      const started = performance.now();
      const data = await apiRun(TOOL_ID, { email, run_holehe, run_h8mail, run_emailrep, authorized: true });
      const seconds = (performance.now() - started) / 1000;
      if (data.error) throw new Error(data.error);

      const results = data.results || {};
      statusEl.className = "tool-cli-status email-status " + (data.success ? "" : "error");
      statusEl.textContent = data.partial ? "Есть частичные результаты или ограничения источников. Смотрите статусы ниже." : data.success ? "Проверки завершены." : "Источники не вернули успешный результат.";

      const summary = data.summary || { completed: 0, errors: 0, skipped: 0 };
      terminalEl.textContent = [
        "[+] Email: " + email,
        "[+] Время выполнения: " + seconds.toFixed(2) + " с",
        "[+] Завершено: " + summary.completed,
        "[!] Ошибок: " + summary.errors,
        "[~] Ограничений источников: " + (summary.rate_limited || 0),
        "[~] Частичных результатов: " + (summary.partial || 0),
        "[-] Пропущено: " + summary.skipped,
        "",
        "========== HOLEHE ==========",
        results.holehe?.output || "Источник не запускался.",
        "",
        "========== H8MAIL ==========",
        results.h8mail?.output || "Источник не запускался.",
        "",
        "========== EMAILREP ==========",
        results.emailrep?.output || "Источник не запускался.",
      ].join("\n");

      renderSummary(resultsEl, email, results, summary, seconds);
      lastDomainAnalysis = null;
      lastEmailAnalysis = { email, results };
      domainSection.hidden = false;
      domainGraphBtn.disabled = true;
      domainGraphBtn.textContent = "ДОБАВИТЬ В ГРАФ";
      domainResults.replaceChildren(make("p", "go-summary__hint", "Запрос публичных DNS-записей домена…"));
      try {
        const dnsResponse = await fetch("/api/email/domain-analysis", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, authorized: true })
        });
        const dnsData = await dnsResponse.json();
        if (!dnsResponse.ok || !dnsData.success) throw new Error(dnsData.error || "DNS-анализ недоступен.");
        lastDomainAnalysis = dnsData;
        renderDomainAnalysis(dnsData);
        domainGraphBtn.disabled = false;
        domainGraphBtn.textContent = "ДОБАВИТЬ В ГРАФ";
      } catch (dnsError) {
        domainResults.replaceChildren(make("p", "go-summary__hint is-error", (dnsError.message || "Не удалось получить DNS-записи.") + " Основные результаты Email Intelligence всё равно будут добавлены в граф."));
        domainGraphBtn.disabled = false;
        domainGraphBtn.textContent = "ДОБАВИТЬ РЕЗУЛЬТАТЫ В ГРАФ";
      }
      const cards = [
        { id: "holehe", title: "Holehe", output: results.holehe?.output || "Источник не запускался.", success: results.holehe?.success },
        { id: "h8mail", title: "h8mail", output: results.h8mail?.output || "Источник не запускался.", success: results.h8mail?.success },
        { id: "emailrep", title: "EmailRep · репутация", output: results.emailrep?.output || "Источник не запускался.", success: results.emailrep?.success },
      ];
      renderResultsCards(resultsEl.querySelector(".go-cards"), cards);
      lastReport = { email, data };
      exportBtn.disabled = false;
    } catch (error) {
      statusEl.className = "tool-cli-status email-status error";
      statusEl.textContent = error.message || "Ошибка запроса.";
      terminalEl.textContent += "\n[!] " + (error.message || "Ошибка сети");
      resultsEl.replaceChildren();
    } finally {
      btn.disabled = false;
      btn.textContent = "НАЧАТЬ ПРОВЕРКУ";
      btn.classList.remove("is-loading");
    }
  });
}
