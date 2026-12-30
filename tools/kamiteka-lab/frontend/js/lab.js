(() => {
  const output = document.getElementById("lab-output");
  const status = document.getElementById("lab-status");
  const buttons = Array.from(document.querySelectorAll(".lab-run"));
  const stateLabels = {
    check_and_prepare: document.getElementById("state-check"),
    amass_passive: document.getElementById("state-amass")
  };
  const names = {
    check_and_prepare: "Проверка Kali и подготовка папок",
    amass_passive: "Пассивный поиск поддоменов"
  };

  async function runTask(action, button) {
    if (buttons.some(item => item.disabled)) return;
    buttons.forEach(item => item.disabled = true);
    if (stateLabels[action]) stateLabels[action].textContent = "ВЫПОЛНЯЕТСЯ";
    status.textContent = "Выполняется: " + names[action];
    output.textContent = "Задание запущено на компьютере с OSINT Panel. Ожидаем результат…";
    try {
      const response = await fetch("/api/tools/kamiteka-lab/run", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({action})
      });
      const data = await response.json();
      output.textContent = data.output || data.error || JSON.stringify(data, null, 2);
      if (data.report_path) output.textContent += "\n\nОтчёт: " + data.report_path;
      if (data.result_path) output.textContent += "\nФайл результатов: " + data.result_path;
      status.textContent = data.success ? "Завершено успешно" : "Завершено с ошибкой";
      if (stateLabels[action]) stateLabels[action].textContent = data.success ? "ВЫПОЛНЕНО" : "ОШИБКА";
      if (action === "check_and_prepare" && data.success) {
        stateLabels.amass_passive.textContent = "ГОТОВО К ЗАПУСКУ";
      }
    } catch (error) {
      output.textContent = "Не удалось связаться с backend OSINT Panel: " + error.message;
      status.textContent = "Ошибка запроса";
      if (stateLabels[action]) stateLabels[action].textContent = "ОШИБКА";
    } finally {
      buttons.forEach(item => item.disabled = false);
    }
  }

  buttons.forEach(button => button.addEventListener("click", () => {
    runTask(button.dataset.action, button);
  }));
})();
