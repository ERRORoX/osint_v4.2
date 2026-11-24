(() => {
  "use strict";
  const form = document.getElementById("unifiedSearchForm");
  const input = document.getElementById("unifiedQuery");
  const button = document.getElementById("unifiedSearchButton");
  const status = document.getElementById("unifiedStatus");
  const results = document.getElementById("unifiedResults");
  const summary = document.getElementById("unifiedSummary");

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = String(text);
    return node;
  };

  function setStatus(message, state) {
    status.textContent = message;
    status.dataset.state = state || "";
  }

  function render(data) {
    summary.hidden = false;
    document.getElementById("metricType").textContent = data.type || "—";
    document.getElementById("metricModules").textContent =
      (data.summary?.modules_completed ?? 0) + "/" + (data.summary?.modules_total ?? 0);
    document.getElementById("metricUrls").textContent = data.summary?.unique_public_urls ?? 0;
    document.getElementById("metricLocal").textContent =
      (data.summary?.local_archive_matches ?? 0) + (data.summary?.local_people_matches ?? 0);

    results.replaceChildren();
    const modules = data.modules || {};
    Object.entries(modules).forEach(([name, item]) => {
      if (name === "local-databases") return;
      const card = el("article", "result-card");
      card.append(el("h2", "", name + (item.success ? " · готово" : " · ошибка")));
      card.append(el("pre", "", item.output || item.error || "Источник не вернул текстовый результат."));
      results.append(card);
    });

    const findings = Array.isArray(data.findings) ? data.findings : [];
    if (findings.length) {
      const card = el("article", "result-card");
      card.append(el("h2", "", "Объединённые публичные результаты (" + findings.length + ")"));
      findings.slice(0, 100).forEach(item => {
        const row = el("div", "finding");
        const label = item.title || item.domain || item.url || "Публичное совпадение";
        if (item.url && /^https?:\/\//i.test(item.url)) {
          const link = el("a", "", label);
          link.href = item.url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          row.append(link);
        } else {
          row.append(el("strong", "", label));
        }
        if (item.source) row.append(el("small", "", "Источник: " + item.source));
        if (item.snippet) row.append(el("small", "", item.snippet));
        card.append(row);
      });
      results.append(card);
    }

    const local = data.local_archive?.results || [];
    const people = data.local_people?.results || [];
    if (local.length || people.length) {
      const card = el("article", "result-card");
      card.append(el("h2", "", "Локальная база расследований"));
      [...local.map(item => "[Архив] " + (item.title || item.value || "Совпадение")),
       ...people.map(item => "[Люди] " + (item.full_name || "Запись") + " · ID " + item.id)]
        .slice(0, 100).forEach(line => card.append(el("div", "finding", line)));
      results.append(card);
    }

    const errors = [...(data.local_errors || [])];
    Object.entries(modules).forEach(([name, item]) => {
      if (!item.success && item.error) errors.push(name + ": " + item.error);
    });
    if (errors.length) {
      const card = el("article", "result-card");
      card.append(el("h2", "", "Предупреждения"));
      card.append(el("pre", "", errors.join("\n")));
      results.append(card);
    }
    if (!results.children.length) results.append(el("div", "empty", "Источники не вернули результатов. Попробуй другой запрос или проверь доступность модулей."));
  }

  async function execute(query, authorized) {
    const response = await fetch("/api/osint/unified-search", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ query, ...(authorized ? { authorized: true } : {}) })
    });
    const data = await response.json().catch(() => ({}));
    if (response.status === 403 && data.requires_authorization) return { authorizationRequired: true };
    if (response.status >= 500) throw new Error(data.error || "Внутренняя ошибка сервера (" + response.status + ").");
    if (!data || (!data.type && data.error)) throw new Error(data.error || "Сервер вернул пустой ответ.");
    return data;
  }

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const query = input.value.trim();
    if (query.length < 2) {
      setStatus("Введи запрос длиной не менее двух символов.", "error");
      input.focus();
      return;
    }
    button.disabled = true;
    button.textContent = "ПОИСК…";
    setStatus("Определяю тип запроса и запускаю подходящие источники…", "running");
    results.replaceChildren(el("div", "empty", "Выполняется поиск…"));
    summary.hidden = true;
    try {
      let data = await execute(query, false);
      if (data.authorizationRequired) {
        const approved = window.confirm("Подтверди, что это твой email/номер или у тебя есть разрешение на проверку.");
        if (!approved) {
          setStatus("Поиск отменён.", "warning");
          results.replaceChildren(el("div", "empty", "Проверка не запускалась."));
          return;
        }
        data = await execute(query, true);
      }
      render(data);
      const ok = data.success || (data.summary?.local_archive_matches || 0) > 0 || (data.summary?.local_people_matches || 0) > 0;
      setStatus(ok ? "Поиск завершён. Проверь найденные источники." : "Поиск завершён, но совпадений не найдено. См. предупреждения ниже.", ok ? "success" : "warning");
    } catch (error) {
      results.replaceChildren(el("div", "empty", error.message || "Не удалось выполнить поиск."));
      setStatus(error.message || "Ошибка поиска.", "error");
    } finally {
      button.disabled = false;
      button.textContent = "ИСКАТЬ";
    }
  });
})();
