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
            <p class="tool-cli-desc">Проверка адреса по подключённым источникам. Используйте только собственный email или адрес, на проверку которого у вас есть разрешение.</p>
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
          </div>
          <label class="go-consent" for="go-authorized">
            <input type="checkbox" id="go-authorized" required>
            <span>Подтверждаю, что адрес принадлежит мне или у меня есть разрешение на его проверку.</span>
          </label>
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
      <section class="tool-view-section tool-view-section--results">
        <h2 class="tool-view-section__title">РЕЗУЛЬТАТЫ ПО ИСТОЧНИКАМ</h2>
        <div id="go-results" class="tool-google-osint-results tool-results-overview"></div>
      </section>
    </div>
  `;

  const form = container.querySelector("#form-google-osint");
  const emailInput = form.querySelector("#go-email");
  const emailHint = form.querySelector("#go-email-hint");
  const consent = form.querySelector("#go-authorized");
  const statusEl = container.querySelector("#go-status");
  const terminalEl = container.querySelector("#go-terminal");
  const resultsEl = container.querySelector("#go-results");
  const btn = form.querySelector("#btn-go-run");
  const exportBtn = form.querySelector("#btn-go-export");
  const clearBtn = form.querySelector("#btn-go-clear");
  let lastReport = null;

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

    if (!validateEmail()) {
      statusEl.textContent = "Введите корректный email.";
      statusEl.className = "tool-cli-status error";
      emailInput.focus();
      return;
    }
    if (!consent.checked) {
      statusEl.textContent = "Подтвердите право на проверку этого адреса.";
      statusEl.className = "tool-cli-status error";
      consent.focus();
      return;
    }
    if (!run_holehe && !run_h8mail) {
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
      const data = await apiRun(TOOL_ID, { email, run_holehe, run_h8mail, authorized: true });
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
      ].join("\n");

      renderSummary(resultsEl, email, results, summary, seconds);
      const cards = [
        { id: "holehe", title: "Holehe", output: results.holehe?.output || "Источник не запускался.", success: results.holehe?.success },
        { id: "h8mail", title: "h8mail", output: results.h8mail?.output || "Источник не запускался.", success: results.h8mail?.success },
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
