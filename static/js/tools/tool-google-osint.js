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
  return ({ completed: "Завершено", error: "Ошибка", skipped: "Пропущено" })[result?.status] || "Нет данных";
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
    <div class="tool-google-osint-page tool-view">
      <section class="tool-view-section tool-view-section--search">
        <div class="go-page-heading">
          <div>
            <h2 class="tool-view-section__title">EMAIL INTELLIGENCE</h2>
            <p class="tool-cli-desc">Проверка адреса по подключённым источникам. Запускайте проверки регистрации и экспозиции только для адресов, которые принадлежат вам или на проверку которых у вас есть разрешение.</p>
          </div>
          <span class="go-version">OSINT / EMAIL</span>
        </div>
        <form id="form-google-osint" class="tool-google-osint-form" novalidate>
          <div class="form-group go-email-field">
            <label for="go-email">Адрес электронной почты</label>
            <input type="email" id="go-email" name="email" placeholder="user@example.com" autocomplete="email" spellcheck="false" required>
            <small id="go-email-hint" class="go-field-hint">Введите полный адрес, например user@example.com.</small>
          </div>
          <div class="go-options">
            <label class="grabcam-feature-check"><input type="checkbox" name="run_holehe" id="go-run-holehe" checked> Holehe</label>
            <label class="grabcam-feature-check"><input type="checkbox" name="run_h8mail" id="go-run-h8mail" checked> h8mail</label>
            <label class="grabcam-feature-check"><input type="checkbox" name="run_emailrep" id="go-run-emailrep" checked> EmailRep <small>(бесплатный публичный сервис)</small></label>
          </div>
          <div class="tool-form-actions go-actions">
            <button type="submit" class="btn btn-primary" id="btn-go-run">НАЧАТЬ ПРОВЕРКУ</button>
            <button type="button" class="btn btn-secondary" id="btn-go-clear">ОЧИСТИТЬ</button>
            <button type="button" class="btn btn-secondary" id="btn-go-export" disabled>ЭКСПОРТ JSON</button>
          </div>
        </form>
      </section>
      <section class="tool-view-section tool-view-section--terminal">
        <div class="go-section-head">
          <h2 class="tool-view-section__title">ЖУРНАЛ ПРОВЕРКИ</h2>
          <span id="go-status" class="tool-cli-status" role="status" aria-live="polite"></span>
        </div>
        <div id="go-terminal" class="tool-terminal" role="log" aria-live="polite">Ожидание запуска проверки…</div>
      </section>

      <section class="tool-view-section tool-view-section--domain" id="go-domain-section" hidden>
        <div class="go-section-head"><h2 class="tool-view-section__title">АНАЛИЗ ДОМЕНА И DNS</h2><button type="button" class="btn btn-secondary" id="go-domain-graph" disabled>ДОБАВИТЬ В ГРАФ</button></div>
        <div id="go-domain-results" class="tool-google-osint-results"></div>
      </section>
      <section class="tool-view-section tool-view-section--results">
        <h2 class="tool-view-section__title">РЕЗУЛЬТАТЫ ПО ИСТОЧНИКАМ</h2>
        <div id="go-results" class="tool-google-osint-results tool-results-overview"></div>
      </section>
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
    nodes.push({ id: domainId, type: "domain", label: data.domain, details: [
      data.security?.spf ? "SPF: " + data.security.spf : "SPF: запись не найдена",
      data.security?.dmarc ? "DMARC: " + data.security.dmarc : "DMARC: запись не найдена"
    ].join("\\n"), provenance });
    edges.push({ source: emailId, target: domainId, label: "домен адреса", provenance });
    const sourceLabels = { holehe: "Holehe", h8mail: "h8mail", emailrep: "EmailRep" };
    Object.entries(scan.results || {}).forEach(([key, result]) => {
      if (!result || result.status === "skipped") return;
      const sourceName = sourceLabels[key] || key;
      const output = String(result.output || result.error || "Источник не вернул подробностей.");
      const resultId = makeGraphId("organization", "email-intel:" + scan.email + ":" + key);
      const sourceProvenance = { ...provenance, source: sourceName, evidence: output.slice(0, 950), confidence: result.status === "completed" ? 0.8 : 0.3 };
      nodes.push({ id: resultId, type: "organization", label: sourceName + (result.status === "completed" ? " · результат" : " · ошибка"), details: output.slice(0, 1150), provenance: sourceProvenance });
      edges.push({ source: emailId, target: resultId, label: "результат " + sourceName, provenance: sourceProvenance });
    });
    const addRelated = (type, label, details, relation, id) => {
      if (!label) return;
      const nodeId = id || makeGraphId(type, label);
      nodes.push({ id: nodeId, type, label, details: details || "", provenance });
      edges.push({ source: domainId, target: nodeId, label: relation, provenance });
    };
    (data.mx_hosts || []).forEach(mx => addRelated("domain", mx.host, "Приоритет MX: " + mx.priority, "MX", makeGraphId("domain", mx.host)));
    (data.records?.A || []).forEach(ip => addRelated("ip", ip, "A-запись домена", "A"));
    (data.records?.AAAA || []).forEach(ip => addRelated("ip", ip, "AAAA-запись домена", "AAAA"));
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
    statusEl.textContent = "";
    statusEl.className = "tool-cli-status";
    resultsEl.replaceChildren();
    exportBtn.disabled = true;
    lastReport = null;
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
      statusEl.className = "tool-cli-status error";
      emailInput.focus();
      return;
    }
    if (!run_holehe && !run_h8mail && !run_emailrep) {
      statusEl.textContent = "Выберите хотя бы один источник.";
      statusEl.className = "tool-cli-status error";
      return;
    }

    btn.disabled = true;
    exportBtn.disabled = true;
    btn.textContent = "ВЫПОЛНЯЕТСЯ…";
    btn.classList.add("is-loading");
    statusEl.className = "tool-cli-status";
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
      statusEl.className = "tool-cli-status " + (data.success ? "" : "error");
      statusEl.textContent = data.partial ? "Завершено частично: один или несколько источников вернули ошибку." : data.success ? "Проверки завершены." : "Источники не вернули успешный результат.";

      const summary = data.summary || { completed: 0, errors: 0, skipped: 0 };
      terminalEl.textContent = [
        "[+] Email: " + email,
        "[+] Время выполнения: " + seconds.toFixed(2) + " с",
        "[+] Завершено: " + summary.completed,
        "[!] Ошибок: " + summary.errors,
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
        domainGraphBtn.textContent = "ДОБАВЛЯЕМ В ГРАФ…";
        domainGraphBtn.click();
      } catch (dnsError) {
        domainResults.replaceChildren(make("p", "go-summary__hint is-error", (dnsError.message || "Не удалось получить DNS-записи.") + " Основные результаты Email Intelligence всё равно будут добавлены в граф."));
        domainGraphBtn.disabled = false;
        domainGraphBtn.textContent = "ДОБАВИТЬ РЕЗУЛЬТАТЫ В ГРАФ";
        domainGraphBtn.click();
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
      statusEl.className = "tool-cli-status error";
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
