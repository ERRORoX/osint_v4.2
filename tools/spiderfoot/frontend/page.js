(() => {
  const $ = (id) => document.getElementById(id);
  const state = { scanId: null, offset: 0, limit: 250, eventCount: 0, catalog: null, pollTimer: null, active: false };
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[ch]);
  const pretty = (value) => {
    if (value == null) return "";
    if (typeof value === "string") return value;
    try { return JSON.stringify(value, null, 2); } catch (_) { return String(value); }
  };
  async function api(path, options = {}) {
    const response = await fetch("/api/spiderfoot" + path, {
      cache: "no-store",
      headers: { "Accept": "application/json", ...(options.body ? { "Content-Type": "application/json" } : {}) },
      ...options
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.success === false) {
      const error = new Error(data.error || ("HTTP " + response.status));
      error.payload = data;
      throw error;
    }
    return data;
  }
  function message(text, kind = "") {
    $("sf-message").textContent = text || "";
    $("sf-message").className = "sf-message " + kind;
  }
  function showSetup(data) {
    if (!data || !data.setup_required) return;
    $("sf-setup").hidden = false;
    $("sf-setup-detail").textContent = data.detail || data.error || "Установите зависимости SpiderFoot.";
  }
  async function loadCatalog() {
    try {
      const data = await api("/catalog");
      state.catalog = data;
      $("sf-module-total").textContent = data.module_count ?? data.modules.length;
      $("sf-type-total").textContent = data.event_type_count ?? data.event_types.length;
      $("sf-module-count").textContent = data.module_count + " модулей доступно";
      $("sf-engine-state").innerHTML = '<span class="sf-dot"></span><span>Движок готов · без отдельного сервера</span>';
      const select = $("sf-modules");
      select.innerHTML = data.modules.map((item) => '<option value="' + esc(item.id) + '">' + esc(item.id) + ' — ' + esc(item.description) + '</option>').join("");
    } catch (error) {
      $("sf-engine-state").innerHTML = '<span class="sf-dot" style="background:#ff687a"></span><span>Требуется настройка движка</span>';
      $("sf-module-count").textContent = "Каталог недоступен";
      showSetup(error.payload || {});
      message(error.message, "error");
    }
  }
  function selectedModules() {
    return Array.from($("sf-modules").selectedOptions).map((option) => option.value);
  }
  function renderSummary(scan) {
    const summary = scan.summary || {};
    $("sf-events-count").textContent = scan.event_count ?? summary.events ?? 0;
    $("sf-types-count").textContent = summary.unique_types ?? Object.keys(summary.by_type || {}).length;
    $("sf-modules-count").textContent = summary.unique_modules ?? 0;
    const start = scan.started_at ? new Date(scan.started_at).getTime() : 0;
    const end = scan.finished_at ? new Date(scan.finished_at).getTime() : Date.now();
    $("sf-elapsed").textContent = start ? Math.max(0, Math.round((end - start) / 1000)) + " с" : "—";
    const running = ["running", "stopping"].includes(scan.status);
    $("sf-progress").classList.toggle("is-running", running);
    $("sf-progress-bar").style.width = scan.status === "completed" ? "100%" :
      (scan.status === "queued" ? "12%" : (running ? "30%" : "0%"));
    const labels = { queued: "В очереди", running: "Выполняется", stopping: "Останавливается", completed: "Завершено", failed: "Ошибка", cancelled: "Остановлено" };
    $("sf-scan-state").textContent = labels[scan.status] || scan.status || "—";
    $("sf-stop").disabled = !["queued", "running", "stopping"].includes(scan.status);
    $("sf-start").disabled = ["queued", "running", "stopping"].includes(scan.status);
    $("sf-export-json").disabled = !["completed", "failed", "cancelled"].includes(scan.status);
    $("sf-import-graph").disabled = scan.status !== "completed";
    $("sf-export-csv").disabled = !["completed", "failed", "cancelled"].includes(scan.status);
    state.active = ["queued", "running", "stopping"].includes(scan.status);
  }
  function renderEvents(events, scan) {
    const body = $("sf-events");
    if (!events.length) {
      body.innerHTML = '<tr><td colspan="4" class="sf-empty">' +
        (scan.status === "running" ? "Сканирование выполняется. Ожидаются события…" : "Для этой страницы нет событий.") +
        '</td></tr>';
      return;
    }
    body.innerHTML = events.map((event) => {
      const data = pretty(event.data);
      const sourceData = pretty(event.source_data);
      const details = sourceData ? '<details><summary>Исходные данные</summary><pre>' + esc(sourceData) + '</pre></details>' : "";
      return '<tr><td class="sf-type">' + esc(event.type) + '</td><td><div class="sf-data">' + esc(data) + '</div>' + details + '</td><td class="sf-source">' + esc(event.source) + '</td><td class="sf-module">' + esc(event.module) + '</td></tr>';
    }).join("");
  }
  function renderRange() {
    const start = state.eventCount ? state.offset + 1 : 0;
    const end = Math.min(state.offset + state.limit, state.eventCount);
    $("sf-result-range").textContent = state.eventCount ? start + "–" + end + " из " + state.eventCount : "Нет результатов";
    $("sf-page-label").textContent = "Страница " + (Math.floor(state.offset / state.limit) + 1);
    $("sf-prev").disabled = state.offset <= 0;
    $("sf-next").disabled = state.offset + state.limit >= state.eventCount;
  }
  async function loadScan(scanId, offset = 0) {
    const data = await api("/scans/" + encodeURIComponent(scanId) + "?offset=" + offset + "&limit=" + state.limit);
    const scan = data.scan;
    state.scanId = scan.id;
    state.offset = offset;
    state.eventCount = scan.event_count || 0;
    renderSummary(scan);
    renderEvents(scan.events || [], scan);
    renderRange();
    if (scan.error) message(scan.error, scan.status === "failed" ? "error" : "");
    if (["completed", "failed", "cancelled"].includes(scan.status)) {
      if (state.pollTimer) clearInterval(state.pollTimer);
      state.pollTimer = null;
      await loadHistory();
      if (scan.status === "completed") message("Сканирование завершено. Найдено событий: " + state.eventCount + ".", "success");
    }
    return scan;
  }
  async function loadHistory() {
    try {
      const data = await api("/scans?limit=40");
      const list = $("sf-history");
      if (!data.scans.length) {
        list.innerHTML = '<div class="sf-empty">История пока пуста.</div>';
        return;
      }
      list.innerHTML = data.scans.map((scan) => {
        const date = scan.created_at ? new Date(scan.created_at).toLocaleString() : "—";
        const count = scan.event_count || 0;
        const label = { queued: "В очереди", running: "Выполняется", stopping: "Останавливается", completed: "Завершено", failed: "Ошибка", cancelled: "Остановлено" }[scan.status] || scan.status;
        return '<article class="sf-history-item"><div><div class="sf-history-target">' + esc(scan.target) + '</div><div class="sf-history-meta">' + esc(date) + ' · ' + esc(label) + ' · ' + esc(scan.profile || "custom") + '</div></div><span class="sf-history-count">' + count + ' событий</span><button type="button" data-open-scan="' + esc(scan.id) + '">Открыть</button></article>';
      }).join("");
      list.querySelectorAll("[data-open-scan]").forEach((button) => button.addEventListener("click", async () => {
        try {
          if (state.pollTimer) clearInterval(state.pollTimer);
          const scan = await loadScan(button.dataset.openScan, 0);
          if (["queued", "running", "stopping"].includes(scan.status)) startPolling(scan.id);
        } catch (error) { message(error.message, "error"); }
      }));
    } catch (error) {
      $("sf-history").innerHTML = '<div class="sf-empty">Не удалось загрузить историю.</div>';
    }
  }
  function startPolling(scanId) {
    if (state.pollTimer) clearInterval(state.pollTimer);
    state.pollTimer = setInterval(async () => {
      try {
        const scan = await loadScan(scanId, 0);
        if (!["queued", "running", "stopping"].includes(scan.status) && state.pollTimer) {
          clearInterval(state.pollTimer); state.pollTimer = null;
        }
      } catch (error) { message(error.message, "error"); }
    }, 2500);
  }
  $("sf-toggle-modules").addEventListener("click", () => {
    const picker = $("sf-module-picker");
    picker.hidden = !picker.hidden;
    $("sf-toggle-modules").setAttribute("aria-expanded", String(!picker.hidden));
    $("sf-toggle-modules").textContent = picker.hidden ? "＋ Выбрать конкретные модули" : "− Скрыть выбор модулей";
  });
  $("sf-module-search").addEventListener("input", () => {
    const query = $("sf-module-search").value.trim().toLowerCase();
    Array.from($("sf-modules").options).forEach((option) => {
      option.hidden = query && !option.textContent.toLowerCase().includes(query);
    });
  });
  $("sf-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!$("sf-authorized").checked) return;
    const payload = {
      target: $("sf-target").value.trim(),
      profile: $("sf-profile").value,
      modules: selectedModules(),
      max_threads: Number($("sf-threads").value),
      timeout: 3600
    };
    $("sf-start").disabled = true;
    message("Передача задания движку SpiderFoot…");
    try {
      const data = await api("/scans", { method: "POST", body: JSON.stringify(payload) });
      state.scanId = data.scan.id;
      state.offset = 0;
      state.eventCount = 0;
      renderSummary(data.scan);
      renderEvents([], data.scan);
      renderRange();
      message("Сканирование запущено внутри OSINT Panel.", "success");
      startPolling(data.scan.id);
      await loadHistory();
    } catch (error) {
      showSetup(error.payload || {});
      message(error.message, "error");
      $("sf-start").disabled = false;
    }
  });
  $("sf-stop").addEventListener("click", async () => {
    if (!state.scanId) return;
    $("sf-stop").disabled = true;
    try {
      await api("/scans/" + encodeURIComponent(state.scanId) + "/stop", { method: "POST", body: "{}" });
      message("Отправлена команда остановки.");
    } catch (error) { message(error.message, "error"); }
  });
  $("sf-prev").addEventListener("click", () => {
    if (state.scanId && state.offset >= state.limit) loadScan(state.scanId, state.offset - state.limit).catch((e) => message(e.message, "error"));
  });
  $("sf-next").addEventListener("click", () => {
    if (state.scanId && state.offset + state.limit < state.eventCount) loadScan(state.scanId, state.offset + state.limit).catch((e) => message(e.message, "error"));
  });
  $("sf-result-search").addEventListener("input", async () => {
    const query = $("sf-result-search").value.trim().toLowerCase();
    if (!state.scanId) return;
    try {
      const data = await api("/scans/" + encodeURIComponent(state.scanId) + "?offset=0&limit=500");
      const scan = data.scan;
      const filtered = (scan.events || []).filter((event) => [event.type, pretty(event.data), event.source, event.module].join(" ").toLowerCase().includes(query));
      renderEvents(filtered.slice(0, 250), scan);
      $("sf-result-range").textContent = query ? filtered.length + " совпадений (первые 250)" : "1–" + Math.min(250, scan.event_count) + " из " + scan.event_count;
    } catch (error) { message(error.message, "error"); }
  });
  function download(format) {
    if (!state.scanId) return;
    window.location.href = "/api/spiderfoot/scans/" + encodeURIComponent(state.scanId) + "/export?format=" + format;
  }
  $("sf-import-graph").addEventListener("click", async () => {
    if (!state.scanId || $("sf-import-graph").disabled) return;
    const button = $("sf-import-graph");
    button.disabled = true;
    message("Подготовка сущностей и связей для графа…");
    try {
      const data = await api("/scans/" + encodeURIComponent(state.scanId) + "/graph-import", {
        method: "POST", body: "{}"
      });
      if (data.imported) {
        message("Импорт завершён: добавлено " + data.nodes_added + " новых узлов и " +
          data.edges_added + " связей; объединено с существующими: " +
          data.nodes_merged + " узлов, " + data.edges_merged + " связей. Откройте главную страницу — карта связей обновится автоматически.", "success");
      } else {
        message(data.message || "Поддерживаемых сущностей не найдено.", "");
      }
    } catch (error) {
      message(error.message, "error");
    } finally {
      button.disabled = false;
    }
  });
    $("sf-export-json").addEventListener("click", () => download("json"));
  $("sf-export-csv").addEventListener("click", () => download("csv"));
  $("sf-refresh-history").addEventListener("click", loadHistory);

  Promise.all([loadCatalog(), loadHistory()]);
})();