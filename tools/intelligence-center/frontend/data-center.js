(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const profileOnlyMode = new URLSearchParams(window.location.search).has("company_id");
  if (profileOnlyMode) document.body.classList.add("dc-company-profile-mode");
  const safeStorage = {
    get(key, fallback = null) { try { return window.localStorage.getItem(key) ?? fallback; } catch (_) { return fallback; } },
    set(key, value) { try { window.localStorage.setItem(key, value); return true; } catch (_) { return false; } },
    remove(key) { try { window.localStorage.removeItem(key); return true; } catch (_) { return false; } },
  };
  const state = {
    overview: null,
    runs: [],
    runOffset: 0,
    hasMoreRuns: false,
    findings: [],
    sourceReports: [],
    assistantImports: [],
    attachments: [],
    cases: [],
    activeTab: "overview",
    query: "",
    searchResults: [],
    searchTotals: null,
    searchLoading: false,
    loading: false,
    storageHealth: null,
    selectedAttachments: new Set(),
    corporateCompanies: [],
    corporateCompaniesLoaded: false,
    corporateCompaniesLoading: false,
    selectedCorporateCompany: safeStorage.get("dc-selected-corporate-company") || null,
  };

  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));

  const formatNumber = (value) => new Intl.NumberFormat("ru-RU").format(Number(value || 0));
  const formatSize = (bytes) => {
    const size = Number(bytes || 0);
    if (size < 1024) return size + " Б";
    if (size < 1024 * 1024) return (size / 1024).toFixed(1) + " КБ";
    if (size < 1024 * 1024 * 1024) return (size / 1024 / 1024).toFixed(1) + " МБ";
    return (size / 1024 / 1024 / 1024).toFixed(2) + " ГБ";
  };
  const formatDate = (value) => {
    if (!value) return "—";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString("ru-RU");
  };
  const pretty = (value) => {
    try { return JSON.stringify(value ?? {}, null, 2); } catch (_) { return String(value); }
  };

  async function api(url, options = {}) {
    const controller = new AbortController();
    const timeoutMs = Math.max(1000, Math.min(Number(options.timeoutMs) || 20000, 60000));
    const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
    let response;
    try {
      response = await fetch(url, {
        ...options,
        headers: { Accept: "application/json", ...(options.headers || {}) },
        signal: options.signal || controller.signal,
      });
    } catch (error) {
      if (error && error.name === "AbortError") throw new Error("Сервер не ответил за " + Math.round(timeoutMs / 1000) + " секунд: " + url);
      throw error;
    } finally {
      window.clearTimeout(timeout);
    }
    let data = {};
    try { data = await response.json(); } catch (_) {}
    if (!response.ok) throw new Error(data.error || ("HTTP " + response.status));
    return data;
  }

  function setStatus(message, error = false) {
    const node = $("dc-status");
    if (!node) return;
    node.textContent = message || "";
    node.dataset.state = error ? "error" : "idle";
  }

  function setTab(tab) {
    if (tab === "partner-network") tab = "companies";
    state.activeTab = tab;
    safeStorage.set("dc-active-tab", tab);
    document.querySelectorAll("[data-dc-tab]").forEach((button) => {
      button.classList.toggle("is-active", button.dataset.dcTab === tab);
    });
    document.querySelectorAll("[data-dc-panel]").forEach((panel) => {
      panel.hidden = panel.dataset.dcPanel !== tab;
    });
    if (tab === "storage" && !state.storageHealth) checkStorage();
    if (tab === "companies" && !state.corporateCompaniesLoaded && !state.corporateCompaniesLoading) {
      loadCorporateCompanies().catch((error) => setStatus(error.message || "Не удалось загрузить реестр компаний.", true));
    }
  }

  document.querySelectorAll("[data-dc-tab]").forEach((button) => {
    button.addEventListener("click", () => setTab(button.dataset.dcTab));
  });

  function renderStats() {
    const counts = state.overview?.counts || {};
    const stats = [
      ["ЗАПУСКИ", counts.runs],
      ["РАССЛЕДОВАНИЯ", counts.investigations],
      ["НАХОДКИ", counts.findings],
      ["УЗЛЫ ГРАФА", counts.graph_nodes],
      ["МАТЕРИАЛЫ", Number(counts.evidence || 0) + Number(counts.attachments || 0)],
      ["РАЗМЕР БД", formatSize(state.overview?.database?.size_bytes)],
    ];
    $("dc-stats").innerHTML = stats.map(([label, value]) =>
      `<article class="dc-stat"><span>${esc(label)}</span><strong>${typeof value === "string" ? value : formatNumber(value)}</strong></article>`
    ).join("");

    const active = state.overview?.active_investigation;
    $("dc-active-case").textContent = active ? active.name : "Нет активного расследования";
    $("dc-active-case-name").textContent = active ? active.name : "Нет активного расследования";
    $("dc-active-meta").textContent = active
      ? `Обновлено: ${formatDate(active.updated_at)} · Узлов: ${formatNumber(active.node_count)} · Связей: ${formatNumber(active.edge_count)}`
      : "Создайте расследование, чтобы группировать результаты.";
    $("dc-db-meta").textContent = `${state.overview?.database?.engine || "SQLite"} · ${state.overview?.database?.path || "локальное хранилище"}`;
  }

  function runText(item) {
    return [
      item.tool_id, item.created_at, item.status, pretty(item.params), pretty(item.result), item.error
    ].join(" ").toLocaleLowerCase();
  }

  function renderRun(item) {
    const status = item.status === "success" ? "Успешно" : item.status === "error" ? "Ошибка" : "Неизвестно";
    const params = pretty(item.params);
    const result = item.result ? pretty(item.result) : "";
    return `
      <article class="dc-record">
        <div class="dc-record-head">
          <div><strong>${esc(item.tool_id || "Инструмент")}</strong><span class="dc-pill ${item.status === "success" ? "good" : item.status === "error" ? "bad" : ""}">${status}</span></div>
          <time>${esc(formatDate(item.created_at))}</time>
        </div>
        <div class="dc-record-meta">ID ${esc(item.id)} · Расследование: ${esc(item.investigation_id || "не указано")}</div>
        <details><summary>Исходные параметры и ответ</summary>
          <h4>ЗАПРОС / ПАРАМЕТРЫ</h4><pre>${esc(params)}</pre>
          ${result ? `<h4>ОТВЕТ ИНСТРУМЕНТА</h4><pre>${esc(result)}</pre>` : ""}
          ${item.error ? `<h4>ОШИБКА</h4><pre>${esc(item.error)}</pre>` : ""}
        </details>
      </article>`;
  }

  function renderFinding(item) {
    return `
      <article class="dc-record">
        <div class="dc-record-head"><strong>${esc(item.title || "Находка")}</strong><time>${esc(formatDate(item.observed_at))}</time></div>
        <div class="dc-value">${esc(item.value || "—")}</div>
        <div class="dc-record-meta">${esc(item.entity_type || item.category || "Данные")} · ${esc(item.source_name || item.module_id || "Источник не указан")}${item.confidence == null ? "" : " · Уверенность " + Math.round(item.confidence * 100) + "%"}${item.investigation_name ? " · " + esc(item.investigation_name) : ""}</div>
        ${item.summary ? `<p>${esc(item.summary)}</p>` : ""}
        ${item.source_url ? `<a href="${esc(item.source_url)}" target="_blank" rel="noopener noreferrer">Открыть источник</a>` : ""}
      </article>`;
  }

  async function imageDifferenceHash(item) {
    const url = "/api/data-center/attachments/" + encodeURIComponent(item.id) + "/download";
    try {
      const response = await fetch(url);
      if (!response.ok) return "";
      const bitmap = await createImageBitmap(await response.blob());
      const canvas = document.createElement("canvas");
      canvas.width = 9; canvas.height = 8;
      const context = canvas.getContext("2d", { willReadFrequently: true });
      context.drawImage(bitmap, 0, 0, 9, 8);
      bitmap.close?.();
      const pixels = context.getImageData(0, 0, 9, 8).data;
      let hash = "";
      for (let y = 0; y < 8; y++) {
        for (let x = 0; x < 8; x++) {
          const left = (y * 9 + x) * 4;
          const right = left + 4;
          const grayLeft = pixels[left] * .299 + pixels[left + 1] * .587 + pixels[left + 2] * .114;
          const grayRight = pixels[right] * .299 + pixels[right + 1] * .587 + pixels[right + 2] * .114;
          hash += grayLeft > grayRight ? "1" : "0";
        }
      }
      return hash;
    } catch (_) { return ""; }
  }

  function hashDistance(left, right) {
    let distance = 0;
    for (let i = 0; i < left.length; i++) if (left[i] !== right[i]) distance++;
    return distance;
  }

  async function groupAttachments(items) {
    const byId = new Map(items.map((item) => [String(item.id), item]));
    const children = new Map();
    const roots = [];
    for (const item of items) {
      const parentId = item.parent_attachment_id ? String(item.parent_attachment_id) : "";
      if (parentId && byId.has(parentId)) {
        if (!children.has(parentId)) children.set(parentId, []);
        children.get(parentId).push(item);
      } else {
        roots.push(item);
      }
    }

    // Legacy files have no lineage metadata. Only those records use visual deduplication.
    const legacyImages = roots.filter((item) =>
      !item.parent_attachment_id && String(item.media_type || "").startsWith("image/")
    ).slice(0, 80);
    const hashes = await Promise.all(legacyImages.map(async (item) =>
      [String(item.id), await imageDifferenceHash(item)]
    ));
    const hashById = new Map(hashes);
    const groups = [];
    const assigned = new Set();
    for (const item of roots) {
      if (assigned.has(String(item.id))) continue;
      const group = [item, ...(children.get(String(item.id)) || [])];
      assigned.add(String(item.id));
      const hash = hashById.get(String(item.id)) || "";
      if (hash) {
        for (const candidate of legacyImages) {
          const candidateId = String(candidate.id);
          if (assigned.has(candidateId)) continue;
          const candidateHash = hashById.get(candidateId) || "";
          if (candidateHash &&
              String(candidate.investigation_id || "") === String(item.investigation_id || "") &&
              hashDistance(hash, candidateHash) <= 5) {
            group.push(candidate, ...(children.get(candidateId) || []));
            assigned.add(candidateId);
          }
        }
      }
      groups.push(group.sort((left, right) =>
        String(left.relationship_type === "result" ? 1 : 0) -
        String(right.relationship_type === "result" ? 1 : 0) ||
        String(left.created_at).localeCompare(String(right.created_at))
      ));
    }
    return groups;
  }

  function updateAttachmentSelection() {
    const count = state.selectedAttachments.size;
    const label = $("dc-selection-count");
    if (label) label.textContent = count ? "Выбрано: " + count : "Ничего не выбрано";
    const remove = $("dc-delete-selected"); if (remove) remove.disabled = count === 0;
    const all = $("dc-select-all-files");
    if (all) { const ids = state.attachments.map((item) => String(item.id)); all.checked = ids.length > 0 && ids.every((id) => state.selectedAttachments.has(id)); all.indeterminate = ids.some((id) => state.selectedAttachments.has(id)) && !all.checked; }
  }
  async function deleteSelectedAttachments() {
    const ids = Array.from(state.selectedAttachments); if (!ids.length) return;
    if (!window.confirm("Удалить выбранные файлы (" + ids.length + ")? Это действие нельзя отменить.")) return;
    const button = $("dc-delete-selected"); button.disabled = true; setStatus("Удаляю выбранные файлы…");
    try { const result = await api("/api/data-center/attachments/bulk-delete", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ids }) }); state.selectedAttachments.clear(); await load(); setTab("attachments"); setStatus("Удалено файлов: " + formatNumber(result.deleted_count) + "."); }
    catch (error) { setStatus(error.message || "Не удалось удалить выбранные файлы.", true); }
    finally { button.disabled = false; updateAttachmentSelection(); }
  }

  async function renderAttachments() {
    const host = $("dc-attachments");
    if (!state.attachments.length) {
      host.innerHTML = '<div class="dc-empty">В архиве пока нет сохранённых файлов.</div>';
      updateAttachmentSelection();
      return;
    }
    host.innerHTML = '<div class="dc-empty">Связываю исходные файлы с результатами обработки…</div>';
    const groups = await groupAttachments(state.attachments);
    host.innerHTML = groups.map((group) => {
      const item = group[0];
      const results = group.filter((entry) => entry.id !== item.id);
      const name = item.original_name || "Файл";
      const downloadUrl = "/api/data-center/attachments/" + encodeURIComponent(item.id) + "/download";
      const isImage = String(item.media_type || "").startsWith("image/");
      const extension = (name.split(".").pop() || "FILE").slice(0, 5).toUpperCase();
      const preview = isImage
        ? '<a class="dc-attachment-preview" href="' + downloadUrl + '" target="_blank" rel="noopener" title="Открыть оригинал"><img src="' + downloadUrl + '" alt="' + esc(name) + '" loading="lazy"></a>'
        : '<div class="dc-attachment-preview"><span class="dc-attachment-file-icon">' + esc(extension) + '</span></div>';
      const related = results.length ? `
        <details class="dc-attachment-results">
          <summary>Показать результаты · ${results.length}</summary>
          <div class="dc-attachment-results-grid">
            ${results.map((variant, index) => {
              const variantUrl = "/api/data-center/attachments/" + encodeURIComponent(variant.id) + "/download";
              const variantImage = String(variant.media_type || "").startsWith("image/");
              const variantName = variant.original_name || "Результат";
              const variantPreview = variantImage
                ? '<a class="dc-result-preview" href="' + variantUrl + '" target="_blank" rel="noopener"><img src="' + variantUrl + '" alt="' + esc(variantName) + '" loading="lazy"></a>'
                : '<div class="dc-result-preview dc-result-file">' + esc((variantName.split(".").pop() || "FILE").slice(0, 5).toUpperCase()) + '</div>';
              return `<article class="dc-result-tile">
                <label class="dc-select-file"><input type="checkbox" data-select-attachment="${esc(variant.id)}" ${state.selectedAttachments.has(String(variant.id)) ? "checked" : ""}><span>Выбрать</span></label>
                ${variantPreview}
                <div class="dc-result-body">
                  <strong>${esc(variantName)}</strong>
                  <small>${esc(variant.source_tool || "Инструмент")} · ${esc(formatDate(variant.created_at))}</small>
                  <small>${formatSize(variant.size_bytes)} · ${esc(variant.relationship_type === "result" ? "Результат обработки" : "Связанный файл")}</small>
                  <div class="dc-attachment-actions">
                    <a class="dc-btn secondary" href="${variantUrl}" ${variantImage ? 'target="_blank" rel="noopener"' : "download"}>Открыть</a>
                    <button class="dc-btn secondary" type="button" data-delete-attachment="${esc(variant.id)}">Удалить</button>
                  </div>
                </div>
              </article>`;
            }).join("")}
          </div>
        </details>` : "";
      return `
        <article class="dc-attachment-card">
          <label class="dc-select-file dc-select-root"><input type="checkbox" data-select-attachment="${esc(item.id)}" ${state.selectedAttachments.has(String(item.id)) ? "checked" : ""}><span>Выбрать</span></label>
          ${preview}
          <div class="dc-attachment-body">
            <strong class="dc-attachment-title">${esc(name)}</strong>
            <time class="dc-attachment-date">${esc(formatDate(item.created_at))}</time>
            <div class="dc-attachment-meta">${esc(item.media_type || "Тип не указан")} · ${formatSize(item.size_bytes)}<br>Источник: ${esc(item.source_tool || "Не указан")}<br>Расследование: ${esc(item.investigation_name || "Без расследования")}</div>
            <div class="dc-attachment-hash" title="SHA-256">${esc(item.sha256 || "SHA-256 не указан")}</div>
            ${related}
            <div class="dc-attachment-actions">
              ${isImage ? '<a class="dc-btn secondary" href="' + downloadUrl + '" target="_blank" rel="noopener">Открыть оригинал</a>' : '<a class="dc-btn secondary" href="' + downloadUrl + '" download>Скачать</a>'}
              <button class="dc-btn secondary" type="button" data-delete-attachment="${esc(item.id)}">Удалить</button>
            </div>
          </div>
        </article>`;
    }).join("");
    updateAttachmentSelection();
  }

  function renderCases() {
    const host = $("dc-cases");
    if (!state.cases.length) {
      host.innerHTML = '<div class="dc-empty">Расследований пока нет.</div>';
      return;
    }
    host.innerHTML = state.cases.map((item) => `
      <article class="dc-case ${item.id === state.overview?.active_investigation_id ? "active" : ""}">
        <div><strong>${esc(item.name)}</strong><small>${esc(formatDate(item.updated_at))}</small>
          <div class="dc-record-meta">Узлов: ${formatNumber(item.node_count)} · Связей: ${formatNumber(item.edge_count)}</div>
        </div>
        <div class="dc-case-actions">
          ${item.id === state.overview?.active_investigation_id
            ? '<span class="dc-pill good">Активно</span>'
            : `<button class="dc-btn secondary" data-activate-case="${esc(item.id)}">Открыть</button>`}
        </div>
      </article>`).join("");
  }

  function renderRuns() {
    const query = state.query.trim().toLocaleLowerCase();
    const items = state.runs.filter((item) => !query || runText(item).includes(query));
    $("dc-runs").innerHTML = items.length
      ? items.map(renderRun).join("")
      : '<div class="dc-empty">По запросу ничего не найдено.</div>';
    $("dc-run-count").textContent = `Показано ${items.length} из ${state.runs.length}`;
    $("dc-runs-more").style.display = state.hasMoreRuns ? "flex" : "none";
  }

  function renderFindings() {
    const query = state.query.trim().toLocaleLowerCase();
    const items = state.findings.filter((item) =>
      !query || [item.title, item.value, item.summary, item.source_name, item.module_id, item.entity_type]
        .some((value) => String(value || "").toLocaleLowerCase().includes(query))
    );
    $("dc-findings").innerHTML = items.length
      ? items.map(renderFinding).join("")
      : '<div class="dc-empty">В архиве нет подходящих находок.</div>';
    $("dc-finding-count").textContent = `Показано ${items.length} из ${state.findings.length}`;
  }

  function renderSearchResults() {
    const results = state.searchResults || [];
    const totals = state.searchTotals || {};
    $("dc-search-count").textContent = "Найдено: " + formatNumber(results.length);
    $("dc-search-summary").innerHTML =
      '<span class="dc-search-chip">История: ' + formatNumber(totals.runs) + '</span>' +
      '<span class="dc-search-chip">Находки: ' + formatNumber(totals.findings) + '</span>' +
      '<span class="dc-search-chip">Файлы: ' + formatNumber(totals.attachments) + '</span>' +
      '<span class="dc-search-chip">Текст файлов: ' + formatNumber(totals.document_text) + '</span>' +
      '<span class="dc-search-chip">Расследования: ' + formatNumber(totals.investigations) + '</span>' +
      '<span class="dc-search-chip">Узлы графа: ' + formatNumber(totals.graph_nodes) + '</span>';
    $("dc-search-results").innerHTML = results.length ? results.map((item) => {
      const matches = (item.matches || []).map((match) =>
        '<div class="dc-search-match"><code>' + esc(match.field) + '</code> · ' + esc(match.excerpt) + '</div>'
      ).join("");
      const kind = ({run:"Запуск",finding:"Находка",attachment:"Файл",document_text:"Текст файла",investigation:"Расследование",graph_node:"Узел графа"})[item.type] || "Запись";
      const detail = item.type === "run"
        ? '<details><summary>Параметры и ответ</summary>' +
          (item.params_preview ? '<h4>ПАРАМЕТРЫ</h4><pre>' + esc(item.params_preview) + '</pre>' : '') +
          (item.result_preview ? '<h4>ОТВЕТ</h4><pre>' + esc(item.result_preview) + '</pre>' : '') + '</details>'
        : '<div class="dc-value">' + esc(item.value || '') + '</div>';
      const target = item.type === "attachment" ? "attachments" : item.type === "finding" ? "findings" : item.type === "run" ? "runs" : "cases";
      const action = item.investigation_id
        ? '<div class="dc-search-actions"><button class="dc-btn secondary" data-search-open-case="' + esc(item.investigation_id) + '" data-search-target="' + target + '">Открыть расследование</button></div>'
        : '';
      return '<article class="dc-record"><div class="dc-record-head"><div><strong>' + esc(item.title || "Запись") + '</strong><span class="dc-pill">' + kind + '</span></div><time>' + esc(formatDate(item.created_at || item.observed_at)) + '</time></div>' +
        '<div class="dc-record-meta">' + esc(item.investigation_name || "Без расследования") + '</div>' + matches + detail + action + '</article>';
    }).join("") : '<div class="dc-empty">Совпадений не найдено.</div>';
  }

  async function globalSearch() {
    const query = $("dc-query").value.trim();
    if (query.length < 2) { setStatus("Введите не менее двух символов.", true); return; }
    const button = $("dc-search-submit");
    button.disabled = true;
    setTab("search");
    $("dc-search-results").innerHTML = '<div class="dc-empty">Поиск по всей базе…</div>';
    setStatus("Ищу по всей локальной базе…");
    try {
      const data = await api("/api/data-center/search?q=" + encodeURIComponent(query) + "&limit=100");
      state.searchResults = Array.isArray(data.results) ? data.results : [];
      state.searchTotals = data.totals || {};
      renderSearchResults();
      setStatus("Поиск завершён: " + formatNumber(data.count) + " совпадений.");
    } catch (error) {
      state.searchResults = [];
      state.searchTotals = null;
      renderSearchResults();
      setStatus(error.message || "Ошибка поиска.", true);
    } finally {
      button.disabled = false;
    }
  }

  function renderOverview() {
    const recent = [...state.runs].sort((a, b) => String(b.created_at).localeCompare(String(a.created_at))).slice(0, 6);
    $("dc-recent").innerHTML = recent.length
      ? recent.map((item) => `
        <div class="dc-recent-row"><span>${esc(item.tool_id)}</span><small>${esc(formatDate(item.created_at))}</small><b class="dc-dot ${item.status === "success" ? "good" : item.status === "error" ? "bad" : ""}"></b></div>
      `).join("")
      : '<div class="dc-empty compact">Запусков пока нет.</div>';
    renderCases();
  }

  async function checkStorage() {
    const status = $("dc-storage-status");
    if (!status) return;
    const button = $("dc-health-check");
    if (button) button.disabled = true;
    status.textContent = "Проверяю целостность SQLite и локальные файлы…";
    try {
      const data = await api("/api/data-center/health");
      state.storageHealth = data;
      const integrity = $("dc-storage-integrity");
      integrity.textContent = data.integrity === "ok" ? "OK" : String(data.integrity || "Ошибка");
      integrity.dataset.state = data.integrity === "ok" ? "good" : "bad";
      $("dc-storage-db-size").textContent = formatSize(data.database_size_bytes);
      $("dc-storage-files").textContent = formatNumber(data.evidence_file_count);
      $("dc-storage-file-size").textContent = formatSize(data.evidence_size_bytes);
      $("dc-storage-tables").textContent = formatNumber(data.table_count);
      $("dc-storage-records").textContent = formatNumber(data.record_count);
      status.textContent = data.integrity === "ok"
        ? "Проверка завершена. Ошибок целостности SQLite не обнаружено."
        : "Проверка завершена: SQLite сообщил о проблеме — " + String(data.integrity);
    } catch (error) {
      state.storageHealth = null;
      status.textContent = error.message || "Не удалось проверить хранилище.";
    } finally {
      if (button) button.disabled = false;
    }
  }

  async function reindexStorage() {
    const button = $("dc-reindex");
    const status = $("dc-storage-status");
    button.disabled = true;
    status.textContent = "Переиндексирую сохранённые документы и фотографии…";
    try {
      const data = await api("/api/data-center/reindex", { method: "POST" });
      const errors = Number(data.errors || 0);
      status.textContent = "Переиндексация завершена: обработано " +
        formatNumber(data.processed || 0) + " файлов; ошибок: " + formatNumber(errors) + ".";
      state.storageHealth = null;
      await checkStorage();
      status.textContent = "Переиндексация завершена: обработано " +
        formatNumber(data.processed || 0) + " файлов; ошибок: " + formatNumber(errors) + ".";
    } catch (error) {
      status.textContent = error.message || "Не удалось выполнить переиндексацию.";
    } finally {
      button.disabled = false;
    }
  }

  function renderSourceReports() {
    const host = $("dc-source-reports");
    if (!host) return;
    host.replaceChildren();
    if (!state.sourceReports.length) {
      const empty = document.createElement("div");
      empty.className = "dc-empty";
      empty.textContent = "Пока нет сохранённых метаданных источников.";
      host.append(empty);
      return;
    }
    state.sourceReports.forEach((item) => {
      const card = document.createElement("article");
      card.className = "dc-record";
      const title = document.createElement("strong");
      title.textContent = item.report_title + " · " + item.source_name;
      const meta = document.createElement("div");
      meta.className = "dc-record-meta";
      meta.textContent = "Статус: " + (item.status === "unverified" ? "Не проверено" : item.status) +
        " · Записей по отчёту: " + formatNumber(item.reported_record_count) +
        " · Наборов: " + formatNumber(item.reported_dataset_count) +
        " · " + formatDate(item.created_at);
      const datasets = document.createElement("p");
      datasets.textContent = (item.datasets || []).map((x) => x.name + (x.year ? " (" + x.year + ")" : "")).join(" · ");
      const types = document.createElement("p");
      types.className = "dc-muted";
      types.textContent = "Типы идентификаторов в отчёте: " + (item.identifier_types || []).join(", ");
      const privacy = document.createElement("p");
      privacy.className = "dc-muted";
      privacy.textContent = item.privacy_note || "Сохранены только метаданные.";
      card.append(title, meta, datasets, types, privacy);
      host.append(card);
    });
  }

  async function addFloeIntelReport() {
    const button = $("dc-add-floeintel");
    if (state.sourceReports.some((item) => item.source_name === "FloeIntel" && item.report_title === "Breach export · 29.11.2026")) {
      setStatus("Метаданные этого отчёта FloeIntel уже добавлены.");
      return;
    }
    button.disabled = true;
    try {
      await api("/api/source-reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_name: "FloeIntel",
          report_title: "Breach export · 29.11.2026",
          reported_record_count: 4,
          reported_dataset_count: 4,
          datasets: [
            { name: "Ok.ru", year: "2024" },
            { name: "SberSpasibo", year: "2023" },
            { name: "Vk Parsing", year: "2021" },
            { name: "MoscowCOVID", year: "2020" }
          ],
          identifier_types: ["email", "phone", "username", "name", "location"]
        })
      });
      await loadSourceReports();
      setTab("sources");
      setStatus("Метаданные FloeIntel сохранены. Персональные значения не импортировались.");
    } catch (error) {
      setStatus(error.message || "Не удалось сохранить метаданные источника.", true);
    } finally {
      button.disabled = false;
    }
  }

  function renderAssistantImports() {
    const host = $("dc-assistant-import-list");
    if (!host) return;
    host.replaceChildren();
    if (!state.assistantImports.length) {
      const empty = document.createElement("div");
      empty.className = "dc-empty";
      empty.textContent = "Импортов пока нет.";
      host.append(empty);
      return;
    }
    state.assistantImports.forEach((item) => {
      const card = document.createElement("article");
      card.className = "dc-record";
      const title = document.createElement("strong");
      title.textContent = item.title || "Импорт из ChatGPT";
      const meta = document.createElement("div");
      meta.className = "dc-record-meta";
      meta.textContent = (item.source || "ChatGPT") + " · " + formatNumber(item.record_count) + " записей · " + formatDate(item.created_at);
      const hash = document.createElement("div");
      hash.className = "dc-muted";
      hash.textContent = "SHA-256: " + (item.payload_sha256 || "");
      const open = document.createElement("button");
      open.type = "button";
      open.className = "dc-btn secondary";
      open.dataset.openAssistantImport = item.id;
      open.textContent = "Просмотреть записи и искать";
      card.append(title, meta, hash, open);
      host.append(card);
    });
  }

  async function openAssistantImport(importId) {
    const host = $("dc-assistant-import-records");
    if (!host) return;
    host.textContent = "Загружаю записи пакета…";
    try {
      const item = await api("/api/assistant-imports/" + encodeURIComponent(importId));
      const records = Array.isArray(item.records) ? item.records : [];
      host.dataset.importId = importId;
      host._records = records;
      host.innerHTML = '<div class="dc-toolbar"><input class="dc-search" id="dc-assistant-record-query" type="search" placeholder="Поиск по ФИО, телефону или тексту внутри импорта"><button class="dc-btn primary" type="button" data-process-assistant-import>Автоматически разобрать весь файл</button><span class="dc-count">' + formatNumber(records.length) + ' записей</span></div><div class="dc-list" id="dc-assistant-record-results"></div>';
      renderAssistantImportRecords("");
    } catch (error) {
      host.textContent = error.message || "Не удалось открыть импорт.";
    }
  }

  function renderAssistantImportRecords(query) {
    const host = $("dc-assistant-import-records");
    const results = $("dc-assistant-record-results");
    if (!host || !results) return;
    const records = host._records || [];
    const needle = String(query || "").trim().toLocaleLowerCase();
    const matched = records.map((record, index) => ({record, index}))
      .filter(({record}) => !needle || JSON.stringify(record).toLocaleLowerCase().includes(needle));
    results.replaceChildren();
    if (!matched.length) {
      const empty = document.createElement("div");
      empty.className = "dc-empty";
      empty.textContent = "Совпадений нет. Попробуй изменить ФИО или номер.";
      results.append(empty);
      return;
    }
    matched.slice(0, 300).forEach(({record, index}) => {
      const data = record && record.data && typeof record.data === "object" ? record.data : {};
      const name = data.full_name || data.fio || data.person_name || data.name || "";
      const phone = data.phone || data.mobile || data.telephone || "";
      const preview = data.text || record.text || JSON.stringify(data);
      const card = document.createElement("article");
      card.className = "dc-record";
      const heading = document.createElement("strong");
      heading.textContent = name || ("Запись #" + (index + 1) + (record.page ? " · страница " + record.page : ""));
      const meta = document.createElement("div");
      meta.className = "dc-record-meta";
      meta.textContent = [record.category || "Данные", phone ? "Телефон: " + phone : "", record.source || itemSource(host)].filter(Boolean).join(" · ");
      const body = document.createElement("p");
      body.className = "dc-muted";
      body.textContent = String(preview || "").slice(0, 1400);
      const action = document.createElement("button");
      action.type = "button";
      action.className = "dc-btn secondary";
      action.dataset.addImportRecord = String(index);
      action.textContent = "Добавить в Базу людей";
      card.append(heading, meta, body, action);
      results.append(card);
    });
    if (matched.length > 300) {
      const note = document.createElement("div");
      note.className = "dc-muted";
      note.textContent = "Показаны первые 300 совпадений. Уточни запрос для сужения списка.";
      results.append(note);
    }
  }

  function itemSource(host) {
    return host.dataset.importSource || "Импорт";
  }

  async function addAssistantImportRecord(importId, recordIndex, button) {
    const host = $("dc-assistant-import-records");
    const record = (host && host._records || [])[recordIndex] || {};
    const data = record.data && typeof record.data === "object" ? record.data : {};
    let fullName = data.full_name || data.fio || data.person_name || data.name || "";
    if (!fullName) {
      fullName = window.prompt("Введи ФИО для нового профиля (проверь его по исходному документу):") || "";
    }
    if (!fullName.trim()) return;
    button.disabled = true;
    try {
      const result = await api("/api/assistant-imports/" + encodeURIComponent(importId), {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({record_index: recordIndex, full_name: fullName.trim()})
      });
      button.textContent = "Добавлено · ID " + result.person_id;
      button.disabled = true;
      setStatus("Профиль «" + result.full_name + "» добавлен в Базу людей. Поиск по ФИО теперь должен его находить.");
    } catch (error) {
      button.disabled = false;
      setStatus(error.message || "Не удалось добавить профиль.", true);
    }
  }

  async function loadAssistantImports() {
    const data = await api("/api/assistant-imports?limit=100");
    state.assistantImports = Array.isArray(data.items) ? data.items : [];
    renderAssistantImports();
    const recordsHost = $("dc-assistant-import-records");
    if (recordsHost) recordsHost.replaceChildren();
  }

  async function importAssistantPackage() {
    const input = $("dc-assistant-import-file");
    const status = $("dc-assistant-import-status");
    const button = $("dc-assistant-import-submit");
    const file = input.files && input.files[0];
    if (!file) { status.textContent = "Сначала выбери JSON-файл, подготовленный ChatGPT."; return; }
    if (file.size > 2000000) { status.textContent = "Файл превышает ограничение 2 МБ."; return; }
    button.disabled = true;
    status.textContent = "Проверяю и сохраняю пакет в локальную базу…";
    try {
      const packageData = JSON.parse(await file.text());
      const result = await api("/api/assistant-imports", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(packageData) });
      input.value = "";
      await loadAssistantImports();
      const auto = result.auto_import || {};
      status.textContent = "Импорт: " + formatNumber(result.import && result.import.record_count) +
        " записей · в Базу людей добавлено: " + formatNumber(auto.created) +
        " · дополнено существующих: " + formatNumber(auto.merged) +
        " · пропущено без достаточных полей: " + formatNumber(auto.skipped) +
        " · конфликтов телефонов: " + formatNumber((auto.conflicts || []).length) +
        (result.import && result.import.duplicate ? " · пакет уже был в архиве, записи проверены повторно." : ".");
      if (auto.conflicts && auto.conflicts.length) status.textContent += " Первый конфликт: " + auto.conflicts[0].reason;
    } catch (error) {
      status.textContent = error instanceof SyntaxError ? "Файл не является корректным JSON." : (error.message || "Не удалось импортировать пакет.");
    } finally { button.disabled = false; }
  }

  async function importAssistantPdf() {
    const input = $("dc-assistant-import-pdf-file");
    const status = $("dc-assistant-import-status");
    const button = $("dc-assistant-import-pdf-submit");
    const file = input.files && input.files[0];
    if (!file) { status.textContent = "Сначала выбери PDF-файл."; return; }
    if (file.size > 10 * 1024 * 1024) { status.textContent = "PDF превышает ограничение 10 МБ."; return; }
    if (!file.name.toLowerCase().endsWith(".pdf")) { status.textContent = "Выбери файл с расширением .pdf."; return; }
    button.disabled = true;
    status.textContent = "Извлекаю текст PDF и сохраняю его в локальную базу…";
    try {
      const form = new FormData();
      form.append("file", file, file.name);
      const result = await api("/api/assistant-imports/pdf", { method: "POST", body: form });
      input.value = "";
      await loadAssistantImports();
      const imported = result.import || {};
      const auto = result.auto_import || {};
      status.textContent = "PDF обработан: " + formatNumber(imported.record_count) +
        " текстовых фрагментов · найдено кандидатов: " + formatNumber(auto.candidates_found) +
        " · профилей создано: " + formatNumber(auto.created) +
        " · существующих дополнено: " + formatNumber(auto.merged) +
        " · пропущено: " + formatNumber(auto.skipped) +
        " · конфликтов телефонов: " + formatNumber((auto.conflicts || []).length) +
        " · страниц с текстом: " + formatNumber(result.pages_with_text) + "/" + formatNumber(result.pages_total) +
        " · распознано OCR: " + formatNumber(result.pages_with_ocr || 0) +
        (result.ocr_failed_pages ? " · ошибок OCR: " + formatNumber(result.ocr_failed_pages) : "") +
        (result.ocr_skipped_pages ? " · пропущено OCR по лимиту: " + formatNumber(result.ocr_skipped_pages) : "") +
        (imported.duplicate ? " · PDF уже был в архиве, контакты перепроверены." : ".");
      if (auto.conflicts && auto.conflicts.length) status.textContent += " Первый конфликт: " + auto.conflicts[0].reason;
      if (result.ocr_error) status.textContent += " OCR: " + result.ocr_error;
      if (!auto.candidates_found) status.textContent += " Текст PDF извлечён, но распознаватель не нашёл надёжных сочетаний ФИО и контактных данных. Проверь таблицы, качество скана и распознанный текст в архиве.";
      else if (!auto.created && !auto.merged) status.textContent += " Кандидаты найдены, но не сохранены. Проверь конфликты телефонов и совпадения с существующими профилями.";

    } catch (error) {
      status.textContent = error.message || "Не удалось импортировать PDF.";
    } finally { button.disabled = false; }
  }

  function downloadAssistantImportExample() {
    const example = { format: "osint-assistant-import", version: 1, source: "ChatGPT", title: "Пример импорта", records: [{ category: "note", data: { title: "Пример записи", text: "Здесь будут структурированные данные" }, source: "Пользовательский файл" }] };
    const blob = new Blob([JSON.stringify(example, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a"); link.href = url; link.download = "osint-assistant-import-template.json"; link.click(); URL.revokeObjectURL(url);
  }
  async function loadSourceReports() {
    const data = await api("/api/source-reports?limit=200");
    state.sourceReports = Array.isArray(data.items) ? data.items : [];
    renderSourceReports();
  }



  function renderCorporateCompanies() {
    const host = $("dc-company-list");
    const catalog = $("dc-company-catalog");
    const detail = $("dc-company-detail");
    const searchbar = $("dc-company-searchbar");
    const items = state.corporateCompanies || [];
    if (catalog) catalog.hidden = false;
    if (searchbar) searchbar.hidden = false;
    if (detail) detail.hidden = true;
    $("dc-company-count").textContent = "Компаний: " + formatNumber(items.length);
    if (!items.length) {
      host.innerHTML = '<div class="dc-empty">Корпоративных досье пока нет. Сохрани исследование в модуле Corporate Intelligence.</div>';
      detail.innerHTML = '<div class="dc-company-placeholder"><strong>Нет выбранной компании</strong><span>Измени поисковый запрос или запусти новое исследование.</span></div>';
      if (catalog) catalog.hidden = false;
      detail.hidden = true;
      return;
    }
    host.innerHTML = items.map((item) =>
      '<button class="dc-company-list-item ' + (item.id === state.selectedCorporateCompany ? "is-selected" : "") + '" type="button" data-open-ci-company="' + esc(item.id) + '" aria-current="' + (item.id === state.selectedCorporateCompany ? "true" : "false") + '">' +
        '<span class="dc-company-list-title">' + esc(item.canonical_name || item.brand_name) + '</span>' +
        '<span class="dc-company-list-meta">' + esc(item.legal_name || item.registration_number || "Юридические данные не указаны") + '</span>' +
        '<span class="dc-company-list-foot"><span>' + formatNumber(item.finding_count) + ' находок</span><span>' + formatNumber(item.run_count) + ' исследований</span></span></button>'
    ).join("");
    state.selectedCorporateCompany = null;
    safeStorage.remove("dc-selected-corporate-company");
    detail.hidden = true;
    if (catalog) catalog.hidden = false;
  }

  function partnerKind(item) {
    const status = String(item.verification_status || "").trim().toLowerCase();
    const role = String(item.role || "").trim().toLowerCase();
    const entityType = String(item.entity_type || "").trim().toLowerCase();
    // Verification is orthogonal to category: only exact positive statuses
    // enter the confirmed branch; all other records retain their subject type.
    if (["verified","confirmed","manufacturer_listed","official_registry","manufacturer_verified","registry_verified"].includes(status)) return "confirmed";
    if (status.includes("territorial_context") || status.includes("territorial")) return "territory";
    if (status.includes("own_brand") || status.includes("owned_brand") || status === "company_owned_brand" ||
        role.includes("собственный бренд") || role.includes("own brand")) return "own_brand";
    if (status.includes("component") || role.includes("компонент") || role.includes("спецификац")) return "components";
    if (status.includes("portfolio") || status.includes("catalog") || status.includes("каталог") || status.includes("портфел")) return "portfolio";
    if (status.includes("claim") || role.includes("заявля") || role.includes("trusted partner")) return "claims";
    if (["supplier","customer","partner","product_brand","project","location","ownership","reputation"].includes(entityType)) return entityType;
    if (status.includes("project") || role.includes("проект") || role.includes("поставк") || role.includes("установ")) return "projects";
    return "other";
  }

  function renderPartnerGraphFrame(company) {
    const title = String(company.canonical_name || company.brand_name || company.legal_name || "Компания");
    return '<section class="dc-partner-map-panel"><div class="dc-partner-map-heading"><div><strong>Общая интерактивная карта связей</strong>' +
      '<span>Используется тот же графовый движок, что и на главной странице: масштабирование, перемещение, выбор узлов, контекстные действия и просмотр доказательств.</span></div>' +
      '<span>Отдельный набор досье · без записи в общую карту</span></div>' +
      '<iframe id="dc-partner-shared-graph" class="dc-partner-shared-graph" title="Интерактивный граф корпоративного досье: ' + esc(title) +
      '" src="/?graph_embed=1&amp;company_id=' + encodeURIComponent(String(company.id || title)) + '" loading="eager" referrerpolicy="same-origin"></iframe></section>';
  }

  function buildPartnerGraph(company, items) {
    const centerName = String(company.canonical_name || company.brand_name || company.legal_name || "Целевая компания");
    const safeId = (value) => String(value || "item").replace(/[^a-zA-Z0-9_-]/g, "-").slice(0, 58) || "item";
    const centerId = "ci-company-" + safeId(company.id || centerName);
    const nodes = [{
      id: centerId, type: "organization", label: centerName,
      details: "Центральная компания корпоративного досье. Узлы и связи ниже сформированы из сохранённых результатов исследования.",
      provenance: { source: "Corporate Intelligence", tool_id: "corporate-intelligence-dossier",
        evidence: "Целевая компания исследования; связи отображаются отдельно с собственными статусами и источниками.", confidence: 1 },
      x: 520, y: 390
    }];
    const edges = [];
    const byName = new Map();
    const categoryLabels = {
      confirmed: "Официально подтверждённая связь", partners: "Партнёрство — кандидат",
      supplier: "Поставщик", customer: "Клиент / заказчик", product_brand: "Продукт / бренд",
      project: "Проект / внедрение", location: "Филиал / география", ownership: "Владение / корпоративная структура",
      reputation: "Публичное упоминание", claims: "Заявление компании", projects: "Проектная поставка",
      portfolio: "Портфель / каталог", own_brand: "Собственный бренд", territory: "Территориальный контекст",
      components: "Компонент в спецификации", other: "Прочее упоминание"
    };
    const orderedItems = (Array.isArray(items) ? items : []).slice().sort((a, b) => Number(partnerKind(a) !== "confirmed") - Number(partnerKind(b) !== "confirmed"));
    orderedItems.slice(0, 999).forEach((item, index) => {
      const label = String(item.name || item.value || item.entity_name || item.title || "").trim();
      if (!label) return;
      const normalized = label.toLocaleLowerCase().replace(/\s+/g, " ");
      let nodeId = byName.get(normalized);
      const kind = partnerKind(item);
      const confidence = kind === "confirmed" ? 0.96 : kind === "claims" ? 0.35 : 0.55;
      const evidence = Array.isArray(item.evidence) ? item.evidence : [];
      const primary = evidence.find((entry) => entry && (entry.source_url || entry.evidence_text)) || evidence[0] || {};
      const sourceName = String(primary.source_name || item.source_name || "Corporate Intelligence");
      const sourceUrl = String(primary.source_url || item.source_url || "");
      const evidenceText = String(primary.evidence_text || item.evidence_text || item.role || "Запись сохранена в корпоративном досье; независимое подтверждение оценивается отдельно.");
      const observedAt = primary.observed_at || item.observed_at || item.created_at || null;
      if (!nodeId) {
        nodeId = "ci-node-" + safeId(item.id || (index + "-" + label));
        byName.set(normalized, nodeId);
        const angle = index * 2.399963229728653;
        const radius = 190 + Math.floor(index / 18) * 105;
        nodes.push({
          id: nodeId, type: "organization", label,
          details: "Категория: " + (categoryLabels[kind] || kind) + "\nРоль: " + String(item.role || item.entity_type || "Не указана") +
            "\nСтатус проверки: " + String(item.verification_status || kind) +
            (item.description ? "\nОписание: " + String(item.description) : ""),
          provenance: { source: sourceName, source_url: sourceUrl, evidence: evidenceText,
            tool_id: "corporate-intelligence", observed_at: observedAt, confidence },
          x: 520 + Math.cos(angle) * radius, y: 390 + Math.sin(angle) * radius
        });
      }
      edges.push({
        source: centerId, target: nodeId,
        label: String(item.role || categoryLabels[kind] || "Корпоративная связь").slice(0, 100),
        directed: true,
        provenance: {
          source: sourceName, source_url: sourceUrl, evidence: evidenceText,
          tool_id: "corporate-intelligence", observed_at: observedAt, confidence,
          relation_labels: [categoryLabels[kind] || kind, String(item.role || "").trim()].filter(Boolean),
          finding_id: item.id == null ? null : String(item.id),
          verification_status: String(item.verification_status || kind)
        }
      });
    });
    return { nodes: nodes.slice(0, 1000), edges: edges.slice(0, 3000) };
  }

  function mountPartnerGraph(company, items) {
    const frame = $("dc-partner-shared-graph");
    if (!frame) return;
    const graph = buildPartnerGraph(company, items);
    let sent = false;
    const send = () => {
      if (sent || !frame.contentWindow) return;
      sent = true;
      const layoutKey = "osint-panel-company-graph-layout-v1:" + String(company.id || company.canonical_name || "unknown");
      const layoutMode = safeStorage.get(layoutKey, "semantic") || "semantic";
      frame.contentWindow.postMessage({ type: "osint-panel:mount-company-graph", graph, layoutMode }, window.location.origin);
      window.removeEventListener("message", onReady);
    };
    const onReady = (event) => {
      if (event.origin !== window.location.origin || event.source !== frame.contentWindow ||
          event.data?.type !== "osint-panel:graph-embed-ready") return;
      send();
    };
    window.addEventListener("message", onReady);
    frame.addEventListener("load", () => {
      window.setTimeout(() => {
        if (!sent) {
          window.removeEventListener("message", onReady);
          send();
        }
      }, 4500);
    }, { once: true });
  }

  async function loadCorporateCompanies(query = "") {
    if (state.corporateCompaniesLoading) return;
    state.corporateCompaniesLoading = true;
    const host = $("dc-company-list");
    if (host) host.innerHTML = '<div class="dc-empty">Загружаю корпоративные досье…</div>';
    const suffix = query ? "?q=" + encodeURIComponent(query) : "";
    try {
      const data = await api("/api/data-center/corporate-companies" + suffix);
      state.corporateCompanies = Array.isArray(data.items) ? data.items : [];
      state.corporateCompaniesLoaded = true;
      if (!state.corporateCompanies.some((item) => String(item.id) === String(state.selectedCorporateCompany))) state.selectedCorporateCompany = null;
      renderCorporateCompanies();
      const requestedCompanyId = new URLSearchParams(window.location.search).get("company_id");
      if (requestedCompanyId) {
        setTab("companies");
        state.selectedCorporateCompany = requestedCompanyId;
        safeStorage.set("dc-selected-corporate-company", requestedCompanyId);
        if (state.corporateCompanies.some((item) => String(item.id) === String(requestedCompanyId))) {
          await openCorporateCompany(requestedCompanyId);
        } else {
          const detail = $("dc-company-detail");
          if (detail) {
            detail.hidden = false;
            detail.innerHTML = '<div class="dc-empty">Профиль компании не найден в локальной базе данных. Проверьте ссылку.</div><a class="dc-company-back" href="/modules/intelligence-center/">← К реестру компаний</a>';
          }
        }
      }
      setStatus("Реестр компаний загружен · " + formatNumber(state.corporateCompanies.length));
    } catch (error) {
      state.corporateCompaniesLoaded = false;
      if (host) host.innerHTML = '<div class="dc-empty">Не удалось загрузить реестр компаний: ' + esc(error.message || "ошибка запроса") + '</div>';
      throw error;
    } finally {
      state.corporateCompaniesLoading = false;
    }
  }

  async function openCorporateCompany(companyId) {
    state.selectedCorporateCompany = companyId;
    safeStorage.set("dc-selected-corporate-company", String(companyId));
    const catalog = $("dc-company-catalog");
    const dossierHost = $("dc-company-detail");
    const searchbar = $("dc-company-searchbar");
    if (catalog) catalog.hidden = true;
    if (searchbar) searchbar.hidden = true;
    dossierHost.hidden = false;
    document.querySelectorAll("[data-open-ci-company]").forEach((button) => {
      const selected = button.dataset.openCiCompany === companyId;
      button.classList.toggle("is-selected", selected);
      button.setAttribute("aria-current", selected ? "true" : "false");
    });
    const host = $("dc-company-detail");
    host.hidden = false;
    host.innerHTML = '<div class="dc-empty">Загружаю корпоративное досье…</div>';
    try {
      const data = await api("/api/data-center/corporate-companies/" + encodeURIComponent(companyId));
      const company = data.company || {};
      state.currentCorporateDossier = company;
      if (profileOnlyMode) document.title = (company.brand_name || company.canonical_name || company.legal_name || "Профиль компании") + " — OSINT Panel";
      const counts = company.counts || {};
      const findingsList = company.findings || [];
      const runsList = company.runs || [];
      const tasksList = company.manual_tasks || [];
      const safeUrl = (value) => {
        try { const url = new URL(String(value || "")); return ["http:", "https:"].includes(url.protocol) ? url.href : ""; }
        catch (_) { return ""; }
      };
      const safeLogoUrl = (value) => safeUrl(value);
      const link = (value, label) => {
        const url = safeUrl(value);
        return url ? '<a class="dc-company-link" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + esc(label || "Открыть источник") + ' ↗</a>' : "";
      };
      const statusLabel = (value) => {
        const key = String(value || "").toLowerCase();
        if (["verified","confirmed","manufacturer_listed","manufacturer_verified","registry_verified","official_registry"].includes(key)) return "Подтверждено первоисточником";
        if (key === "historical" || key.includes("historical") || key.includes("legacy")) return "Историческое подтверждение";
        if (key === "claims" || key.includes("claim")) return "Заявление KAMITEKA";
        if (key === "conflicts" || ["disputed","conflict","source_discrepancy"].includes(key) || key.includes("conflict")) return "Противоречие источников";
        if (key === "indirect" || ["portfolio_listed","official_catalog_listed","official_catalog_category","portfolio_or_exhibition_mention","project_delivery_evidence","component_in_product_spec","component_in_spec","territorial_context","territorial_context_only","manufacturer_listed_territorial_context","company_owned_brand","own_brand","official_site_section_observed_names_pending"].includes(key) || /portfolio|catalog|project|component|territorial|own_brand/.test(key)) return "Косвенное свидетельство";
        if (key === "completed") return "Завершено";
        if (key === "open") return "Открыта";
        if (key === "in_progress") return "В работе";
        return "Кандидат · не проверен";
      };
      const statusClass = (value) => {
        const key = String(value || "").toLowerCase();
        if (["verified","confirmed","manufacturer_listed","official_registry","manufacturer_verified","registry_verified"].includes(key)) return "is-good";
        if (["conflicts","disputed","conflict","source_discrepancy","error","rejected"].includes(key)) return "is-alert";
        if (["claims","historical","indirect"].includes(key) || key.includes("claim") || key.includes("portfolio") ||
            key.includes("territorial") || key.includes("component") || key.includes("own_brand") || key.includes("historical")) return "is-warn";
        return "is-neutral";
      };
      const statusValues = (item) => Array.isArray(item.statuses) && item.statuses.length
        ? item.statuses.map((value) => String(value || "").toLowerCase())
        : [String(item.verification_status || "").toLowerCase()];
      const isVerified = (item) => statusValues(item).some((status) =>
        ["verified","confirmed","manufacturer_listed","official_registry","manufacturer_verified","registry_verified"].includes(status));
      const isCompanyClaim = (item) => statusValues(item).some((status) => status.includes("claim"));
      const isConflict = (item) => statusValues(item).some((status) =>
        ["disputed","conflict","source_discrepancy"].includes(status) || status.includes("conflict"));
      const isHistorical = (item) => statusValues(item).some((status) =>
        status.includes("historical") || status.includes("legacy")) ||
        /историческ|historical|2017|2019|2020|2021|2022|2023/.test(String(item.role || "").toLowerCase());
      const categoryLabels = {
        partner:"Партнёр / дилер / дистрибьютор",
        supplier:"Поставщик оборудования",
        customer_project:"Клиент / проектная поставка",
        product_brand:"Бренд / продукт",
        own_brand:"Собственный бренд / OEM",
        portfolio:"Каталог / портфель",
        territory:"Территория / представительство",
        other:"Прочее упоминание",
        components:"Бренд / продукт", contacts:"Прочее упоминание",
        location:"Территория / представительство", ownership:"Прочее упоминание",
        reputation:"Прочее упоминание", news:"Прочее упоминание",
        certifications:"Прочее упоминание", procurement:"Прочее упоминание",
        risk_compliance:"Прочее упоминание", digital_presence:"Прочее упоминание",
        management:"Прочее упоминание", organization:"Прочее упоминание", domain:"Прочее упоминание",
        confirmed:"Партнёр / дилер / дистрибьютор", claims:"Прочее упоминание"
      };
      const normalizeCategory = (value) => {
        const key = String(value || "").trim().toLowerCase().replace(/[\\s-]+/g, "_");
        return ({partners:"partner",partnership:"partner",alliance:"partner",partner_alliance:"partner",
          suppliers:"supplier",customers:"customer",products_brands:"product_brand",brand:"product_brand",
          projects:"project",locations:"location",news:"reputation",certificates:"certifications",
          license:"certifications",licenses:"certifications",tenders:"procurement",contracts:"procurement",
          risk:"risk_compliance",digital:"digital_presence",executives:"management",leadership:"management",
          contact_phone:"contacts",phone:"contacts",telephone:"contacts",telegram:"contacts",
          telegram_id:"contacts",telegram_account:"contacts",email:"contacts"})[key] || key;
      };
      const findingCategory = (item) => {
        const raw = normalizeCategory(item.entity_type || item.category || item.kind);
        const role = String(item.role || item.description || "").toLowerCase();
        if (/партн[её]р|partner|альянс|дилер|дистрибьютор|authorized|представител/.test(role) || ["partner","partnership","alliance","confirmed"].includes(raw)) return "partner";
        if (/поставщик|supplier/.test(role) || raw === "supplier") return "supplier";
        if (/клиент|заказчик|customer|проектн.*поставк|installation|installed/.test(role) || ["customer","project","projects"].includes(raw)) return "customer_project";
        if (/собственн.*мар|own brand|oem|private label/.test(role) || ["own_brand","company_owned_brand"].includes(raw)) return "own_brand";
        if (/портфел|каталог|ассортимент|portfolio|catalog|выставочн/.test(role) || ["portfolio","catalog"].includes(raw)) return "portfolio";
        if (/территор|регион|страна|балтийск|territor|region|country/.test(role) || ["territory","location","locations"].includes(raw)) return "territory";
        if (/бренд|brand|оборудован|продукт|product|компонент|component|спецификац/.test(role) || ["brand","product_brand","products_brands","components"].includes(raw)) return "product_brand";
        return "other";
      };
      const categoryBucket = (value, role = "") => {
        const raw = normalizeCategory(value);
        const text = String(role || "").toLowerCase();
        if (/партн[её]р|partner|альянс|дилер|дистрибьютор|authorized|представител/.test(text) || ["partner","partnership","alliance","confirmed","partners"].includes(raw)) return "partner";
        if (/поставщик|supplier/.test(text) || raw === "supplier") return "supplier";
        if (/клиент|заказчик|customer|проектн.*поставк|installation|installed/.test(text) || ["customer","project","projects"].includes(raw)) return "customer_project";
        if (/собственн.*мар|own brand|oem|private label/.test(text) || ["own_brand","company_owned_brand"].includes(raw)) return "own_brand";
        if (/портфел|каталог|ассортимент|portfolio|catalog|выставочн/.test(text) || ["portfolio","catalog"].includes(raw)) return "portfolio";
        if (/территор|регион|страна|балтийск|territor|region|country/.test(text) || ["territory","location","locations"].includes(raw)) return "territory";
        if (/бренд|brand|оборудован|продукт|product|компонент|component|спецификац/.test(text) || ["brand","product_brand","products_brands","components"].includes(raw)) return "product_brand";
        return "other";
      };
      const relationshipStatus = (item) => {
        const values = statusValues(item);
        if (isConflict(item)) return "conflicts";
        if (isHistorical(item)) return "historical";
        if (isVerified(item)) return "verified";
        if (isCompanyClaim(item)) return "claims";
        if (values.some((v) => /portfolio|catalog|project_delivery|component|territorial|own_brand|manufacturer_listed_territorial/.test(v)) ||
            ["portfolio","customer_project","territory","own_brand"].includes(findingCategory(item))) return "indirect";
        return "candidate";
      };
      const countryFlag = (value) => {
        const raw=String(value||"").trim().toLowerCase();
        const code=({lithuania:"LT",litva:"LT",lietuva:"LT",latvia:"LV",estonia:"EE",czechia:"CZ","czech republic":"CZ",
          "united arab emirates":"AE",uae:"AE",germany:"DE",poland:"PL",netherlands:"NL"})[raw]||raw.toUpperCase();
        return /^[A-Z]{2}$/.test(code) ? String.fromCodePoint(...[...code].map(x=>127397+x.charCodeAt(0))) : "";
      };
      const identity = [
        ["Юридическое наименование", company.legal_name],
        ["Регистрационный номер", company.registration_number],
        ["Юрисдикция", company.jurisdiction],
        ["Официальный сайт", company.website]
      ];
      const identityHtml = identity.map(([label, value]) =>
        '<div class="dc-company-identity-cell"><span>' + esc(label) + '</span><strong>' + esc(value || "Не указано") + '</strong>' +
        (label === "Официальный сайт" ? link(value, "Перейти на сайт") : "") + '</div>'
      ).join("");
      const evidenceUrl = (ev) => {
        const base = safeUrl(ev.source_url);
        if (!base || !ev.source_page) return base;
        try { const parsed = new URL(base); parsed.hash = "page=" + encodeURIComponent(ev.source_page); return parsed.href; }
        catch (_) { return base; }
      };
      const renderEvidence = (item) => (item.evidence || []).map((ev) => {
        const url = evidenceUrl(ev);
        const evidenceMeta = [
          ev.verification_status ? "Статус: " + statusLabel(ev.verification_status) : "",
          ev.source_type ? "Тип источника: " + ev.source_type : "",
          ev.verification_basis ? "Основание проверки: " + ev.verification_basis : "",
          ev.relationship_type ? "Тип связи: " + ev.relationship_type : "",
          ev.company_claim_status ? "Заявление KAMITEKA: " + ev.company_claim_status : "",
          ev.manufacturer_verification_status ? "Проверка со стороны производителя: " + ev.manufacturer_verification_status : "",
          ev.observation_method ? "Метод фиксации: " + ev.observation_method : "",
          ev.role ? "Роль: " + ev.role : "",
          ev.territory ? "Территория: " + ev.territory : "",
          ev.period ? "Период: " + ev.period : "",
          ev.confidence ? "Уверенность: " + ev.confidence : ""
        ].filter(Boolean);
        return '<div class="dc-company-evidence"><div class="dc-company-evidence-head"><strong>' + esc(ev.source_name || "Источник") +
          '</strong><time>' + esc(formatDate(ev.captured_at)) + '</time></div>' +
          (evidenceMeta.length ? '<small class="dc-company-evidence-meta">' + evidenceMeta.map(esc).join(' · ') + '</small>' : '') +
          '<p>' + esc(ev.evidence_text || "Текст подтверждения не сохранён.") +
          '</p>' + (url ? link(url, ev.source_page ? "Открыть PDF, стр. " + ev.source_page + " ↗" : "Открыть первоисточник ↗") :
            '<span class="dc-company-no-evidence">Прямая ссылка в источнике не обнаружена</span>') +
          (ev.source_section ? '<small>Раздел: ' + esc(ev.source_section) + '</small>' : '') + '</div>';
      }).join("");
      const renderFinding = (item, compact = false) => {
        const evidenceItems = item.evidence || [];
        const evidence = renderEvidence(item);
        const hasCompanyClaim = evidenceItems.some((ev) => ev.company_claim_status || ev.source_type === "company_website_partner_section");
        const independentAssessments = Array.from(new Set(evidenceItems.map((ev) => ev.manufacturer_verification_status).filter(Boolean)));
        const claimSummary = hasCompanyClaim
          ? '<div class="dc-company-evidence-meta"><strong>Что заявляет KAMITEKA:</strong> бренд указан в разделе «Our partners» на официальном сайте.</div>'
          : "";
        const independentSummary = independentAssessments.length
          ? '<div class="dc-company-evidence-meta"><strong>Что подтверждают внешние источники:</strong> ' + esc(independentAssessments.join(" · ")) + '</div>'
          : '<div class="dc-company-evidence-meta"><strong>Внешняя проверка:</strong> отдельное подтверждение производителя не зафиксировано.</div>';
        const primarySource = evidenceItems.find((ev) => evidenceUrl(ev));
        const primaryLink = primarySource ? link(evidenceUrl(primarySource), primarySource.source_page ? "Первоисточник · стр. " + primarySource.source_page + " ↗" : "Первоисточник ↗") : "";
        return '<article class="dc-company-finding ' + (compact ? "compact" : "") + '"><div class="dc-company-finding-main">' +
          '<div class="dc-company-finding-title"><strong>' + esc(item.name || "Связанная организация") + '</strong><span class="dc-company-status ' +
          statusClass(relationshipStatus(item)) + '">' + esc(statusLabel(relationshipStatus(item))) + '</span></div>' +
          '<div class="dc-company-finding-meta"><span>' + esc(categoryLabels[findingCategory(item)] || item.entity_type || "Организация") + '</span><span>' +
          esc(item.role || "Роль не определена") + '</span>' + (item.confidence ? '<span>Оценка источника: ' + esc(item.confidence) + '</span>' : "") +
          '</div>' + claimSummary + independentSummary + (primaryLink || '<span class="dc-company-no-evidence">Нет прямой ссылки</span>') +
          '<div class="dc-company-finding-foot"><span>Объединено записей: ' + formatNumber(item.source_records || 1) + '</span><span>' + evidenceItems.length + ' источников</span>' +
          (item.first_seen ? '<span>Первое упоминание: ' + esc(formatDate(item.first_seen)) + '</span>' : '') + '</div></div>' +
          (!compact && evidence ? '<details class="dc-company-evidence-toggle"><summary>Доказательства и первоисточники <span>' +
          evidenceItems.length + '</span></summary><div class="dc-company-evidence-list">' + evidence + '</div></details>' : "") + '</article>';
      };
      const normalizeFindingName = (value) => String(value || "").normalize("NFKC")
        .toLocaleLowerCase().replace(/[“”"'’]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
      const groupedFindingMap = new Map();
      findingsList.forEach((item) => {
        const key = normalizeFindingName(item.name || item.title || item.entity_key);
        if (!key) return;
        if (!groupedFindingMap.has(key)) groupedFindingMap.set(key, {
          ...item, statuses: [], categories: [], roles: [], evidence: [], source_records: 0
        });
        const group = groupedFindingMap.get(key);
        group.source_records += 1;
        const status = String(item.verification_status || "unverified");
        if (!group.statuses.includes(status)) group.statuses.push(status);
        const category = findingCategory(item);
        if (category && !group.categories.includes(category)) group.categories.push(category);
        if (item.role && !group.roles.includes(item.role)) group.roles.push(item.role);
        (item.evidence || []).forEach((ev) => {
          // A finding can have several source-level statuses over time. Include
          // those statuses in the grouped entity so the filters do not hide them.
          const evidenceStatus = String(ev.verification_status || "").trim();
          if (evidenceStatus && !group.statuses.includes(evidenceStatus)) group.statuses.push(evidenceStatus);
          const evidenceKey = [ev.source_url, ev.source_name, ev.evidence_text].join("|").toLowerCase();
          if (!group.evidence.some((saved) =>
            [saved.source_url, saved.source_name, saved.evidence_text].join("|").toLowerCase() === evidenceKey)) {
            group.evidence.push(ev);
          }
        });
      });
      const displayFindings = Array.from(groupedFindingMap.values()).map((item) => {
        // Keep the strongest status visible, but retain every original status and
        // every distinct evidence item for filtering and auditability.
        const priority = (status) => {
          const value = String(status || "").toLowerCase();
          if (["disputed","conflict","source_discrepancy"].includes(value)) return 100;
          if (["verified","confirmed","manufacturer_listed","official_registry","manufacturer_verified","registry_verified"].includes(value)) return 90;
          if (value.includes("claim")) return 70;
          if (value.includes("historical")) return 60;
          if (value.includes("project")) return 50;
          if (value.includes("portfolio") || value.includes("catalog")) return 40;
          return 10;
        };
        item.statuses.sort((a,b) => priority(b)-priority(a));
        item.verification_status = item.statuses[0] || "unverified";
        item.role = item.roles.join(" · ") || item.role || "";
        item.entity_types = Array.from(new Set(findingsList
          .filter((row) => normalizeFindingName(row.name || row.title || row.entity_key) === normalizeFindingName(item.name))
          .map((row) => row.entity_type).filter(Boolean)));
        return item;
      });
      const uniqueEntityCount = displayFindings.length;
      const findings = displayFindings.map((item) => renderFinding(item)).join("");
      const renderFilteredFindings = (query = "", filter = "all", category = "all") => {
        const needle = String(query || "").trim().toLowerCase();
        const filtered = displayFindings.filter((item) => {
          const text = [item.name, item.role, item.entity_type, item.verification_status, ...(item.statuses || [])].join(" ").toLowerCase();
          if (needle && !text.includes(needle)) return false;
          if (category !== "all" && !((item.categories || [findingCategory(item)]).some((value) => categoryBucket(value, item.role) === category) ||
              categoryBucket(findingCategory(item), item.role) === category)) return false;
          if (filter !== "all" && relationshipStatus(item) !== filter) return false;
          return true;
        });
        const target = host.querySelector("#dc-ci-findings-results");
        const count = host.querySelector("#dc-ci-findings-count");
        if (count) count.textContent = filtered.length + " из " + uniqueEntityCount + " уникальных сущностей · " +
          findingsList.length + " исходных записей";
        if (target) target.innerHTML = filtered.length ? filtered.map((item) => renderFinding(item)).join("") :
          '<div class="dc-company-empty">По заданным условиям ничего не найдено. Измени фильтр или поисковый запрос.</div>';
      };
      const profile = company.profile || {};
      const profileFields = [
        ["Юридическое наименование", company.legal_name || profile.legal_name],
        ["Регистрационный номер", company.registration_number || profile.registration_number || profile.company_number],
        ["Код предприятия (JAR)", profile.company_code || company.registration_number || profile.registration_number],
        ["Юрисдикция", company.jurisdiction || profile.jurisdiction || profile.jurisdiction_code],
        ["Официальный сайт", company.website || profile.website || (profile.websites || [])[0]],
        ["Правовая форма", profile.legal_form],
        ["Статус регистрации", profile.registration_status],
        ["Дата регистрации", profile.registration_date || profile.founded || profile.inception],
        ["Код плательщика НДС (VAT)", profile.vat_number || profile.vat_code],
        ["Код вида деятельности (EVRK)", profile.economic_activity_code || profile.evrk_code],
        ["Вид деятельности по реестру", profile.economic_activity_name],
        ["LEI", profile.lei],
        ["Запись GLEIF", profile.lei_url],
        ["Источник юридической записи", profile.legal_record_source],
        ["Страна", profile.country],
        ["Юридический адрес", profile.registered_address || profile.address],
        ["Правовая форма", profile.legal_form],
        ["Статус регистрации", profile.registration_status || profile.entity_status],
        ["Дата последнего обновления реестра", profile.lei_last_update],
        ["Отрасль", profile.industry || profile.sector],
        ["Штаб-квартира", profile.headquarters],
        ["Дата основания", profile.founded || profile.inception],
        ["Основатели", profile.founders],
        ["Владелец по Wikidata", profile.owned_by],
        ["Материнские организации", profile.parent_organizations],
        ["Дочерние организации", profile.subsidiaries],
        ["Публично указанное руководство", profile.public_executives],
        ["Классификация организации", profile.entity_kind],
        ["Описание", profile.description || profile.summary],
        ["Запись Wikidata", profile.wikidata_url],
        ["Статья Wikipedia", profile.wikipedia_url]
      ].map(([label, value]) => [label, Array.isArray(value) ? value.join(", ") : value]).filter((entry) => entry[1]);
      const profileHtml = profileFields.map(([label, value]) =>
        '<div class="dc-company-identity-cell"><span>' + esc(label) + '</span><strong>' + esc(value) + '</strong>' +
        (label === "Официальный сайт" ? link(value, "Перейти на сайт") :
          label === "Запись Wikidata" ? link(value, "Открыть запись Wikidata") :
          label === "Запись GLEIF" ? link(value, "Открыть запись GLEIF") :
          label === "Статья Wikipedia" ? link(value, "Открыть статью") : "") + '</div>'
      ).join("");
      const aliases = (company.aliases || []).filter(Boolean);
      const openTasks = tasksList.filter((task) => !["completed","done","closed","dismissed"].includes(String(task.status || "").toLowerCase())).length;
      const sourceCatalog = Array.isArray(company.source_catalog) ? company.source_catalog : [];
      const sourceHtml = sourceCatalog.map((source) => {
        const results = Array.isArray(source.results) ? source.results : [];
        return '<article class="dc-company-source-group"><header><strong>' + esc(source.name || "Источник") +
          '</strong><span>' + (source.ok ? "Ответ получен" : "Источник недоступен") + ' · ' + formatNumber(results.length) +
          ' записей · ' + esc(formatDate(source.run_date)) + '</span></header>' +
          (source.error ? '<p class="dc-muted">' + esc(source.error) + '</p>' : '') +
          (results.length ? results.map((item) => {
            const url = safeUrl(item.url);
            let deepUrl = url;
            if (url && (item.anchor || item.page)) {
              try {
                const parsed = new URL(url);
                parsed.hash = item.anchor ? String(item.anchor).replace(/^#/, "") : "page=" + item.page;
                deepUrl = parsed.href;
              } catch (_) {}
            }
            return '<div class="dc-company-source-result"><strong>' + esc(item.title || "Найденная запись") + '</strong>' +
              (item.excerpt ? '<p>' + esc(item.excerpt) + '</p>' : '') +
              (item.section ? '<small>Раздел: ' + esc(item.section) + '</small>' : '') +
              (deepUrl ? '<a href="' + esc(deepUrl) + '" target="_blank" rel="noopener noreferrer">' +
                (item.page ? "Открыть PDF, стр. " + esc(item.page) + " ↗" : "Открыть место в первоисточнике ↗") + '</a>' :
                '<span class="dc-company-no-evidence">Прямая ссылка отсутствует</span>') + '</div>';
          }).join("") : '<p class="dc-muted">Источник не вернул записей.</p>') + '</article>';
      }).join("");
      const evidenceSourceHtml = findingsList.flatMap((item) => (item.evidence || []).map((ev) => ({...ev, finding_name:item.name})))
        .map((ev) => '<article class="dc-company-source-result"><strong>' + esc(ev.finding_name || "Связанная запись") +
          ' · ' + esc(ev.source_name || "Источник") + '</strong>' +
          (ev.evidence_text ? '<p>' + esc(ev.evidence_text) + '</p>' : '') +
          (safeUrl(ev.source_url) ? link(ev.source_url, "Открыть первоисточник ↗") : '<span class="dc-company-no-evidence">URL не сохранён</span>') +
          '<small>' + esc(formatDate(ev.captured_at)) + '</small></article>').join("");
      const relationCounts = {
        verified: displayFindings.filter((item) => isVerified(item) && !isConflict(item)).length,
        candidates: displayFindings.filter((item) => !isVerified(item) && !isCompanyClaim(item) && !isConflict(item)).length,
        claims: displayFindings.filter(isCompanyClaim).length,
        conflicts: displayFindings.filter(isConflict).length,
        historical: displayFindings.filter(isHistorical).length,
        sources: sourceCatalog.length,
        openTasks
      };
      const runs = runsList.map((run) =>
        '<article class="dc-company-activity"><div class="dc-company-activity-icon">↗</div><div class="dc-company-activity-body"><strong>' +
        esc(run.query || "Исследование компании") + '</strong><span>' + esc(statusLabel(run.status)) + ' · ' +
        esc(formatDate(run.completed_at)) + '</span>' + (run.discovered_domain ? '<small>Обнаруженный домен: ' + esc(run.discovered_domain) + '</small>' : "") +
        '</div></article>'
      ).join("");
      const tasks = tasksList.map((task) => {
        const status = String(task.status || "open");
        const queries = Array.isArray(task.queries) ? task.queries : [];
        return '<article class="dc-company-task"><div class="dc-company-task-head"><strong>' + esc(task.title || "Задача дальнейшего исследования") +
          '</strong><span class="dc-company-status ' + statusClass(status) + '">' + esc(statusLabel(status)) + '</span></div>' +
          (task.instructions ? '<p>' + esc(task.instructions) + '</p>' : "") +
          (queries.length ? '<details><summary>Поисковые запросы · ' + queries.length + '</summary><div class="dc-company-query-list">' +
            queries.map((q) => '<div><code>' + esc(q) + '</code><button type="button" data-ci-copy-query="' + esc(q) + '">Копировать</button></div>').join("") +
            '</div></details>' : '') +
          '<div class="dc-company-task-actions">' +
          (status === "open" ? '<button type="button" data-ci-task-status="in_progress" data-ci-task-id="' + esc(task.id) + '">Взять в работу</button>' : '') +
          (status === "open" || status === "in_progress" ? '<button type="button" data-ci-task-status="completed" data-ci-task-id="' + esc(task.id) + '">Завершить</button>' : '') +
          (status === "completed" || status === "dismissed" ? '<button type="button" data-ci-task-status="open" data-ci-task-id="' + esc(task.id) + '">Открыть снова</button>' : '') +
          '</div></article>';
      }).join("");
      const relationPercent = uniqueEntityCount ? Math.round(relationCounts.verified / uniqueEntityCount * 100) : 0;
      const sourceResultCount = sourceCatalog.reduce((sum, source) => sum + (Array.isArray(source.results) ? source.results.length : 0), 0);
      const companyTitle = company.canonical_name || company.brand_name || company.legal_name || "Компания без названия";
      const country = profile.country || company.jurisdiction || "Страна не указана";
      const flag = countryFlag(country) || countryFlag(company.jurisdiction);
      const city = profile.headquarters || profile.registered_address || profile.address || "";
      const industry = profile.industry || profile.sector || (profile.economic_activity_name ? profile.economic_activity_name + (profile.economic_activity_code || profile.evrk_code ? " (EVRK " + (profile.economic_activity_code || profile.evrk_code) + ")" : "") : "Отрасль не определена");
      const founded = profile.founded || profile.inception || "";
      const website = company.website || profile.website || (profile.websites || [])[0] || "";
      const websiteHost = (() => { try { return new URL(/^https?:\/\//i.test(website || "") ? website : "https://" + website).hostname.replace(/^www\./,""); } catch (_) { return ""; } })();
      const logoUrl = safeLogoUrl(profile.logo_url || company.logo_url || (websiteHost ? "https://" + websiteHost + "/favicon.ico" : ""));
      const summaryText = profile.description || profile.summary || company.description ||
        (industry !== "Отрасль не определена" ? companyTitle + " — компания, работающая в сфере «" + industry + "». Профиль объединяет регистрационные сведения, публичные упоминания и обнаруженные деловые связи с отдельной оценкой подтверждения." :
        "Профиль компании собран из открытых источников. Регистрационные сведения, деловые связи и публичные упоминания показаны отдельно с источниками и статусами проверки.");
      const relationRows = displayFindings.slice().sort((a,b) => Number(isVerified(b))-Number(isVerified(a))).slice(0,5);
      const relationCards = relationRows.map((item) => {
        const good = isVerified(item);
        const label = item.name || "Связанная организация";
        const role = item.role || categoryLabels[item.entity_type] || "Упоминание";
        const source = (item.evidence || []).find((ev) => safeUrl(ev.source_url));
        return '<article class="dc-profile-relation"><span class="dc-profile-state ' + (good ? "verified" : "pending") + '">' + (good ? "✓" : "•") + '</span><div><strong>' + esc(label) + '</strong><small>' + esc(role) + ' · ' + esc(statusLabel(item.verification_status)) + '</small></div>' +
          (source ? '<a href="' + esc(evidenceUrl(source)) + '" target="_blank" rel="noopener noreferrer">Подробнее ↗</a>' : '<span class="dc-profile-no-link">Без ссылки</span>') + '</article>';
      }).join("");
      const factItems = [
        isVerified({verification_status:"verified"}) && relationCounts.verified ? "Есть независимые подтверждения: " + relationCounts.verified : "",
        profile.legal_form ? "Правовая форма: " + profile.legal_form : "",
        industry !== "Отрасль не определена" ? "Отрасль: " + industry : "",
        founded ? "Год основания: " + founded : ""
      ].filter(Boolean).slice(0,4);
      const recentItems = findingsList.slice().sort((a,b) => String(b.first_seen || b.created_at || "").localeCompare(String(a.first_seen || a.created_at || ""))).slice(0,2);
      const recentHtml = recentItems.map((item) => {
        const ev = (item.evidence || []).find((entry) => safeUrl(entry.source_url));
        return '<article class="dc-profile-mini-row"><span class="dc-profile-mini-icon">▤</span><div><strong>' + esc(item.name || item.title || "Публичное упоминание") + '</strong><small>' + esc(item.role || categoryLabels[item.entity_type] || "Публичное упоминание") + ' · ' + esc(formatDate(item.first_seen || item.created_at)) + '</small></div>' +
          (ev ? '<a href="' + esc(evidenceUrl(ev)) + '" target="_blank" rel="noopener noreferrer">↗</a>' : '') + '</article>';
      }).join("");
      const taskRows = tasksList.filter((task) => !["completed","done","closed","dismissed"].includes(String(task.status || "").toLowerCase())).slice(0,2);
      const taskHtml = taskRows.map((task) => '<article class="dc-profile-mini-row"><span class="dc-profile-task-dot ' + (String(task.priority || "").toLowerCase().includes("high") ? "high" : "") + '"></span><div><strong>' + esc(task.title || "Проверка зацепки") + '</strong><small>' + esc(task.priority || "Требует проверки") + ' · ' + esc(statusLabel(task.status || "open")) + '</small></div></article>').join("");
      const sourceRows = sourceCatalog.flatMap((source) => (source.results || []).map((item) => ({...item, source_name:source.name}))).slice(0,2);
      const sourceMiniHtml = sourceRows.map((item) => {
        const url = safeUrl(item.url);
        return '<article class="dc-profile-mini-row"><span class="dc-profile-mini-icon">↗</span><div><strong>' + esc(item.title || item.source_name || "Источник") + '</strong><small>' + esc(item.excerpt || item.source_name || "Сохранённый первоисточник").slice(0,150) + '</small></div>' +
          (url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">↗</a>' : '') + '</article>';
      }).join("");
      const profileSources = Array.isArray(profile.profile_sources) ? profile.profile_sources : [];
      const profileSourceHtml = profileSources.map((source) => {
        const url = safeUrl(source.url);
        const sourceStatus = ({registry_derived:"Сведения из реестра",business_registry_aggregator:"Независимая сверка",company_published:"Публикация компании",global_lei_registry:"Глобальный реестр LEI",registry_aggregator:"Агрегатор реестров"})[source.status] || "Источник профиля";
        return '<article class="dc-profile-mini-row"><span class="dc-profile-mini-icon">✓</span><div><strong>' + esc(source.name || "Источник") + '</strong><small>' + esc(sourceStatus) + ' · ' + esc(source.excerpt || "") + '</small></div>' +
          (url ? '<a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">↗</a>' : '') + '</article>';
      }).join("");
      const identityRows = [
        ["Полное название", company.legal_name || profile.legal_name || companyTitle],
        ["Страна", (flag ? flag + " " : "") + country],
        ["Город / адрес", city || "Не указано"],
        ["Рег. номер", company.registration_number || profile.registration_number || profile.company_number || "Не указан"],
        ["Код предприятия (JAR)", profile.company_code || company.registration_number || profile.registration_number || "Не указан"],
        ["Правовая форма", profile.legal_form || "Не указана"],
        ["Статус регистрации", profile.registration_status || "Не указан"],
        ["Дата регистрации", profile.registration_date || founded || "Не указана"],
        ["Год основания", founded || "Не указан"],
        ["Код НДС (VAT)", profile.vat_number || profile.vat_code || "Не указан"],
        ["Код деятельности (EVRK)", profile.economic_activity_code || profile.evrk_code || "Не указан"],
        ["Вид деятельности", profile.economic_activity_name || industry],
        ["Сайт", website]
      ];
      const profileFieldKeys = {
        "Полное название":"legal_name", "Страна":"country", "Город / адрес":"registered_address",
        "Рег. номер":"registration_number", "Код предприятия (JAR)":"company_code",
        "Правовая форма":"legal_form", "Статус регистрации":"registration_status",
        "Дата регистрации":"registration_date", "Год основания":"founded",
        "Код НДС (VAT)":"vat_number", "Код вида деятельности (EVRK)":"economic_activity_code",
        "Вид деятельности":"economic_activity_name", "Сайт":"website"
      };
      const identityMini = identityRows.map(([label,value]) => {
        const fieldKey = profileFieldKeys[label];
        const evidence = fieldKey && profile.field_evidence && Array.isArray(profile.field_evidence[fieldKey]) ? profile.field_evidence[fieldKey] : [];
        const evidenceHtml = evidence.map((item) => {
          const sourceUrl = safeUrl(item.url);
          return '<small class="dc-profile-field-source">' + esc(item.source || "Источник") +
            (item.conflicts_with_existing ? ' · расхождение' : '') +
            (sourceUrl ? ' · <a href="' + esc(sourceUrl) + '" target="_blank" rel="noopener noreferrer">доказательство ↗</a>' : '') +
            '</small>';
        }).join("");
        return '<div class="dc-profile-info-row"><span>' + esc(label) + '</span><strong>' +
          (label === "Сайт" && safeUrl(value) ? '<a href="' + esc(safeUrl(value)) + '" target="_blank" rel="noopener noreferrer">' + esc(value) + ' ↗</a>' : esc(value)) +
          evidenceHtml + '</strong></div>';
      }).join("");
      const overviewGraph = renderPartnerGraphFrame(company);
      host.innerHTML =
        '<div class="dc-profile-topbar"><button type="button" class="dc-company-back" data-ci-back>← Назад к реестру</button><span>● Последнее обновление: ' + esc(formatDate(company.updated_at || company.last_researched_at)) + '</span><button type="button" class="dc-profile-refresh" data-ci-enrich>✦ Дополнить профиль</button><button type="button" class="dc-profile-refresh" data-ci-refresh>⟳ Обновить</button>' +
          (String(companyTitle).toUpperCase().includes("KAMITEKA") ? '<button type="button" class="dc-profile-refresh" data-ci-export-pdf>↓ Скачать итоговый PDF</button>' : '') + '</div>' +
        '<article class="dc-company-dossier dc-profile-dossier">' +
          '<header class="dc-company-hero dc-profile-hero"><div class="dc-profile-logo" aria-hidden="true">' + (logoUrl ? '<img class="dc-profile-logo-image" src="' + esc(logoUrl) + '" alt="Эмблема ' + esc(companyTitle) + '" onerror="this.hidden=true">' : '<span class="dc-profile-logo-fallback">M</span>') + '</div>' +
            '<div class="dc-profile-company-heading"><h2>' + esc(companyTitle) + (relationPercent >= 75 && findingsList.length ? '<span class="dc-profile-check">✓</span>' : '') + '</h2>' +
              '<p>' + esc(company.legal_name || profile.legal_name || "Юридическое наименование не указано") + '</p>' +
              '<div class="dc-profile-meta">' + (flag ? '<span class="dc-profile-country"><b>' + flag + '</b>' + esc(country) + '</span>' : '<span>' + esc(country) + '</span>') + '<i>•</i><span>' + esc(industry) + '</span>' +
              (founded ? '<i>•</i><span>Основана: ' + esc(founded) + '</span>' : '') + '</div>' +
              '<p class="dc-profile-tagline">' + esc(summaryText).slice(0,230) + '</p>' +
              (safeUrl(website) ? '<a class="dc-profile-site" href="' + esc(safeUrl(website)) + '" target="_blank" rel="noopener noreferrer"><span>↗</span>' + esc(websiteHost) + '</a>' : '') + '</div>' +
            '<div class="dc-profile-hero-stats"><div><b>⌘</b><strong>' + formatNumber(uniqueEntityCount) + '</strong><span>Уникальных сущностей</span><small>' + formatNumber(findingsList.length) + ' исходных записей после объединения</small></div>' +
              '<div><b>✓</b><strong>' + relationPercent + '%</strong><span>Подтверждено</span><small>' + formatNumber(relationCounts.verified) + ' из ' + formatNumber(uniqueEntityCount) + ' уникальных сущностей</small></div>' +
              '<div><b>▤</b><strong>' + formatNumber(sourceResultCount || sourceCatalog.length) + '</strong><span>Источников</span><small>сохранено в досье</small></div></div>' +
          '</header>' +
          '<nav class="dc-company-tabs dc-profile-tabs" aria-label="Разделы профиля компании">' +
            '<button type="button" class="is-active" data-ci-section="overview">⌂ Обзор</button>' +
            '<button type="button" data-ci-section="profile">▤ Профиль</button>' +
            '<button type="button" data-ci-section="graph">⌘ Граф связей</button>' +
            '<button type="button" data-ci-section="relations">♧ Организации и связи <span>' + formatNumber(uniqueEntityCount) + '</span></button>' +
            '<button type="button" data-ci-section="sources">↗ Источники <span>' + formatNumber(sourceResultCount) + '</span></button>' +
            '<button type="button" data-ci-section="research">⌕ Исследования</button>' +
            '<button type="button" data-ci-section="tasks">☑ Проверка зацепок <span>' + formatNumber(openTasks) + '</span></button></nav>' +
          '<section class="dc-company-section dc-profile-overview" data-ci-panel="overview">' +
            '<div class="dc-profile-top-grid">' +
              '<section class="dc-profile-card dc-profile-identity"><h3>ⓘ Краткая информация</h3><p>' + esc(summaryText).slice(0,420) + '</p><div class="dc-profile-info-list">' + identityMini + '</div>' +
                (profileSourceHtml ? '<div class="dc-profile-source-list"><h4>Источники регистрационных и отраслевых сведений</h4>' + profileSourceHtml + '</div>' : '') +
                '<div class="dc-profile-confirmation ' + (relationCounts.verified ? "has-confirmed" : "") + '"><b>✓</b><div><strong>' + (relationCounts.verified ? "Есть подтверждённые сведения" : "Профиль требует проверки") + '</strong><small>' +
                  (relationCounts.verified ? "Подтверждённые записи отделены от заявлений и кандидатов." : "Недостаточно независимых подтверждений для общего статуса.") + '</small></div></div></section>' +
              '<section class="dc-profile-card dc-profile-graph"><div class="dc-profile-card-heading"><h3>⌘ Граф связей компании</h3><button type="button" data-ci-section="graph" aria-label="Открыть граф">⛶</button></div><div id="dc-ci-graph-overview-slot">' + overviewGraph + '</div>' +
                '<div class="dc-profile-legend"><span><i class="confirmed"></i>Подтверждено</span><span><i class="claim"></i>Заявлено</span><span><i class="candidate"></i>Кандидат</span><span><i class="stale"></i>Устарело</span></div></section>' +
              '<aside class="dc-profile-side"><section class="dc-profile-card"><h3>♧ Основные связи</h3><div class="dc-profile-relations">' +
                (relationCards || '<div class="dc-company-empty">Связи пока не найдены.</div>') + '</div></section>' +
                '<section class="dc-profile-card dc-profile-facts"><h3>▥ Ключевые факты</h3>' + (factItems.length ? factItems.map((fact) => '<p><i>✓</i>' + esc(fact) + '</p>').join("") : '<p>Публичные факты появятся после сохранения результатов исследования.</p>') + '</section></aside>' +
            '</div>' +
            '<div class="dc-profile-bottom-grid">' +
              '<section class="dc-profile-card"><div class="dc-profile-card-heading"><h3>ϟ Последние упоминания</h3><button type="button" data-ci-section="relations">Все публикации →</button></div>' + (recentHtml || '<div class="dc-company-empty">Упоминаний пока нет.</div>') + '</section>' +
              '<section class="dc-profile-card"><div class="dc-profile-card-heading"><h3>✓ Проверки и задачи</h3><button type="button" data-ci-section="tasks">Все задачи →</button></div>' + (taskHtml || '<div class="dc-company-empty">Открытых задач нет.</div>') + '</section>' +
              '<section class="dc-profile-card"><div class="dc-profile-card-heading"><h3>▤ Источники и доказательства</h3><button type="button" data-ci-section="sources">Все источники →</button></div>' + (sourceMiniHtml || '<div class="dc-company-empty">Источники ещё не сохранены.</div>') + '</section>' +
            '</div></section>' +
          '<section class="dc-company-section" data-ci-panel="profile" hidden><div class="dc-company-section-heading"><div><span>01 / ИДЕНТИФИКАЦИЯ</span><h3>Профиль компании</h3><p>Поля заполняются из сохранённых результатов; пустые значения не подменяются догадками.</p></div></div><div class="dc-company-identity-grid">' +
            (profileHtml || '<div class="dc-company-empty">Юридические и профильные сведения ещё не получены.</div>') + '</div>' +
            (aliases.length ? '<div class="dc-company-aliases"><span>Варианты названия и транслитерации</span><div>' + aliases.map((alias) => '<span>' + esc(alias) + '</span>').join("") + '</div></div>' : '') +
            (profile.source_note ? '<div class="dc-company-note"><strong>Ограничения источника профиля</strong><p>' + esc(profile.source_note) + '</p></div>' : '') + '</section>' +
          '<section class="dc-company-section" data-ci-panel="graph" hidden><div class="dc-company-section-heading"><div><span>02 / ВИЗУАЛЬНЫЙ АНАЛИЗ</span><h3>Граф корпоративных связей</h3><p>Тот же графовый движок, что используется на главной странице.</p></div></div><div id="dc-ci-graph-full-slot"></div></section>' +
          '<section class="dc-company-section" data-ci-panel="relations" hidden><div class="dc-company-section-heading"><div><span>03 / КОРПОРАТИВНОЕ ОКРУЖЕНИЕ</span><h3>Организации и деловые связи</h3><p>Каждая связь имеет собственный статус и источники доказательств.</p></div></div>' +
            '<div class="dc-company-filterbar"><input id="dc-ci-findings-search" type="search" placeholder="Поиск по названию, категории, статусу или источнику"><select id="dc-ci-findings-filter"><option value="all">Все статусы</option><option value="verified">Подтверждено первоисточником</option><option value="historical">Историческое подтверждение</option><option value="claims">Заявление KAMITEKA</option><option value="indirect">Косвенное свидетельство</option><option value="candidate">Кандидат · не проверен</option><option value="conflicts">Противоречие источников</option></select><select id="dc-ci-findings-category"><option value="all">Все категории</option><option value="partner">Партнёр / дилер / дистрибьютор</option><option value="supplier">Поставщик оборудования</option><option value="customer_project">Клиент / проектная поставка</option><option value="product_brand">Бренд / продукт</option><option value="own_brand">Собственный бренд / OEM</option><option value="portfolio">Каталог / портфель</option><option value="territory">Территория / представительство</option><option value="other">Прочее упоминание</option></select><span id="dc-ci-findings-count">' + uniqueEntityCount + ' уникальных сущностей · ' + findingsList.length + ' исходных записей</span></div>' +
            '<div class="dc-company-finding-list" id="dc-ci-findings-results">' + (findings || '<div class="dc-company-empty">Записей пока нет.</div>') + '</div></section>' +
          '<section class="dc-company-section" data-ci-panel="sources" hidden><div class="dc-company-section-heading"><div><span>04 / ПРОИСХОЖДЕНИЕ ДАННЫХ</span><h3>Источники и доказательства</h3><p>Ссылки ведут на страницы первоисточников; PDF-ссылки учитывают номер страницы, если он сохранён.</p></div></div><div class="dc-company-source-list">' +
            (sourceHtml || evidenceSourceHtml || '<div class="dc-company-empty">Источники ещё не сохранены.</div>') + '</div>' +
            (sourceHtml && evidenceSourceHtml ? '<h3 class="dc-company-source-subtitle">Доказательства по отдельным находкам</h3><div class="dc-company-source-list">' + evidenceSourceHtml + '</div>' : '') + '</section>' +
          '<section class="dc-company-section" data-ci-panel="research" hidden><div class="dc-company-section-heading"><div><span>05 / ЖУРНАЛ</span><h3>История исследований</h3></div></div><div class="dc-company-activity-list">' +
            (runs || '<div class="dc-company-empty">История исследований отсутствует.</div>') + '</div></section>' +
          '<section class="dc-company-section" data-ci-panel="tasks" hidden><div class="dc-company-section-heading"><div><span>06 / СЛЕДУЮЩИЕ ШАГИ</span><h3>Проверка найденных зацепок</h3></div></div><div class="dc-company-task-list">' +
            (tasks || '<div class="dc-company-empty">Открытых задач нет.</div>') + '</div></section>' +
        '</article>';
      mountPartnerGraph(company, findingsList);

      const filterSearch = host.querySelector("#dc-ci-findings-search");
      const filterSelect = host.querySelector("#dc-ci-findings-filter");
      const categorySelect = host.querySelector("#dc-ci-findings-category");
      const applyFindingFilters = () => renderFilteredFindings(
        filterSearch ? filterSearch.value : "",
        filterSelect ? filterSelect.value : "all",
        categorySelect ? categorySelect.value : "all"
      );
      if (filterSearch) filterSearch.addEventListener("input", applyFindingFilters);
      if (filterSelect) filterSelect.addEventListener("change", applyFindingFilters);
      if (categorySelect) categorySelect.addEventListener("change", applyFindingFilters);

      // Automatically attempt profile enrichment for incomplete dossiers, at most once per 24 hours.
      const profileMissingCore = !profile.legal_form || !profile.registration_date ||
        !profile.registration_number && !company.registration_number ||
        !profile.industry && !profile.economic_activity_name;
      const enrichAttemptKey = "dc-profile-enrich-attempt-" + String(companyId);
      const lastEnrichAttempt = Number(safeStorage.get(enrichAttemptKey) || 0);
      if (profileMissingCore && Date.now() - lastEnrichAttempt > 24 * 60 * 60 * 1000) {
        safeStorage.set(enrichAttemptKey, String(Date.now()));
        window.setTimeout(async () => {
          try {
            await api("/api/corporate-intelligence/companies/" + encodeURIComponent(companyId) + "/enrich-profile", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({}),
              timeoutMs: 45000
            });
            if (state.selectedCorporateCompany === companyId) await openCorporateCompany(companyId);
          } catch (error) {
            setStatus("Автодополнение профиля не завершилось: " + (error.message || "ошибка источника"), true);
          }
        }, 1200);
      }
    } catch (error) {
      host.innerHTML = '<div class="dc-empty">Не удалось открыть досье: ' + esc(error.message) + '</div>';
    }
  }
  async function load() {
    if (state.loading) return;
    state.loading = true;
    setStatus("Синхронизация локальной базы…");
    const errors = [];
    try {
      const results = await Promise.allSettled([
        api("/api/data-center/overview"),
        api("/api/history?limit=200&offset=0"),
        api("/api/data-center/attachments?scope=all&limit=1000"),
        api("/api/data-center/corporate-companies"),
      ]);
      const [overviewResult, runsResult, attachmentsResult, companiesResult] = results;
      if (overviewResult.status === "fulfilled") {
        state.overview = overviewResult.value;
        state.cases = Array.isArray(overviewResult.value.investigations) ? overviewResult.value.investigations : [];
      } else {
        const message = overviewResult.reason?.message || "ошибка";
        errors.push("обзор БД: " + message);
        const activeName = $("dc-active-case");
        const activeTitle = $("dc-active-case-name");
        const activeMeta = $("dc-active-meta");
        if (activeName) activeName.textContent = "Не удалось загрузить активное расследование";
        if (activeTitle) activeTitle.textContent = "Ошибка загрузки";
        if (activeMeta) activeMeta.textContent = message;
      }
      if (runsResult.status === "fulfilled") {
        state.runs = Array.isArray(runsResult.value) ? runsResult.value : [];
        state.runOffset = state.runs.length;
        state.hasMoreRuns = state.runs.length === 200;
      } else {
        state.runs = [];
        errors.push("история запусков: " + (runsResult.reason?.message || "ошибка"));
      }
      if (attachmentsResult.status === "fulfilled") {
        state.attachments = Array.isArray(attachmentsResult.value.items) ? attachmentsResult.value.items : [];
      } else {
        state.attachments = [];
        errors.push("архив файлов: " + (attachmentsResult.reason?.message || "ошибка"));
      }
      if (companiesResult.status === "fulfilled") {
        state.corporateCompanies = Array.isArray(companiesResult.value.items) ? companiesResult.value.items : [];
        state.corporateCompaniesLoaded = true;
      } else {
        state.corporateCompanies = [];
        state.corporateCompaniesLoaded = false;
        errors.push("реестр компаний: " + (companiesResult.reason?.message || "ошибка"));
      }
      try {
        const findings = await api("/api/data-center/findings?limit=1000");
        state.findings = Array.isArray(findings.items) ? findings.items : [];
      } catch (error) {
        state.findings = [];
        if (!String(error.message).includes("404")) errors.push("найденные данные: " + (error.message || "ошибка"));
      }
      try {
        await loadSourceReports();
      } catch (error) {
        state.sourceReports = [];
        errors.push("источники: " + (error.message || "ошибка"));
      }
      if (state.overview) {
        renderStats();
        renderOverview();
      }
      try { await renderAttachments(); }
      catch (error) { errors.push("отрисовка архива: " + (error.message || "ошибка")); }
      renderRuns();
      renderFindings();
      renderCorporateCompanies();
      if (errors.length) setStatus("База загружена частично · " + errors.join(" · "), true);
      else setStatus("База синхронизирована · " + formatDate(new Date().toISOString()));
    } catch (error) {
      setStatus(error.message || "Ошибка чтения базы данных", true);
    } finally {
      state.loading = false;
    }
  }
  async function loadMoreRuns() {
    if (!state.hasMoreRuns) return;
    const button = $("dc-load-more-runs");
    button.disabled = true;
    try {
      const next = await api("/api/history?limit=200&offset=" + state.runOffset);
      const items = Array.isArray(next) ? next : [];
      state.runs = state.runs.concat(items);
      state.runOffset += items.length;
      state.hasMoreRuns = items.length === 200;
      renderRuns();
      setStatus(items.length ? "Загружено ещё " + items.length + " запусков." : "Больше записей нет.");
    } catch (error) {
      setStatus(error.message || "Не удалось загрузить историю.", true);
    } finally {
      button.disabled = false;
    }
  }

  async function createCase() {
    const name = window.prompt("Название нового расследования:");
    if (!name || !name.trim()) return;
    try {
      await api("/api/investigations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim() }),
      });
      await load();
      setTab("cases");
      setStatus("Расследование создано и активировано.");
    } catch (error) {
      setStatus(error.message || "Не удалось создать расследование", true);
    }
  }

  async function activateCase(id, targetTab = "cases") {
    try {
      await api("/api/investigations/" + encodeURIComponent(id) + "/activate", { method: "POST" });
      await load();
      setTab(targetTab);
      setStatus("Активное расследование изменено.");
    } catch (error) {
      setStatus(error.message || "Не удалось открыть расследование", true);
    }
  }

  $("dc-refresh").addEventListener("click", load);
  $("dc-company-search").addEventListener("click", () => loadCorporateCompanies($("dc-company-query").value.trim()).catch((error) => setStatus(error.message, true)));
  $("dc-company-clear").addEventListener("click", () => { $("dc-company-query").value = ""; loadCorporateCompanies().catch((error) => setStatus(error.message, true)); });
  $("dc-company-query").addEventListener("keydown", (event) => { if (event.key === "Enter") loadCorporateCompanies($("dc-company-query").value.trim()).catch((error) => setStatus(error.message, true)); });
  $("dc-company-list").addEventListener("click", (event) => { const button = event.target.closest("[data-open-ci-company]"); if (button) window.location.href = "/modules/corporate-intelligence/company/" + encodeURIComponent(button.dataset.openCiCompany); });
  $("dc-company-detail").addEventListener("click", async (event) => {
    const exportPdf = event.target.closest("[data-ci-export-pdf]");
    if (exportPdf) {
      exportPdf.disabled = true;
      exportPdf.textContent = "Формирую PDF…";
      try {
        const response = await fetch("/api/data-center/kamiteka/export.pdf", { credentials: "same-origin" });
        if (!response.ok) {
          let message = "Не удалось сформировать PDF.";
          try { const payload = await response.json(); message = payload.error || message; } catch (_) {}
          throw new Error(message);
        }
        const blob = await response.blob();
        const objectUrl = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = objectUrl;
        link.download = "KAMITEKA_Partner_Intelligence_Report.pdf";
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(objectUrl), 30000);
        setStatus("Краткий итоговый отчёт KAMITEKA сформирован из локальной SQLite.");
      } catch (error) {
        setStatus(error.message || "Ошибка экспорта PDF.", true);
      } finally {
        if (exportPdf.isConnected) {
          exportPdf.disabled = false;
          exportPdf.textContent = "↓ Скачать итоговый PDF";
        }
      }
      return;
    }
    const enrichProfile = event.target.closest("[data-ci-enrich]");
    if (enrichProfile) {
      enrichProfile.disabled = true;
      enrichProfile.textContent = "Ищу источники…";
      try {
        safeStorage.set("dc-profile-enrich-attempt-" + String(state.selectedCorporateCompany), String(Date.now()));
        const result = await api("/api/corporate-intelligence/companies/" + encodeURIComponent(state.selectedCorporateCompany) + "/enrich-profile", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
          timeoutMs: 45000
        });
        await openCorporateCompany(state.selectedCorporateCompany);
        const added = Array.isArray(result.fields_added) ? result.fields_added.length : 0;
        const successCount = Number(result.sources_successful || 0);
        setStatus("Профиль проверен: источников " + successCount + ", новых полей " + added + (result.errors && result.errors.length ? ", недоступных источников " + result.errors.length : "") + ".");
      } catch (error) {
        enrichProfile.disabled = false;
        enrichProfile.textContent = "✦ Дополнить профиль";
        setStatus(error.message || "Не удалось дополнить профиль.", true);
      }
      return;
    }
    const refreshProfile = event.target.closest("[data-ci-refresh]");
    if (refreshProfile) {
      refreshProfile.disabled = true;
      refreshProfile.textContent = "Обновляю…";
      try { await openCorporateCompany(state.selectedCorporateCompany); }
      finally { refreshProfile.disabled = false; refreshProfile.textContent = "⟳ Обновить"; }
      return;
    }
    const sectionButton = event.target.closest("[data-ci-section]");
    if (sectionButton) {
      const sectionName = sectionButton.dataset.ciSection;
      const dossier = $("dc-company-detail");
      const graphFrame = dossier.querySelector("#dc-partner-shared-graph");
      if (graphFrame) {
        const graphSection = graphFrame.closest(".dc-partner-map-panel");
        const target = sectionName === "graph" ? dossier.querySelector("#dc-ci-graph-full-slot") : dossier.querySelector("#dc-ci-graph-overview-slot");
        if (target && graphSection && graphSection.parentElement !== target) target.append(graphSection);
      }
      dossier.querySelectorAll("[data-ci-section]").forEach((button) => {
        if (button.tagName === "BUTTON" && button.closest(".dc-company-tabs")) button.classList.toggle("is-active", button.dataset.ciSection === sectionName);
      });
      dossier.querySelectorAll("[data-ci-panel]").forEach((panel) => { panel.hidden = panel.dataset.ciPanel !== sectionName; });
      if (sectionButton.closest(".dc-company-tabs")) return;
      if (sectionName === "graph") {
        dossier.querySelectorAll(".dc-company-tabs [data-ci-section]").forEach((button) => button.classList.toggle("is-active", button.dataset.ciSection === "graph"));
        dossier.querySelectorAll("[data-ci-panel]").forEach((panel) => { panel.hidden = panel.dataset.ciPanel !== "graph"; });
      }
      return;
    }
    const copyQuery = event.target.closest("[data-ci-copy-query]");
    if (copyQuery) {
      try { await navigator.clipboard.writeText(copyQuery.dataset.ciCopyQuery || ""); copyQuery.textContent = "Скопировано"; }
      catch (_) { copyQuery.textContent = "Не удалось скопировать"; }
      return;
    }
    const taskAction = event.target.closest("[data-ci-task-status]");
    if (taskAction) {
      taskAction.disabled = true;
      try {
        await api("/api/corporate-intelligence/manual-tasks/" + encodeURIComponent(taskAction.dataset.ciTaskId), {
          method: "PUT", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: taskAction.dataset.ciTaskStatus })
        });
        setStatus("Статус задачи обновлён.");
        await openCorporateCompany(state.selectedCorporateCompany);
      } catch (error) {
        taskAction.disabled = false;
        setStatus(error.message || "Не удалось обновить задачу.", true);
      }
      return;
    }
    const back = event.target.closest("[data-ci-back]");
    if (back) {
      if (profileOnlyMode) {
        window.location.href = "/modules/intelligence-center/?tab=companies";
        return;
      }
      $("dc-company-detail").hidden = true;
      $("dc-company-catalog").hidden = false;
      $("dc-company-searchbar").hidden = false;
      state.selectedCorporateCompany = null;
      safeStorage.remove("dc-selected-corporate-company");
      return;
    }
  });
  $("dc-health-check").addEventListener("click", () => {
    state.storageHealth = null;
    checkStorage();
  });
  $("dc-reindex").addEventListener("click", reindexStorage);
  $("dc-backup").addEventListener("click", () => {
    window.location.href = "/api/data-center/backup";
  });
  $("dc-load-more-runs").addEventListener("click", loadMoreRuns);
  $("dc-create-case").addEventListener("click", createCase);
  $("dc-create-case-secondary").addEventListener("click", createCase);
  $("dc-search-submit").addEventListener("click", globalSearch);
  $("dc-query").addEventListener("keydown", (event) => {
    if (event.key === "Enter") globalSearch();
  });
  $("dc-search-results").addEventListener("click", (event) => {
    const button = event.target.closest("[data-search-open-case]");
    if (button) activateCase(button.dataset.searchOpenCase, button.dataset.searchTarget || "cases");
  });
  $("dc-upload").addEventListener("click", async () => {
    const input = $("dc-file");
    const file = input.files && input.files[0];
    if (!file) {
      setStatus("Сначала выбери файл.", true);
      return;
    }
    const form = new FormData();
    form.append("file", file);
    form.append("source_tool", "manual-upload");
    const button = $("dc-upload");
    button.disabled = true;
    setStatus("Сохраняю исходный файл…");
    try {
      await api("/api/data-center/attachments", { method: "POST", body: form });
      input.value = "";
      await load();
      setTab("attachments");
      setStatus("Файл сохранён в локальном хранилище.");
    } catch (error) {
      setStatus(error.message || "Не удалось сохранить файл.", true);
    } finally {
      button.disabled = false;
    }
  });

  $("dc-attachments").addEventListener("change", (event) => { const box = event.target.closest("[data-select-attachment]"); if (!box) return; const id = String(box.dataset.selectAttachment); const item = state.attachments.find((entry) => String(entry.id) === id); const children = item && !item.parent_attachment_id ? state.attachments.filter((entry) => String(entry.parent_attachment_id || "") === id).map((entry) => String(entry.id)) : []; if (box.checked) { state.selectedAttachments.add(id); children.forEach((childId) => state.selectedAttachments.add(childId)); } else { state.selectedAttachments.delete(id); children.forEach((childId) => state.selectedAttachments.delete(childId)); } updateAttachmentSelection(); renderAttachments(); });
  $("dc-select-all-files").addEventListener("change", (event) => { if (event.target.checked) state.attachments.forEach((item) => state.selectedAttachments.add(String(item.id))); else state.selectedAttachments.clear(); renderAttachments(); });
  $("dc-delete-selected").addEventListener("click", deleteSelectedAttachments);

  $("dc-attachments").addEventListener("click", async (event) => {
    const button = event.target.closest("[data-delete-attachment]");
    if (!button) return;
    const id = button.dataset.deleteAttachment;
    if (!window.confirm("Удалить этот файл из локального хранилища?")) return;
    button.disabled = true;
    try {
      await api("/api/data-center/attachments/" + encodeURIComponent(id), { method: "DELETE" });
      await load();
      setTab("attachments");
      setStatus("Файл удалён.");
    } catch (error) {
      setStatus(error.message || "Не удалось удалить файл.", true);
    }
  });

  $("dc-cases").addEventListener("click", (event) => {
    const button = event.target.closest("[data-activate-case]");
    if (button) activateCase(button.dataset.activateCase);
  });
  $("dc-add-floeintel").addEventListener("click", addFloeIntelReport);
  $("dc-assistant-import-list").addEventListener("click", (event) => {
    const button = event.target.closest("[data-open-assistant-import]");
    if (button) openAssistantImport(button.dataset.openAssistantImport);
  });
  $("dc-assistant-import-records").addEventListener("input", (event) => {
    if (event.target.id === "dc-assistant-record-query") renderAssistantImportRecords(event.target.value);
  });
  $("dc-assistant-import-records").addEventListener("click", async (event) => {
    const processButton = event.target.closest("[data-process-assistant-import]");
    if (processButton) {
      processButton.disabled = true;
      setStatus("Анализирую архив и проверяю совпадения по ФИО и телефону…");
      try {
        const result = await api("/api/assistant-imports/" + encodeURIComponent($("dc-assistant-import-records").dataset.importId), {
          method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({action: "process_all"})
        });
        const auto = result.auto_import || {};
        setStatus("Обработка завершена · найдено кандидатов: " + formatNumber(auto.candidates_found) +
          " · создано: " + formatNumber(auto.created) + " · дополнено: " + formatNumber(auto.merged) +
          " · пропущено: " + formatNumber(auto.skipped) + " · конфликтов: " + formatNumber((auto.conflicts || []).length) +
          ((auto.conflicts || []).length ? " · " + auto.conflicts[0].reason : "") +
          (!auto.candidates_found ? " · В архивном тексте не обнаружены надёжные сочетания ФИО и контактов." : ""));
      } catch (error) {
        setStatus(error.message || "Не удалось обработать архив.", true);
      } finally { processButton.disabled = false; }
      return;
    }
    const button = event.target.closest("[data-add-import-record]");
    if (button) addAssistantImportRecord($("dc-assistant-import-records").dataset.importId, Number(button.dataset.addImportRecord), button);
  });
  $("dc-assistant-import-submit").addEventListener("click", importAssistantPackage);
  $("dc-assistant-import-pdf-submit").addEventListener("click", importAssistantPdf);
  $("dc-assistant-import-example").addEventListener("click", downloadAssistantImportExample);
  $("dc-export").addEventListener("click", () => {
    const payload = {
      exported_at: new Date().toISOString(),
      database: state.overview?.database || {},
      investigations: state.cases,
      runs: state.runs,
      findings: state.findings,
      attachments: state.attachments,
      note: "Экспорт содержит локальную историю запусков и находки активного расследования. Проверьте содержимое перед передачей третьим лицам.",
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "osint-data-center-export.json";
    link.click();
    URL.revokeObjectURL(url);
  });

  const requestedCompanyId = new URLSearchParams(window.location.search).get("company_id");
  const savedTab = safeStorage.get("dc-active-tab");
  const migratedTab = savedTab === "partner-network" ? "companies" : savedTab;
  const initialTab = migratedTab && document.querySelector('[data-dc-tab="' + migratedTab + '"]') ? migratedTab : "overview";

  if (profileOnlyMode) {
    setTab("companies");
    if (!/^[a-f0-9]{24}$/.test(String(requestedCompanyId || ""))) {
      const host = $("dc-company-detail");
      if (host) {
        host.hidden = false;
        host.innerHTML = '<div class="dc-empty">В ссылке отсутствует корректный идентификатор компании.</div><a class="dc-company-back" href="/modules/intelligence-center/?tab=companies">← К реестру компаний</a>';
      }
      setStatus("Не удалось определить компанию по ссылке.", true);
      load();
    } else {
      load().then(() => openCorporateCompany(requestedCompanyId)).catch((error) => {
        const host = $("dc-company-detail");
        if (host) {
          host.hidden = false;
          host.innerHTML = '<div class="dc-empty">Не удалось загрузить профиль компании: ' + esc(error.message || "ошибка") + '</div><a class="dc-company-back" href="/modules/intelligence-center/?tab=companies">← К реестру компаний</a>';
        }
        setStatus(error.message || "Не удалось загрузить профиль компании.", true);
      });
    }
  } else {
    setTab(initialTab);
    load();
    loadAssistantImports().catch((error) => { const node = $("dc-assistant-import-status"); if (node) node.textContent = error.message || "Не удалось загрузить историю импортов."; });
  }
})();