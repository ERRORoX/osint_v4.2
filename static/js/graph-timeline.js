(function () {
  "use strict";

  function init() {
    const button = document.getElementById("graph-open-timeline");
    const drawer = document.getElementById("graph-node-details");
    const summary = document.getElementById("graph-summary");
    if (!button || !drawer) return;

    const labels = {
      node_added: "Объект добавлен",
      edge_added: "Связь добавлена",
      node_removed: "Объект удалён из графа",
      edge_removed: "Связь удалена из графа",
      evidence: "Новое наблюдение источника"
    };

    function closeDrawer() {
      drawer.hidden = true;
      drawer.setAttribute("aria-hidden", "true");
    }

    function add(parent, tag, value, className) {
      const element = document.createElement(tag);
      if (className) element.className = className;
      element.textContent = value == null ? "" : String(value);
      parent.appendChild(element);
      return element;
    }

    function show(items, payload) {
      drawer.replaceChildren();
      const close = document.createElement("button");
      close.type = "button";
      close.className = "graph-drawer-close";
      close.setAttribute("aria-label", "Закрыть панель");
      close.textContent = "×";
      close.addEventListener("click", closeDrawer);
      drawer.appendChild(close);

      add(drawer, "span", "GRAPH INTELLIGENCE", "graph-detail-type");
      add(drawer, "strong", "История связей и объектов");
      add(drawer, "p", "Хронология строится по сохранённым состояниям графа и записям наблюдений источников.");
      if (payload.notice) add(drawer, "p", payload.notice);

      if (!payload.available) {
        add(drawer, "p", payload.reason || "История пока не сформирована.");
      } else if (!items.length) {
        add(drawer, "p", "В истории пока нет событий.");
      }

      items.forEach((item) => {
        const card = document.createElement("section");
        card.className = "graph-timeline-item";
        card.style.cssText = "position:relative;border-left:2px solid var(--border-color, #334155);padding:2px 0 12px 12px;margin:10px 0";
        add(card, "span", labels[item.kind] || "Событие", "graph-detail-type");
        add(card, "strong", item.label || "Без названия");
        const date = item.occurred_at ? new Date(item.occurred_at) : null;
        add(card, "small", date && !Number.isNaN(date.getTime()) ? date.toLocaleString("ru-RU") : (item.occurred_at || "Время не указано"));
        if (item.details) add(card, "p", item.details);
        const meta = [item.source, item.tool_id,
          typeof item.confidence === "number" ? "уверенность " + Math.round(item.confidence * 100) + "%" : ""]
          .filter(Boolean).join(" · ");
        if (meta) add(card, "small", meta);
        if (item.source_url) {
          const link = document.createElement("a");
          link.href = item.source_url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.textContent = "Открыть источник";
          card.appendChild(link);
        }
        drawer.appendChild(card);
      });

      drawer.hidden = false;
      drawer.setAttribute("aria-hidden", "false");
    }

    button.addEventListener("click", async () => {
      button.disabled = true;
      button.textContent = "Загрузка…";
      if (summary) summary.textContent = "Загрузка истории графа…";
      try {
        const response = await fetch("/api/graph/timeline?limit=200", {
          headers: { Accept: "application/json" }
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || "Не удалось загрузить историю.");
        const items = Array.isArray(payload.items) ? payload.items : [];
        show(items, payload);
        if (summary) summary.textContent = "Событий в истории: " + items.length;
      } catch (error) {
        show([], { available: false, reason: error.message || "Ошибка запроса." });
        if (summary) summary.textContent = "Не удалось загрузить историю графа.";
      } finally {
        button.disabled = false;
        button.textContent = "История связей";
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();