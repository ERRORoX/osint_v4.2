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

    async function addReplayControls() {
      const section = document.createElement("section");
      section.className = "graph-replay-controls";
      section.style.cssText = "border:1px solid var(--border-color, #334155);border-radius:10px;padding:12px;margin:12px 0;background:rgba(100,116,139,.08)";
      add(section, "strong", "Воспроизведение графа");
      add(section, "p", "Выберите сохранённый снимок. Просмотр не меняет данные расследования.");
      drawer.appendChild(section);

      const response = await fetch("/api/graph/replay", { headers: { Accept: "application/json" } });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Не удалось получить снимки графа.");
      const snapshots = Array.isArray(payload.snapshots) ? payload.snapshots : [];
      if (!snapshots.length) {
        add(section, "p", "Сохранённых снимков пока нет. Они создаются при изменении и сохранении графа.");
        return;
      }

      let activeIndex = snapshots.length - 1;
      const dateLabel = add(section, "small", "");
      const countLabel = add(section, "small", "");
      const range = document.createElement("input");
      range.type = "range";
      range.min = "0";
      range.max = String(snapshots.length - 1);
      range.step = "1";
      range.value = String(activeIndex);
      range.style.width = "100%";
      range.setAttribute("aria-label", "Выбрать снимок графа по времени");
      section.appendChild(range);

      const controls = document.createElement("div");
      controls.style.cssText = "display:flex;gap:8px;flex-wrap:wrap;margin-top:8px";
      const previous = add(controls, "button", "← Предыдущий");
      previous.type = "button";
      const next = add(controls, "button", "Следующий →");
      next.type = "button";
      const exit = add(controls, "button", "Вернуться к текущему графу");
      exit.type = "button";
      section.appendChild(controls);

      const formatDate = value => {
        const date = new Date(value);
        return Number.isNaN(date.getTime()) ? String(value || "Время не указано") : date.toLocaleString("ru-RU");
      };
      const updateLabels = () => {
        const snapshot = snapshots[activeIndex];
        dateLabel.textContent = formatDate(snapshot.captured_at);
        countLabel.textContent = snapshot.node_count + " узлов · " + snapshot.edge_count + " связей · снимок " + (activeIndex + 1) + " из " + snapshots.length;
        range.value = String(activeIndex);
        previous.disabled = activeIndex <= 0;
        next.disabled = activeIndex >= snapshots.length - 1;
      };

      let requestSequence = 0;
      const replay = async index => {
        activeIndex = Math.max(0, Math.min(snapshots.length - 1, index));
        updateLabels();
        const sequence = ++requestSequence;
        const snapshot = snapshots[activeIndex];
        try {
          const result = await fetch("/api/graph/replay?snapshot_id=" + encodeURIComponent(snapshot.id), {
            headers: { Accept: "application/json" }
          });
          const body = await result.json();
          if (!result.ok) throw new Error(body.error || "Не удалось загрузить снимок.");
          if (sequence !== requestSequence) return;
          document.dispatchEvent(new CustomEvent("graph:replay", {
            detail: { graph: body.snapshot.graph, snapshot: body.snapshot }
          }));
        } catch (error) {
          if (sequence === requestSequence) {
            add(section, "p", error.message || "Ошибка воспроизведения.");
          }
        }
      };

      range.addEventListener("input", () => {
        activeIndex = Number(range.value);
        updateLabels();
      });
      range.addEventListener("change", () => replay(Number(range.value)));
      previous.addEventListener("click", () => replay(activeIndex - 1));
      next.addEventListener("click", () => replay(activeIndex + 1));
      exit.addEventListener("click", () => {
        requestSequence++;
        document.dispatchEvent(new CustomEvent("graph:replay-exit"));
      });
      updateLabels();
      await replay(activeIndex);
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
        try {
          await addReplayControls();
        } catch (replayError) {
          add(drawer, "p", "Воспроизведение снимков недоступно: " + (replayError.message || "ошибка"));
        }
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