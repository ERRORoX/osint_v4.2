/**
 * Журнал операций OSINT Panel.
 * Отображает статусы, длительность и статистику из сохранённых запусков.
 */
const API = "/api";
const DOMAIN_TOOLS_IDS = ["theharvester", "domain-search", "shodan", "subfinder", "dnsx"];
const USERNAME_TOOLS_IDS = ["sherlock", "maigret", "social-analyzer", "blackbird"];

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value == null ? "" : String(value);
  return div.innerHTML;
}

function formatDuration(value) {
  if (value == null || !Number.isFinite(Number(value))) return "—";
  const ms = Math.max(0, Number(value));
  return ms >= 1000 ? (ms / 1000).toFixed(1) + " с" : Math.round(ms) + " мс";
}

function formatNumber(value) {
  return value == null || !Number.isFinite(Number(value))
    ? "—"
    : new Intl.NumberFormat("ru-RU").format(Number(value));
}

export function initPanel(container) {
  if (container.dataset.inited) return;
  container.dataset.inited = "1";
  container.innerHTML = `
    <div class="tool-view tool-google-osint-page history-workspace">
      <section class="tool-view-section glass-card history-overview">
        <div class="card-header"><span>Журнал операций</span><span class="history-live-mark">LOCAL LOG</span></div>
        <div class="glass-card-content">
          <div class="history-toolbar">
            <div class="history-filters">
              <label>Статус
                <select id="hist-status-filter">
                  <option value="all">Все операции</option>
                  <option value="success">Успешные</option>
                  <option value="error">С ошибками</option>
                </select>
              </label>
              <label>Инструмент
                <select id="hist-tool-filter"><option value="all">Все инструменты</option></select>
              </label>
            </div>
            <div class="tool-form-actions history-actions">
              <button type="button" class="btn btn-secondary" id="hist-refresh">Обновить</button>
              <button type="button" class="btn btn-danger" id="hist-clear">Очистить журнал</button>
            </div>
          </div>
          <div class="history-metrics" id="hist-metrics" aria-live="polite">
            <div class="history-metric"><span>ЗАПУСКОВ</span><strong>—</strong></div>
            <div class="history-metric"><span>УСПЕШНО</span><strong>—</strong></div>
            <div class="history-metric"><span>С ОШИБКОЙ</span><strong>—</strong></div>
            <div class="history-metric"><span>НАЙДЕНО URL</span><strong>—</strong></div>
            <div class="history-metric"><span>УНИКАЛЬНЫХ ХОСТОВ</span><strong>—</strong></div>
          </div>
          <div id="hist-status" class="tool-cli-status" role="status"></div>
        </div>
      </section>
      <section class="tool-view-section glass-card">
        <div class="card-header"><span>Последние операции</span><span class="history-list-limit">До 50 записей</span></div>
        <div class="glass-card-content"><div id="hist-list"></div></div>
      </section>
    </div>
  `;

  const listEl = container.querySelector("#hist-list");
  const statusEl = container.querySelector("#hist-status");
  const metricsEl = container.querySelector("#hist-metrics");
  const btnRefresh = container.querySelector("#hist-refresh");
  const btnClear = container.querySelector("#hist-clear");
  const statusFilter = container.querySelector("#hist-status-filter");
  const toolFilter = container.querySelector("#hist-tool-filter");
  let allItems = [];

  function setStatus(message, loading = false) {
    statusEl.textContent = message || "";
    statusEl.classList.toggle("is-loading", !!loading);
  }

  function renderMetrics(items) {
    const success = items.filter(item => item.status === "success").length;
    const errors = items.filter(item => item.status === "error").length;
    const urls = items.reduce((sum, item) => sum + Number(item.stats?.unique_urls || 0), 0);
    const hosts = items.reduce((sum, item) => sum + Number(item.stats?.unique_hosts || 0), 0);
    const cards = [
      ["ЗАПУСКОВ", items.length],
      ["УСПЕШНО", success],
      ["С ОШИБКОЙ", errors],
      ["URL В ЗАПУСКАХ", urls],
      ["ХОСТОВ В ЗАПУСКАХ", hosts],
    ];
    metricsEl.innerHTML = cards.map(([label, value]) =>
      `<div class="history-metric"><span>${label}</span><strong>${formatNumber(value)}</strong></div>`
    ).join("");
  }

  function renderItem(item) {
    const id = escapeHtml(item.id);
    const toolId = String(item.tool_id || "");
    const tool = escapeHtml(toolId || "Инструмент");
    const created = escapeHtml(item.created_at || "Время неизвестно");
    const status = item.status === "success" ? "success" : item.status === "error" ? "error" : "unknown";
    const statusLabel = status === "success" ? "Успешно" : status === "error" ? "Ошибка" : "Статус неизвестен";
    const stats = item.stats || {};
    const metricParts = [];
    if (stats.unique_urls != null) metricParts.push(`<span><b>${formatNumber(stats.unique_urls)}</b> уникальных URL</span>`);
    if (stats.unique_hosts != null) metricParts.push(`<span><b>${formatNumber(stats.unique_hosts)}</b> хостов</span>`);
    if (stats.http_url_count != null) metricParts.push(`<span><b>${formatNumber(stats.http_url_count)}</b> URL-совпадений</span>`);
    const error = item.error ? `<div class="history-error">${escapeHtml(item.error)}</div>` : "";
    const params = item.params ? escapeHtml(JSON.stringify(item.params, null, 2)) : "";
    const result = item.result ? escapeHtml(JSON.stringify(item.result, null, 2)) : "";
    const metrics = metricParts.length
      ? metricParts.join("")
      : '<span class="history-no-metrics">Статистика этим инструментом не предоставлена</span>';
    return `
      <article class="history-run-card" data-status="${status}" data-tool="${escapeHtml(toolId)}">
        <div class="history-run-head">
          <div class="history-run-title"><strong>${tool}</strong><span class="history-status is-${status}">${statusLabel}</span></div>
          <time>${created}</time>
        </div>
        <div class="history-run-metrics">${metrics}<span><b>${formatDuration(item.duration_ms)}</b> длительность</span></div>
        ${error}
        <details class="history-run-details">
          <summary>Параметры и результат</summary>
          ${params ? `<div class="history-detail-label">ПАРАМЕТРЫ</div><pre>${params}</pre>` : ""}
          ${result ? `<div class="history-detail-label">РЕЗУЛЬТАТ</div><pre>${result}</pre>` : ""}
        </details>
        <div class="tool-form-actions history-run-actions">
          <button type="button" class="btn btn-primary" data-action="open" data-tool="${escapeHtml(toolId)}">Открыть инструмент</button>
          <button type="button" class="btn btn-secondary" data-action="rerun" data-id="${id}" data-tool="${escapeHtml(toolId)}">Повторить запуск</button>
          <button type="button" class="btn btn-secondary" data-action="delete" data-id="${id}">Удалить запись</button>
        </div>
      </article>
    `;
  }

  function renderList() {
    const status = statusFilter.value;
    const tool = toolFilter.value;
    const filtered = allItems.filter(item =>
      (status === "all" || item.status === status) &&
      (tool === "all" || item.tool_id === tool)
    );
    renderMetrics(allItems);
    if (!filtered.length) {
      listEl.innerHTML = '<div class="history-empty">По выбранным фильтрам записей нет.</div>';
    } else {
      listEl.innerHTML = filtered.map(renderItem).join("");
    }
    setStatus(`Показано ${filtered.length} из ${allItems.length} операций`);
  }

  async function load() {
    setStatus("Загрузка журнала…", true);
    listEl.innerHTML = "";
    try {
      const response = await fetch(`${API}/history?limit=50`);
      if (!response.ok) throw new Error("Не удалось получить журнал операций");
      const data = await response.json();
      allItems = Array.isArray(data) ? data : [];
      const tools = [...new Set(allItems.map(item => item.tool_id).filter(Boolean))].sort();
      const selected = toolFilter.value;
      toolFilter.innerHTML = '<option value="all">Все инструменты</option>' +
        tools.map(tool => `<option value="${escapeHtml(tool)}">${escapeHtml(tool)}</option>`).join("");
      toolFilter.value = tools.includes(selected) ? selected : "all";
      renderList();
    } catch (error) {
      listEl.innerHTML = `<div class="history-empty is-error">${escapeHtml(error.message || "Ошибка загрузки")}</div>`;
      setStatus("Ошибка загрузки журнала");
    } finally {
      statusEl.classList.remove("is-loading");
    }
  }

  btnRefresh.addEventListener("click", load);
  statusFilter.addEventListener("change", renderList);
  toolFilter.addEventListener("change", renderList);

  btnClear.addEventListener("click", async () => {
    if (!confirm("Удалить все записи журнала операций?")) return;
    btnClear.disabled = true;
    setStatus("Очищаю журнал…", true);
    try {
      const response = await fetch(`${API}/history/clear`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.success) throw new Error(data.error || "Не удалось очистить журнал");
      await load();
    } catch (error) {
      setStatus(error.message || "Ошибка очистки");
    } finally {
      btnClear.disabled = false;
      statusEl.classList.remove("is-loading");
    }
  });

  listEl.addEventListener("click", async event => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const action = button.dataset.action;
    const id = button.dataset.id;
    const toolId = (button.dataset.tool || "").trim();
    const rootToolId = DOMAIN_TOOLS_IDS.includes(toolId)
      ? "domain-tools"
      : USERNAME_TOOLS_IDS.includes(toolId) ? "username-tools" : toolId;

    if (action === "delete") {
      button.disabled = true;
      try {
        const response = await fetch(`${API}/history/${encodeURIComponent(id)}`, { method: "DELETE" });
        const data = await response.json().catch(() => ({}));
        if (!response.ok || !data.success) throw new Error("Не удалось удалить запись");
      } catch (error) {
        setStatus(error.message || "Ошибка удаления");
      }
      await load();
      return;
    }

    if (action === "open") {
      if (rootToolId) window.location.hash = rootToolId;
      return;
    }

    if (action === "rerun") {
      button.disabled = true;
      setStatus("Повторный запуск…", true);
      try {
        const item = allItems.find(entry => String(entry.id) === String(id));
        const response = await fetch(`${API}/tools/${encodeURIComponent(toolId)}/run`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(item?.params || {}),
        });
        const output = await response.json().catch(() => ({}));
        if (!response.ok || output.success === false) throw new Error(output.error || "Ошибка запуска");
        await load();
        setStatus("Запуск выполнен. Журнал обновлён.");
      } catch (error) {
        setStatus(error.message || "Ошибка запуска");
      } finally {
        button.disabled = false;
        statusEl.classList.remove("is-loading");
      }
    }
  });

  load();
}
