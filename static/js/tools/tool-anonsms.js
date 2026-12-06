/**
 * AnonSMS — Textbelt UI.
 * Сохраняет существующий backend-контракт: GET /api/tools/anonsms/status и apiRun("anonsms", params).
 */
import { apiRun } from "../app-core.js";

const TOOL_ID = "anonsms";
const HISTORY_LIMIT = 20;

function escapeHtml(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);
}

function maskPhone(value) {
  const digits = String(value || "").replace(/\D/g, "");
  return digits.length > 4 ? "•••• " + digits.slice(-4) : digits;
}

function isGsm7(text) {
  // GSM 03.38 basic alphabet + extension characters.
  const basic = "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà";
  const extended = "^{}\\\\[~]|€";
  for (const char of text) {
    if (!basic.includes(char) && !extended.includes(char)) return false;
  }
  return true;
}

function getSmsCapacity(text) {
  if (isGsm7(text)) {
    const units = Array.from(text).reduce((sum, char) => sum + ("^{}\\\\[~]|€".includes(char) ? 2 : 1), 0);
    return { encoding: "GSM-7", units, limit: 160 };
  }
  const units = Array.from(text).reduce((sum, char) => sum + (char.codePointAt(0) > 0xffff ? 2 : 1), 0);
  return { encoding: "Unicode", units, limit: 70 };
}

function truncateToSingleSms(text) {
  const gsm = isGsm7(text);
  const limit = gsm ? 160 : 70;
  const extension = "^{}\\\\[~]|€";
  let units = 0;
  let result = "";
  for (const char of Array.from(text)) {
    const cost = gsm ? (extension.includes(char) ? 2 : 1) : (char.codePointAt(0) > 0xffff ? 2 : 1);
    if (units + cost > limit) break;
    result += char;
    units += cost;
  }
  return result;
}

function countSmsSegments(text) {
  if (!text) return { chars: 0, segments: 0, encoding: "—", limit: 160, units: 0 };
  const capacity = getSmsCapacity(text);
  return { chars: Array.from(text).length, segments: 1, ...capacity };
}

function formatDate(value) {
  try {
    let normalized = String(value || "");
    if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(normalized)) normalized = normalized.replace(" ", "T") + "Z";
    return new Date(normalized).toLocaleString("ru-RU", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
  } catch (_) { return ""; }
}

function formatAnonsmsResult(r) {
  if (!r || typeof r !== "object") return String(r ?? "Нет данных от сервиса.");
  const lines = [];
  if (r.success === true) lines.push("SMS принято сервисом Textbelt");
  const msgId = r.textId ?? r.id;
  if (msgId != null) lines.push("ID сообщения: " + msgId);
  if (r.quotaRemaining != null) lines.push("Остаток квоты по ответу сервиса: " + r.quotaRemaining);
  if (r.error) lines.push(String(r.error));
  return lines.join("\n") || JSON.stringify(r, null, 2);
}

export function initPanel(container) {
  if (container.dataset.inited) return;
  container.dataset.inited = "1";
  container.innerHTML = `
    <div class="anonsms-shell">
      <section class="anonsms-intro">
        <div class="anonsms-kicker"><span class="anonsms-live-dot"></span> TEXTBELT GATEWAY</div>
        <div class="anonsms-heading-row">
          <div><h2>AnonSMS</h2><p>Отправка SMS через Textbelt</p></div>
          <span class="anonsms-mode"><span></span><b id="anonsms-mode-label">Проверяем режим</b></span>
        </div>
        <p class="anonsms-disclaimer">Бесплатный ключ Textbelt обычно ограничен одним SMS в сутки. Это не гарантирует анонимность: провайдер может обрабатывать технические данные отправки.</p>
      </section>

      <div class="anonsms-grid">
        <section class="anonsms-card anonsms-compose">
          <div class="anonsms-card-head"><div><span class="anonsms-eyebrow">MESSAGE</span><h3>Новое сообщение</h3></div><span class="anonsms-step">01</span></div>
          <form id="form-anonsms" novalidate>
            <div class="anonsms-field">
              <label for="anonsms-country">Страна / международный код</label>
              <div class="anonsms-phone-grid">
                <div class="anonsms-country-wrap"><span>+</span><input id="anonsms-country" type="text" name="country_code" inputmode="numeric" autocomplete="tel-country-code" maxlength="3" list="anonsms-country-list" value="7" aria-label="Международный код страны"><datalist id="anonsms-country-list"><option value="7" label="Россия / Казахстан"></option><option value="992" label="Таджикистан"></option><option value="998" label="Узбекистан"></option><option value="48" label="Польша"></option><option value="1" label="США / Канада"></option><option value="44" label="Великобритания"></option><option value="49" label="Германия"></option><option value="33" label="Франция"></option><option value="90" label="Турция"></option><option value="971" label="ОАЭ"></option><option value="91" label="Индия"></option><option value="86" label="Китай"></option><option value="380" label="Украина"></option><option value="375" label="Беларусь"></option><option value="995" label="Грузия"></option><option value="374" label="Армения"></option><option value="996" label="Кыргызстан"></option></datalist></div>
                <div class="anonsms-number-wrap"><input id="anonsms-number" type="tel" name="phone_number" inputmode="tel" autocomplete="tel-national" placeholder="999 123-45-67" maxlength="18" aria-label="Номер телефона"></div>
              </div>
              <small>Введите номер получателя без международного префикса.</small>
            </div>
            <div class="anonsms-field">
              <div class="anonsms-label-row"><label for="anonsms-message">Текст сообщения</label><span id="anonsms-char-count">0 / 160 единиц</span></div>
              <textarea id="anonsms-message" name="message" rows="5" maxlength="160" placeholder="Введите текст SMS…" required></textarea>
              <div class="anonsms-message-meta"><span id="anonsms-encoding">Кодировка: —</span><strong id="anonsms-segments">0 / 160 единиц</strong></div><small id="anonsms-limit-hint">Одно SMS: до 160 единиц GSM-7 или до 70 единиц Unicode. При достижении лимита ввод остановится.</small>
            </div>
            <div id="countdown-anonsms" class="anonsms-quota-note" role="status" aria-live="polite"><span class="anonsms-spinner"></span> Проверяем доступность бесплатной квоты…</div>
            <div id="form-error-anonsms" class="anonsms-error" role="alert" hidden></div>
            <button type="submit" id="anonsms-submit" class="anonsms-submit"><span>Отправить SMS</span><span aria-hidden="true">→</span></button>
            <p class="anonsms-submit-hint">Одно сообщение ограничено 160 единицами GSM-7 или 70 единицами Unicode. Лишние символы не принимаются.</p>
          </form>
        </section>

        <aside class="anonsms-side">
          <section class="anonsms-card anonsms-quota-card">
            <div class="anonsms-card-head"><div><span class="anonsms-eyebrow">DAILY LIMIT</span><h3>Бесплатная квота</h3></div><span class="anonsms-quota-icon">◷</span></div>
            <div class="anonsms-quota-number"><strong id="anonsms-quota-count">—</strong><span id="anonsms-quota-label">бесплатная квота</span></div>
            <div class="anonsms-quota-track"><span id="anonsms-quota-bar"></span></div>
            <p id="anonsms-quota-caption">Получаем актуальный статус у локального сервера.</p>
            <a class="anonsms-settings-link" href="/p/settings/">Настройки API-ключа <span>↗</span></a>
          </section>
          <section class="anonsms-card anonsms-guide">
            <span class="anonsms-eyebrow">BEFORE SENDING</span><h3>Полезно знать</h3>
            <ul>
              <li><b>GSM-7</b><span>До 160 единиц. Некоторые специальные символы занимают 2 единицы.</span></li>
              <li><b>Unicode</b><span>Русский текст и другие Unicode-символы: до 70 единиц.</span></li>
              <li><b>Лимит</b><span>Бесплатная квота контролируется Textbelt, а не браузером.</span></li>
            </ul>
          </section>
        </aside>
      </div>

      <section class="anonsms-card anonsms-result-card">
        <div class="anonsms-card-head"><div><span class="anonsms-eyebrow">DELIVERY RESPONSE</span><h3>Результат отправки</h3></div><span class="anonsms-step">02</span></div>
        <div id="result-anonsms" class="anonsms-result-empty" role="status" aria-live="polite"><span class="anonsms-result-mark">↗</span><div><strong>Пока нет отправок</strong><p>Ответ Textbelt и идентификатор сообщения появятся здесь.</p></div></div>
      </section>

      <section class="anonsms-card anonsms-history-card">
        <div class="anonsms-card-head"><div><span class="anonsms-eyebrow">SQLITE DATABASE</span><h3>История отправок</h3></div><button type="button" id="anonsms-history-clear" class="anonsms-clear" hidden>Очистить историю</button></div>
        <input id="anonsms-history-search" type="search" class="anonsms-history-search" placeholder="Поиск по номеру или тексту сообщения…" aria-label="Поиск в истории">
        <div id="anonsms-history" class="anonsms-history-empty">Загружаем историю из базы данных панели…</div>
        <button type="button" id="anonsms-history-more" class="anonsms-clear" hidden>Загрузить ещё</button>
      </section>
    </div>
  `;

  const style = document.createElement("style");
  style.textContent = `
    .anonsms-shell{max-width:1120px;margin:0 auto;padding:clamp(14px,2.4vw,28px);color:#e8f0fa;font-family:Inter,ui-sans-serif,system-ui,sans-serif}
    .anonsms-intro{margin:0 0 18px}.anonsms-kicker,.anonsms-eyebrow{font:700 10px/1.3 ui-monospace,monospace;letter-spacing:.16em;color:#69baff}.anonsms-kicker{display:flex;align-items:center;gap:8px}.anonsms-live-dot,.anonsms-mode span{width:7px;height:7px;border-radius:50%;background:#32d69a;box-shadow:0 0 10px #32d69a}
    .anonsms-heading-row{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:10px 0}.anonsms-heading-row h2{font-size:clamp(25px,4vw,34px);letter-spacing:-.04em;margin:0;color:#f4f8ff}.anonsms-heading-row p{margin:4px 0 0;color:#91a7bd;font-size:13px}.anonsms-mode{display:inline-flex;align-items:center;gap:8px;border:1px solid #24523f;background:#10251f;color:#91e7bd;padding:8px 11px;border-radius:999px;font-size:11px;white-space:nowrap}.anonsms-disclaimer{max-width:760px;margin:12px 0 0;padding:10px 12px;border-left:2px solid #4d9dd9;background:#0b1b2a;color:#9eb3c8;font-size:12px;line-height:1.55;border-radius:0 8px 8px 0}
    .anonsms-grid{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(260px,.85fr);gap:14px;align-items:start}.anonsms-side{display:grid;gap:14px}.anonsms-card{min-width:0;background:linear-gradient(145deg,#0d1927,#0a1420);border:1px solid #22384d;border-radius:13px;padding:clamp(14px,2vw,20px);box-shadow:0 10px 28px #0002}.anonsms-card-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:18px}.anonsms-card-head h3{margin:5px 0 0;font-size:16px;color:#eff6ff;letter-spacing:-.02em}.anonsms-step{font:600 11px ui-monospace,monospace;color:#63829e}.anonsms-field{margin:0 0 17px}.anonsms-field label{display:block;color:#dce8f5;font-size:12px;font-weight:650;margin-bottom:8px}.anonsms-phone-grid{display:grid;grid-template-columns:104px minmax(0,1fr);gap:8px}.anonsms-country-wrap,.anonsms-number-wrap{display:flex;align-items:center;background:#07111c;border:1px solid #2a4055;border-radius:8px;min-width:0}.anonsms-country-wrap>span{padding-left:12px;color:#7e9ab4}.anonsms-country-wrap input,.anonsms-number-wrap input{width:100%;min-width:0;border:0!important;outline:0!important;background:transparent!important;color:#f0f6ff!important;padding:12px 10px!important;font:500 14px ui-monospace,monospace!important;box-shadow:none!important}.anonsms-number-wrap input{padding-left:13px!important}.anonsms-field small{display:block;margin-top:7px;color:#70879d;font-size:10px}.anonsms-label-row{display:flex;align-items:center;justify-content:space-between;gap:10px}.anonsms-label-row span{color:#7d96ad;font:10px ui-monospace,monospace}.anonsms-field textarea{display:block;width:100%;min-height:130px;resize:vertical;box-sizing:border-box;border:1px solid #2a4055;border-radius:8px;background:#07111c;color:#f0f6ff;padding:13px;font:13px/1.55 Inter,ui-sans-serif,system-ui,sans-serif;outline:none}.anonsms-field textarea:focus,.anonsms-country-wrap:focus-within,.anonsms-number-wrap:focus-within{border-color:#4ca9ee;box-shadow:0 0 0 3px #268bd51c}.anonsms-message-meta{display:flex;justify-content:space-between;gap:8px;margin-top:7px;color:#748da5;font-size:10px}.anonsms-message-meta strong{color:#9fc9ed;font-weight:600}.anonsms-quota-note{display:flex;align-items:center;gap:9px;padding:11px 12px;margin:2px 0 14px;background:#0b1c2a;border:1px solid #1e3c54;border-radius:8px;color:#9eb7ce;font-size:11px;line-height:1.45}.anonsms-quota-note.ready{border-color:#245640;background:#10241e;color:#a1e5c1}.anonsms-quota-note.blocked{border-color:#654b2b;background:#251c12;color:#e9c58f}.anonsms-spinner{width:12px;height:12px;border:2px solid #42627c;border-top-color:#6bc1ff;border-radius:50%;animation:anonsms-spin .8s linear infinite;flex:0 0 auto}@keyframes anonsms-spin{to{transform:rotate(360deg)}}.anonsms-error{margin:0 0 12px;padding:10px 12px;border:1px solid #713c48;background:#2a151b;color:#ffb5c0;border-radius:8px;font-size:12px}.anonsms-submit{width:100%;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 15px;border:1px solid #368bc6;border-radius:8px;background:linear-gradient(110deg,#17649d,#167ab9);color:white;font-size:13px;font-weight:700;cursor:pointer;transition:filter .15s,transform .15s}.anonsms-submit:hover:not(:disabled){filter:brightness(1.12);transform:translateY(-1px)}.anonsms-submit:disabled{opacity:.55;cursor:not-allowed}.anonsms-submit-hint{margin:9px 0 0;text-align:center;color:#71869b;font-size:10px;line-height:1.5}
    .anonsms-quota-icon{font-size:22px;color:#70baff}.anonsms-quota-number{display:flex;align-items:baseline;gap:8px}.anonsms-quota-number strong{font:700 34px ui-monospace,monospace;color:#eaf5ff}.anonsms-quota-number span{font-size:11px;color:#8da5bb}.anonsms-quota-track{height:6px;border-radius:9px;background:#1a2c3d;overflow:hidden;margin:12px 0 9px}.anonsms-quota-track span{display:block;width:0;height:100%;background:#39c88e;border-radius:9px;transition:width .25s}.anonsms-quota-card p{min-height:30px;margin:0 0 14px;color:#8198ae;font-size:11px;line-height:1.5}.anonsms-settings-link{display:flex;align-items:center;justify-content:space-between;padding-top:12px;border-top:1px solid #203448;color:#7dc5ff;text-decoration:none;font-size:11px}.anonsms-settings-link:hover{color:#b4e1ff}.anonsms-guide ul{list-style:none;padding:0;margin:13px 0 0;display:grid;gap:13px}.anonsms-guide li{display:grid;gap:3px}.anonsms-guide li b{font-size:11px;color:#c9dced}.anonsms-guide li span{font-size:10px;color:#8198ae;line-height:1.45}
    .anonsms-result-card,.anonsms-history-card{margin-top:14px}.anonsms-result-empty{display:flex;align-items:center;gap:12px;padding:15px;border:1px dashed #294158;border-radius:9px;color:#8ba2b8}.anonsms-result-mark{display:grid;place-items:center;width:34px;height:34px;border-radius:9px;background:#10263a;color:#78c4ff;font-size:18px}.anonsms-result-empty strong{display:block;color:#c9d9e8;font-size:12px}.anonsms-result-empty p{margin:4px 0 0;font-size:10px}.anonsms-result-content{padding:13px;border:1px solid #294158;background:#091522;border-radius:9px;white-space:pre-wrap;overflow-wrap:anywhere;font:11px/1.6 ui-monospace,monospace;color:#c9e0f3}.anonsms-result-content.success{border-color:#245640;color:#a5e8c4}.anonsms-result-content.error{border-color:#713c48;color:#ffb5c0}.anonsms-history-empty{color:#71879c;font-size:11px}.anonsms-history-list{display:grid;gap:7px}.anonsms-history-search{width:100%;box-sizing:border-box;margin:0 0 12px;padding:10px 12px;border:1px solid #2a4055;border-radius:8px;background:#07111c;color:#e8f0fa;font-size:12px}.anonsms-history-actions{display:flex;align-items:center;gap:10px}.anonsms-history-delete{border:1px solid #49313a;background:#1b1118;color:#d9aab4;border-radius:6px;padding:5px 8px;font-size:10px;cursor:pointer}.anonsms-history-delete:disabled{opacity:.5}.anonsms-history-item{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;padding:10px 11px;border:1px solid #203448;border-radius:8px;background:#091522}.anonsms-history-main{min-width:0;flex:1}.anonsms-history-item strong{display:block;font:600 11px ui-monospace,monospace;color:#d5e5f4}.anonsms-history-item small{display:block;margin-top:4px;color:#7c94aa;font-size:10px}.anonsms-history-status{font-size:10px;color:#7cdaa9;white-space:nowrap}.anonsms-history-status.failed,.anonsms-history-error{color:#ffb5c0}.anonsms-history-details{margin-top:8px;color:#8fbde0;font-size:10px}.anonsms-history-details summary{cursor:pointer;user-select:none}.anonsms-history-details p{margin:7px 0 0;padding:9px;border-radius:7px;background:#07111c;border:1px solid #1e3448;color:#d0dfed;font:12px/1.55 Inter,ui-sans-serif,system-ui,sans-serif;white-space:pre-wrap;overflow-wrap:anywhere}.anonsms-clear{border:1px solid #30465b;border-radius:7px;background:transparent;color:#9bb1c5;padding:6px 9px;font-size:10px;cursor:pointer}
    @media(max-width:760px){.anonsms-grid{grid-template-columns:1fr}.anonsms-side{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:520px){.anonsms-shell{padding:12px}.anonsms-heading-row{align-items:flex-start;flex-direction:column}.anonsms-side{grid-template-columns:1fr}.anonsms-phone-grid{grid-template-columns:88px minmax(0,1fr)}.anonsms-card{border-radius:10px}.anonsms-history-item{align-items:flex-start;flex-direction:column;gap:5px}}
  `;
  container.appendChild(style);

  const form = container.querySelector("#form-anonsms");
  const countryEl = container.querySelector("#anonsms-country");
  const phoneEl = container.querySelector("#anonsms-number");
  const messageEl = container.querySelector("#anonsms-message");
  const errorEl = container.querySelector("#form-error-anonsms");
  const resultEl = container.querySelector("#result-anonsms");
  const quotaEl = container.querySelector("#countdown-anonsms");
  const submitBtn = container.querySelector("#anonsms-submit");
  const historyEl = container.querySelector("#anonsms-history");
  const clearHistoryBtn = container.querySelector("#anonsms-history-clear");
  const historySearch = container.querySelector("#anonsms-history-search");
  const historyMoreBtn = container.querySelector("#anonsms-history-more");
  const modeLabel = container.querySelector("#anonsms-mode-label");
  const quotaLabel = container.querySelector("#anonsms-quota-label");
  const quotaCount = container.querySelector("#anonsms-quota-count");
  const quotaBar = container.querySelector("#anonsms-quota-bar");
  const quotaCaption = container.querySelector("#anonsms-quota-caption");
  let statusKnown = false;
  let canSend = false;
  let submitting = false;
  let countdownTimer = null;
  let historyOffset = 0;
  let historyItems = [];
  let historyHasMore = false;

  function setError(message) {
    errorEl.textContent = message || "";
    errorEl.hidden = !message;
  }

  function renderMessageStats() {
    const before = messageEl.value;
    const limited = truncateToSingleSms(before);
    if (limited !== before) {
      const cursor = messageEl.selectionStart;
      messageEl.value = limited;
      const nextCursor = Math.min(cursor, limited.length);
      try { messageEl.setSelectionRange(nextCursor, nextCursor); } catch (_) {}
      const hint = container.querySelector("#anonsms-limit-hint");
      hint.textContent = "Достигнут предел одного SMS. Лишние символы не добавлены.";
      hint.style.color = "#e9c58f";
    }
    const text = messageEl.value;
    const info = countSmsSegments(text);
    container.querySelector("#anonsms-char-count").textContent = info.chars + " символов";
    container.querySelector("#anonsms-encoding").textContent = "Кодировка: " + info.encoding;
    container.querySelector("#anonsms-segments").textContent = info.units + " / " + info.limit + " единиц";
    if (limited === before) {
      const hint = container.querySelector("#anonsms-limit-hint");
      hint.textContent = info.encoding === "Unicode"
        ? "Лимит одного SMS: 70 Unicode-единиц."
        : "Лимит одного SMS: 160 GSM-7 единиц.";
      hint.style.color = "";
    }
  }

  function paintHistory() {
    const query = String(historySearch.value || "").trim().toLocaleLowerCase("ru");
    const filtered = historyItems.filter((item) => {
      const params = item.params && typeof item.params === "object" ? item.params : {};
      return !query || [params.country_code, params.phone_number, params.message].some((value) => String(value || "").toLocaleLowerCase("ru").includes(query));
    });
    clearHistoryBtn.hidden = !historyItems.length;
    historyMoreBtn.hidden = !historyHasMore || Boolean(query);
    if (!filtered.length) {
      historyEl.className = "anonsms-history-empty";
      historyEl.textContent = query ? "По запросу ничего не найдено среди загруженных записей." : "В базе данных пока нет отправок AnonSMS.";
      return;
    }
    historyEl.className = "anonsms-history-list";
    historyEl.innerHTML = filtered.map((item) => {
      const params = item.params && typeof item.params === "object" ? item.params : {};
      const responseData = item.result && typeof item.result === "object" ? item.result : {};
      const country = String(params.country_code || "").replace(/\D/g, "");
      const number = String(params.phone_number || "").replace(/\D/g, "");
      const phone = maskPhone("+" + country + number) || "Номер не сохранён";
      const message = String(params.message || "");
      const success = item.status === "success";
      const code = responseData.error_code || "";
      const status = success ? "Принято сервисом" : code === "delivery_result_unknown" ? "Результат неизвестен" : code === "country_free_sms_disabled" ? "Ограничение страны" : item.status === "error" ? "Ошибка отправки" : "Статус неизвестен";
      const errorText = responseData.user_message || item.error || responseData.error || "";
      const error = errorText ? `<small class="anonsms-history-error">${escapeHtml(errorText)}</small>` : "";
      const textBlock = message ? `<details class="anonsms-history-details"><summary>Показать текст сообщения</summary><p>${escapeHtml(message)}</p></details>` : '<small class="anonsms-history-error">Текст сообщения в этой записи отсутствует.</small>';
      return `<article class="anonsms-history-item"><div class="anonsms-history-main"><strong>${escapeHtml(phone)}</strong><small>${escapeHtml(formatDate(item.created_at))} · Запись №${escapeHtml(item.id)}</small>${textBlock}${error}</div><div class="anonsms-history-actions"><span class="anonsms-history-status ${success ? "success" : "failed"}">${status}</span><button type="button" class="anonsms-history-delete" data-run-id="${escapeHtml(item.id)}">Удалить</button></div></article>`;
    }).join("");
  }

  function paintLatestResult(item) {
    if (!item) {
      resultEl.className = "anonsms-result-empty";
      resultEl.innerHTML = '<span class="anonsms-result-mark">↗</span><div><strong>Пока нет отправок</strong><p>Ответ Textbelt и идентификатор сообщения появятся здесь.</p></div>';
      return;
    }
    const stored = item.result && typeof item.result === "object" ? item.result : {};
    const response = stored.response && typeof stored.response === "object" ? stored.response : stored;
    const isSuccess = item.status === "success" || stored.success === true || response.success === true;
    const lines = [];
    if (isSuccess) lines.push("SMS принято сервисом Textbelt");
    const textId = response.textId ?? response.id ?? stored.textId ?? stored.id;
    if (textId != null) lines.push("ID сообщения: " + textId);
    if (response.quotaRemaining != null) lines.push("Остаток квоты по ответу сервиса: " + response.quotaRemaining);
    const phone = item.params && item.params.phone_number
      ? maskPhone("+" + String(item.params.country_code || "") + String(item.params.phone_number))
      : "";
    if (phone) lines.push("Получатель: " + phone);
    lines.push("Запись в базе данных: №" + item.id);
    lines.push("Дата: " + formatDate(item.created_at));
    const message = stored.user_message || response.user_message || item.error || response.error || stored.error;
    if (message && !isSuccess) lines.push(String(message));
    if (!lines.length) lines.push(isSuccess ? "Запрос принят сервисом." : "Результат сохранён в истории отправок.");
    resultEl.className = "anonsms-result-content " + (isSuccess ? "success" : "error");
    resultEl.textContent = lines.join("\\n");
  }

  async function renderHistory({ append = false } = {}) {
    if (!append) {
      historyOffset = 0;
      historyItems = [];
      historyEl.className = "anonsms-history-empty";
      historyEl.textContent = "Загружаем историю из базы данных панели…";
    }
    try {
      const response = await fetch("/api/history?tool_id=anonsms&limit=" + HISTORY_LIMIT + "&offset=" + historyOffset, { cache: "no-store" });
      if (!response.ok) throw new Error("HTTP " + response.status);
      const items = await response.json();
      if (!Array.isArray(items)) throw new Error("Некорректный формат истории");
      historyItems = append ? historyItems.concat(items) : items;
      historyOffset += items.length;
      historyHasMore = items.length === HISTORY_LIMIT;
      paintHistory();
      if (!append && historyItems.length) paintLatestResult(historyItems[0]);
    } catch (_) {
      clearHistoryBtn.hidden = true;
      historyMoreBtn.hidden = true;
      historyEl.className = "anonsms-history-empty";
      historyEl.textContent = "Не удалось загрузить историю из базы данных. Проверьте соединение с backend.";
    }
  }

  function stopCountdown() {
    if (countdownTimer) { clearInterval(countdownTimer); countdownTimer = null; }
  }

  function updateQuotaCountdown(nextSmsAt, prefix = "Лимит использован. Следующая проверка доступности через ") {
    stopCountdown();
    const target = new Date(nextSmsAt);
    if (!Number.isFinite(target.getTime())) {
      quotaEl.textContent = "Бесплатная квота сейчас недоступна. Сверьтесь с ответом Textbelt.";
      return;
    }
    const tick = () => {
      const ms = target.getTime() - Date.now();
      if (ms <= 0) {
        stopCountdown();
        quotaEl.textContent = "Время ожидания истекло. Обновите статус квоты перед следующей отправкой.";
        quotaEl.className = "anonsms-quota-note";
        refreshStatus();
        return;
      }
      const hours = Math.floor(ms / 3600000);
      const minutes = Math.floor((ms % 3600000) / 60000);
      const seconds = Math.floor((ms % 60000) / 1000);
      quotaEl.textContent = prefix + hours + " ч " + String(minutes).padStart(2, "0") + " мин " + String(seconds).padStart(2, "0") + " сек.";
    };
    tick();
    countdownTimer = setInterval(tick, 1000);
  }

  function applyStatus(status) {
    statusKnown = true;
    canSend = Boolean(status && status.canSend);
    const paid = status && status.mode === "paid";
    modeLabel.textContent = paid ? "Собственный API-ключ" : "Бесплатный режим";
    quotaLabel.textContent = paid ? "остаток квоты уточняется у Textbelt" : "бесплатная квота (локальная оценка)";
    quotaCount.textContent = paid ? "—" : (canSend ? "1 / 1" : "0 / 1");
    quotaBar.style.width = paid ? "0%" : (canSend ? "100%" : "0%");
    quotaCaption.textContent = (status && status.message) || (paid ? "Остаток платной квоты неизвестен до ответа Textbelt." : "Локальная оценка интервала; окончательное решение принимает Textbelt.");
    submitBtn.disabled = !canSend || submitting;
    if (canSend) {
      stopCountdown();
      quotaEl.className = "anonsms-quota-note ready";
      quotaEl.textContent = paid
        ? "Собственный ключ настроен. Доступность направления и остаток квоты подтвердит Textbelt."
        : "Локальный интервал позволяет попробовать отправку. Textbelt может отдельно ограничить бесплатный режим для выбранной страны.";
    } else {
      quotaEl.className = "anonsms-quota-note blocked";
      if (status && status.blockReason === "unknown_result") {
        quotaEl.textContent = status.message || "Предыдущий запрос мог быть принят Textbelt. Не повторяйте отправку, чтобы не получить дубликат.";
        if (status.nextSmsAt) updateQuotaCountdown(status.nextSmsAt, "Повторная отправка заблокирована после неизвестного результата. Разблокировка через ");
      } else if (status && status.nextSmsAt) updateQuotaCountdown(status.nextSmsAt);
      else quotaEl.textContent = "Бесплатная отправка пока недоступна.";
    }
  }

  async function refreshStatus() {
    quotaEl.className = "anonsms-quota-note";
    quotaEl.innerHTML = '<span class="anonsms-spinner"></span> Проверяем доступность бесплатной квоты…';
    try {
      const response = await fetch("/api/tools/anonsms/status", { cache: "no-store" });
      if (!response.ok) throw new Error("HTTP " + response.status);
      const status = await response.json();
      applyStatus(status);
    } catch (_) {
      statusKnown = false;
      canSend = false;
      quotaCount.textContent = "—";
      quotaBar.style.width = "0%";
      quotaCaption.textContent = "Не удалось получить статус. Не будем показывать неподтверждённый остаток квоты.";
      quotaEl.className = "anonsms-quota-note blocked";
      quotaEl.textContent = "Статус бесплатной квоты неизвестен. Обновите страницу или проверьте соединение с локальным сервером.";
      submitBtn.disabled = true;
    }
  }

  function normalizePhone() {
    const country = countryEl.value.replace(/\D/g, "");
    let number = phoneEl.value.replace(/\D/g, "");
    if (number.startsWith("00")) number = number.slice(2);
    if (country && number.startsWith(country)) number = number.slice(country.length);
    return { country, number, international: country + number };
  }

  messageEl.addEventListener("input", renderMessageStats);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submitting) return;
    setError("");
    if (!statusKnown) { setError("Сначала получите подтверждённый статус бесплатной квоты."); return; }
    if (!canSend) { setError("Бесплатная квота сейчас недоступна. Проверьте статус Textbelt."); return; }
    const phone = normalizePhone();
    const message = messageEl.value.trim();
    if (!/^\d{1,3}$/.test(phone.country)) { setError("Укажите международный код страны (1–3 цифры)."); countryEl.focus(); return; }
    if (!/^\d{4,14}$/.test(phone.number) || phone.number.startsWith("0") || !/^\d{5,15}$/.test(phone.international)) { setError("Проверьте национальный номер и код страны."); phoneEl.focus(); return; }
    if (!message) { setError("Введите текст сообщения."); messageEl.focus(); return; }
    const messageInfo = countSmsSegments(message);
    if (message !== truncateToSingleSms(message) || messageInfo.units > messageInfo.limit) { setError("Сообщение превышает лимит одного SMS. Сократите текст."); return; }

    const stats = countSmsSegments(message);
    const params = { country_code: phone.country, phone_number: phone.number, message };
    submitting = true;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span>Отправка…</span><span class="anonsms-spinner"></span>';
    resultEl.className = "anonsms-result-content";
    resultEl.textContent = "Запрос отправлен локальному серверу. Ожидаем ответ Textbelt…";

    try {
      const data = await apiRun(TOOL_ID, params);
      const response = data && data.response ? data.response : {};
      if (data && data.success) {
        resultEl.className = "anonsms-result-content success";
        resultEl.textContent = formatAnonsmsResult(response);
        if (response.nextSmsAt) applyStatus({ canSend: false, nextSmsAt: response.nextSmsAt });
        else await refreshStatus();
      } else {
        resultEl.className = "anonsms-result-content error";
        if (data && data.error_code === "country_free_sms_disabled") {
          const explanation = data.user_message || "Textbelt отключил бесплатную отправку для этой страны.";
          resultEl.textContent = explanation;
          quotaEl.className = "anonsms-quota-note blocked";
          quotaEl.textContent = "Ограничение страны: бесплатная отправка через Textbelt недоступна. Смена номера на этой странице не снимает ограничение; платный ключ проверяется отдельно.";
          quotaCaption.textContent = "Бесплатный режим отключён Textbelt для выбранного направления.";
          // Не помечаем суточную квоту израсходованной: это отдельное ограничение направления.
        } else {
          resultEl.textContent = (data && (data.user_message || data.error)) || "Textbelt не подтвердил отправку. Обновляем статус квоты.";
          await refreshStatus();
        }
      }
      await renderHistory();
    } catch (error) {
      resultEl.className = "anonsms-result-content error";
      resultEl.textContent = (error && error.message) || "Не удалось связаться с локальным сервером.";
      // После сетевой ошибки результат неизвестен: обновляем статус, но не повторяем SMS автоматически.
      await refreshStatus();
    } finally {
      submitting = false;
      submitBtn.innerHTML = '<span>Отправить SMS</span><span aria-hidden="true">→</span>';
      submitBtn.disabled = !statusKnown || !canSend;
    }
  });

  historySearch.addEventListener("input", paintHistory);
  historyMoreBtn.addEventListener("click", () => renderHistory({ append: true }));
  historyEl.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-run-id]");
    if (!button) return;
    const id = button.getAttribute("data-run-id");
    button.disabled = true;
    try {
      const response = await fetch("/api/history/" + encodeURIComponent(id), { method: "DELETE" });
      if (!response.ok) throw new Error("HTTP " + response.status);
      historyItems = historyItems.filter((item) => String(item.id) !== String(id));
      paintHistory();
    } catch (_) { button.disabled = false; setError("Не удалось удалить запись истории."); }
  });

  clearHistoryBtn.addEventListener("click", async () => {
    if (!window.confirm("Удалить все записи AnonSMS из базы данных панели?")) return;
    clearHistoryBtn.disabled = true;
    try {
      const response = await fetch("/api/history/clear", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool_id: "anonsms" }),
      });
      if (!response.ok) throw new Error("HTTP " + response.status);
      historySearch.value = "";
      await renderHistory();
    } catch (_) {
      historyEl.className = "anonsms-history-empty";
      historyEl.textContent = "Не удалось очистить историю в базе данных.";
    } finally {
      clearHistoryBtn.disabled = false;
    }
  });

  renderMessageStats();
  renderHistory();
  refreshStatus();
}
