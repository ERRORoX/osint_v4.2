(() => {
  const buttons = Array.from(document.querySelectorAll(".lab-run"));
  const overallOutput = document.getElementById("lab-output");
  const overallStatus = document.getElementById("lab-status");
  const storageKey = "kamiteka-lab-task-status-v1";
  const taskConfig = {
    check_and_prepare: {
      state: "state-check", meta: "meta-check", output: "output-check",
      name: "Проверка Kali и подготовка папок"
    },
    amass_passive: {
      state: "state-amass", meta: "meta-amass", output: "output-amass",
      name: "Пассивный поиск поддоменов"
    }
  };
  let history = {};
  let running = false;

  try {
    history = JSON.parse(localStorage.getItem(storageKey) || "{}") || {};
  } catch (_) {
    history = {};
  }

  function saveHistory() {
    try { localStorage.setItem(storageKey, JSON.stringify(history)); } catch (_) {}
  }

  function setState(action, label, kind, meta, output) {
    const cfg = taskConfig[action];
    if (!cfg) return;
    const state = document.getElementById(cfg.state);
    state.textContent = label;
    state.className = "lab-state " + (kind || "state-pending");
    if (meta !== undefined) document.getElementById(cfg.meta).textContent = meta;
    if (output !== undefined) document.getElementById(cfg.output).textContent = output;
  }

  function updateSummary() {
    const values = Object.values(history);
    const done = values.filter(item => item && item.status === "success").length;
    const failed = values.filter(item => item && item.status === "error").length;
    const pending = buttons.length - done - failed;
    document.getElementById("summary-total").textContent = "Заданий: " + buttons.length;
    document.getElementById("summary-done").textContent = "Выполнено: " + done;
    document.getElementById("summary-failed").textContent = "Ошибок: " + failed;
    document.getElementById("summary-pending").textContent = "Ожидают: " + Math.max(0, pending);
  }

  function restoreHistory() {
    Object.entries(taskConfig).forEach(([action, cfg]) => {
      const item = history[action];
      if (!item) return;
      const label = item.status === "success" ? "ВЫПОЛНЕНО" : item.status === "error" ? "ОШИБКА" : "ПОСЛЕДНИЙ ЗАПУСК";
      const kind = item.status === "success" ? "state-success" : item.status === "error" ? "state-error" : "state-pending";
      const meta = [
        item.completedAt ? "Завершено: " + item.completedAt : "",
        item.duration ? "Время: " + item.duration : "",
        item.reportPath ? "Отчёт: " + item.reportPath : ""
      ].filter(Boolean).join(" · ") || "Последний запуск сохранён в этом браузере";
      setState(action, label, kind, meta, item.output || "Ответ сервера не сохранён.");
    });
    updateSummary();
  }

  async function runTask(action) {
    if (running || !taskConfig[action]) return;
    running = true;
    buttons.forEach(button => button.disabled = true);
    const cfg = taskConfig[action];
    const started = Date.now();
    const startedAt = new Date(started).toLocaleString("ru-RU");
    setState(action, "ЗАПРОС ОТПРАВЛЕН", "state-running", "Отправлено: " + startedAt, "Ожидаем ответ backend…");
    overallStatus.textContent = "Запрос отправлен";
    overallOutput.textContent = cfg.name + "\nВремя отправки: " + startedAt + "\nОжидание ответа от OSINT Panel…";

    try {
      const response = await fetch("/api/tools/kamiteka-lab/run", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({action})
      });
      const raw = await response.text();
      let data;
      try { data = JSON.parse(raw); }
      catch (_) { throw new Error("Backend вернул не JSON (HTTP " + response.status + "): " + raw.slice(0, 500)); }

      const finished = Date.now();
      const completedAt = new Date(finished).toLocaleString("ru-RU");
      const duration = ((finished - started) / 1000).toFixed(1) + " сек.";
      const success = response.ok && data.success === true;
      const output = [
        "HTTP: " + response.status,
        "Результат: " + (success ? "задание выполнено" : "задание завершилось ошибкой"),
        data.output || data.error || JSON.stringify(data, null, 2),
        data.report_path ? "Отчёт: " + data.report_path : "",
        data.result_path ? "Файл результатов: " + data.result_path : ""
      ].filter(Boolean).join("\n\n");
      history[action] = {
        status: success ? "success" : "error",
        completedAt, duration, output,
        reportPath: data.report_path || data.result_path || ""
      };
      saveHistory();
      setState(action, success ? "ВЫПОЛНЕНО" : "ОШИБКА", success ? "state-success" : "state-error",
        "Завершено: " + completedAt + " · " + duration, output);
      overallStatus.textContent = success ? "Выполнено успешно" : "Запрос завершился ошибкой";
      overallOutput.textContent = cfg.name + "\n" + output;
    } catch (error) {
      const completedAt = new Date().toLocaleString("ru-RU");
      const output = "Не удалось подтвердить выполнение запроса.\n" + error.message;
      history[action] = {status: "error", completedAt, duration: ((Date.now() - started) / 1000).toFixed(1) + " сек.", output};
      saveHistory();
      setState(action, "ОШИБКА", "state-error", "Ошибка: " + completedAt, output);
      overallStatus.textContent = "Ошибка запроса";
      overallOutput.textContent = cfg.name + "\n" + output;
    } finally {
      running = false;
      buttons.forEach(button => button.disabled = false);
      updateSummary();
    }
  }

  buttons.forEach(button => button.addEventListener("click", () => runTask(button.dataset.action)));
  restoreHistory();
})();
