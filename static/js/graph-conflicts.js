(function () {
  "use strict";

  const button = document.getElementById("graph-check-conflicts");
  const drawer = document.getElementById("graph-node-details");
  const summary = document.getElementById("graph-summary");
  if (!button || !drawer) return;

  const addText = (parent, tag, value, className) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = value == null ? "" : String(value);
    parent.appendChild(node);
    return node;
  };

  function showMessage(title, message) {
    drawer.replaceChildren();
    const close = document.createElement("button");
    close.type = "button";
    close.className = "graph-drawer-close";
    close.setAttribute("aria-label", "Закрыть панель");
    close.textContent = "×";
    close.addEventListener("click", () => { drawer.hidden = true; drawer.setAttribute("aria-hidden", "true"); });
    drawer.appendChild(close);
    addText(drawer, "span", "АНАЛИЗ ИСТОЧНИКОВ", "graph-detail-type");
    addText(drawer, "strong", title);
    addText(drawer, "p", message);
    drawer.hidden = false;
    drawer.setAttribute("aria-hidden", "false");
  }

  function render(items) {
    drawer.replaceChildren();
    const close = document.createElement("button");
    close.type = "button";
    close.className = "graph-drawer-close";
    close.setAttribute("aria-label", "Закрыть панель");
    close.textContent = "×";
    close.addEventListener("click", () => { drawer.hidden = true; drawer.setAttribute("aria-hidden", "true"); });
    drawer.appendChild(close);
    addText(drawer, "span", "GRAPH INTELLIGENCE", "graph-detail-type");
    addText(drawer, "strong", "Расхождения в данных");
    addText(drawer, "p", items.length
      ? "Найдены разные значения одного атрибута для одной сущности. Проверьте даты и первоисточники: это кандидаты на проверку, а не доказанные ошибки."
      : "Для текущего расследования сопоставимых утверждений с разными значениями не найдено.");

    items.forEach((item) => {
      const card = document.createElement("section");
      card.className = "graph-conflict-item";
      card.style.cssText = "border:1px solid var(--border-color, #334155);border-radius:10px;padding:10px;margin:10px 0";
      addText(card, "span", item.entity_type + " · " + item.category, "graph-detail-type");
      addText(card, "strong", item.entity_label + " — " + item.attribute);
      addText(card, "p", item.source_count + " инструментов · " + item.observation_count + " наблюдений");
      (item.values || []).forEach((value) => {
        const valueBlock = document.createElement("div");
        valueBlock.style.cssText = "margin:8px 0;padding:8px;background:rgba(100,116,139,.10);border-radius:8px";
        addText(valueBlock, "strong", value.value);
        (value.observations || []).forEach((observation) => {
          const meta = [observation.source, observation.module_id, observation.observed_at,
            typeof observation.confidence === "number" ? "уверенность " + Math.round(observation.confidence * 100) + "%" : ""]
            .filter(Boolean).join(" · ");
          addText(valueBlock, "small", meta || "Источник не указан");
          if (observation.source_url) {
            const link = document.createElement("a");
            link.href = observation.source_url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Открыть источник";
            valueBlock.appendChild(link);
          }
        });
        card.appendChild(valueBlock);
      });
      addText(card, "p", item.notice || "Требуется ручная проверка.");
      drawer.appendChild(card);
    });
    drawer.hidden = false;
    drawer.setAttribute("aria-hidden", "false");
  }

  button.addEventListener("click", async () => {
    button.disabled = true;
    button.textContent = "Проверка…";
    if (summary) summary.textContent = "Сопоставление утверждений источников…";
    try {
      const response = await fetch("/api/graph/conflicts", { headers: { Accept: "application/json" } });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Не удалось проверить данные.");
      const items = Array.isArray(payload.items) ? payload.items : [];
      render(items);
      if (summary) summary.textContent = items.length
        ? "Найдено кандидатов на проверку: " + items.length
        : "Различающихся утверждений не найдено.";
    } catch (error) {
      showMessage("Проверка не выполнена", error.message || "Ошибка запроса.");
      if (summary) summary.textContent = "Ошибка проверки расхождений.";
    } finally {
      button.disabled = false;
      button.textContent = "Проверить расхождения";
    }
  });
})();