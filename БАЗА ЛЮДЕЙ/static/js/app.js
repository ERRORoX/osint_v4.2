async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Ошибка запроса");
  return data;
}

function esc(str) {
  const d = document.createElement("div");
  d.textContent = str == null ? "" : String(str);
  return d.innerHTML;
}

function formatPhone(phone) {
  if (!phone) return "—";
  const p = String(phone);
  if (p.length === 11 && p.startsWith("7")) {
    return "+7 (" + p.slice(1, 4) + ") " + p.slice(4, 7) + "-" + p.slice(7, 9) + "-" + p.slice(9);
  }
  if (p.length >= 11) return "+" + p;
  return p;
}

function initials(name, phone) {
  if (name) {
    return name.trim().split(/\s+/).map(p => p[0]).join("").slice(0, 2).toUpperCase();
  }
  return phone ? String(phone).slice(-2) : "?";
}

function getAvatarUrl(avatar) {
  if (!avatar) return null;
  return "/uploads/avatars/" + avatar;
}

function toast(msg, type = "ok") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = "toast " + type;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

const titles = {
  contacts: "Контакты",
  import: "Импорт текста",
  tags: "Теги",
  tools: "Сервис",
};

// Theme switching
function setTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("theme", theme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "dark";
  const newTheme = current === "dark" ? "light" : "dark";
  setTheme(newTheme);
}

// Load saved theme
const savedTheme = localStorage.getItem("theme") || "dark";
setTheme(savedTheme);

document.getElementById("themeToggle")?.addEventListener("click", toggleTheme);

document.querySelectorAll(".nav-item[data-panel]").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-item[data-panel]").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("panel-" + btn.dataset.panel).classList.add("active");
    document.getElementById("pageTitle").textContent = titles[btn.dataset.panel];
  });
});

async function loadStats() {
  const s = await api("/api/stats");
  document.getElementById("stats").innerHTML =
    "<div>Контактов: <b>" + s.people + "</b></div>" +
    "<div>Записей: <b>" + s.records + "</b></div>" +
    "<div>Медиа: <b>" + s.media + "</b></div>" +
    "<div>Тегов: <b>" + s.tags + "</b></div>";
  const info = document.getElementById("storageInfo");
  if (info) {
    info.textContent = "В базе: " + s.people + " контактов, " + s.records + " записей, " + s.media + " файлов. Данные хранятся локально в папке data/.";
  }
}

async function loadTags() {
  const tags = await api("/api/tags");
  const filter = document.getElementById("tagFilter");
  const current = filter.value;
  filter.innerHTML = '<option value="">Все теги</option>' +
    tags.map(t => '<option value="' + t.id + '">' + esc(t.name) + ' (' + t.person_count + ')</option>').join("");
  filter.value = current;

  const list = document.getElementById("tagsList");
  if (!tags.length) {
    list.innerHTML = '<span class="muted">Тегов пока нет</span>';
    return;
  }
  list.innerHTML = tags.map(t => 
    '<span class="tag-chip" style="--tag:' + t.color + '">' +
      esc(t.name) + ' · ' + t.person_count +
      '<button class="tag-del" data-id="' + t.id + '" title="Удалить">×</button>' +
    '</span>'
  ).join("");

  list.querySelectorAll(".tag-del").forEach(btn => {
    btn.addEventListener("click", async () => {
      if (!confirm("Удалить тег?")) return;
      await api("/api/tags/" + btn.dataset.id, { method: "DELETE" });
      if (filter.value === btn.dataset.id) filter.value = "";
      await loadTags();
      await loadPeople();
      toast("Тег удалён");
    });
  });
}

async function loadPresets() {
  try {
    const presets = await api("/api/search-presets");
    const select = document.getElementById("presetSelect");
    const current = select.value;
    select.innerHTML = '<option value="">-- Пресеты --</option>' +
      presets.map(p => '<option value="' + p.id + '">' + esc(p.name) + '</option>').join("");
    select.value = current;
  } catch (e) {
    console.error("Failed to load presets:", e);
  }
}

let loadPeopleController = null;

async function loadPeople() {
  if (loadPeopleController) {
    loadPeopleController.abort();
  }
  loadPeopleController = new AbortController();

  const search = document.getElementById("searchInput").value;
  const sort = document.getElementById("sortSelect").value;
  const tag = document.getElementById("tagFilter").value;
  const favorite = document.getElementById("favoriteFilter").checked;
  let url = "/api/people?search=" + encodeURIComponent(search) + "&sort=" + sort;
  if (tag) url += "&tag=" + tag;
  if (favorite) url += "&favorite=1";

  try {
    const people = await api(url, { signal: loadPeopleController.signal });
    const list = document.getElementById("peopleList");

    if (!people.length) {
      list.innerHTML = '<p class="empty">Контактов нет. Создайте контакт или импортируйте текст.</p>';
      return;
    }

    list.innerHTML = people.map(p => {
      let tagsHtml = "";
      if (p.tags && p.tags.length) {
        tagsHtml = '<div class="person-tags">' + p.tags.map(t =>
          '<span class="tag-mini" style="--tag:' + t.color + ';background:' + t.color + '">' + esc(t.name) + '</span>'
        ).join("") + '</div>';
      }

      let avatarHtml = "";
      const avatarUrl = getAvatarUrl(p.avatar);
      if (avatarUrl) {
        avatarHtml = '<div class="avatar"><img src="' + avatarUrl + '" alt="" onerror="this.style.display=\'none\';this.parentNode.innerHTML=\'' + initials(p.name, p.phone) + '\'"></div>';
      } else {
        avatarHtml = '<div class="avatar">' + initials(p.name, p.phone) + '</div>';
      }

      return '<a class="person-card" href="/person/' + p.id + '">' +
        '<div class="person-select"><input type="checkbox" class="person-checkbox" data-id="' + p.id + '"></div>' +
        avatarHtml +
        '<div class="person-info">' +
          '<div class="person-name">' + (esc(p.name) || "Без имени") + '</div>' +
          '<div class="person-phone">' + formatPhone(p.phone) + '</div>' +
          '<div class="person-meta">' +
            '<span>' + p.record_count + ' записей</span>' +
            '<span>' + p.media_count + ' медиа</span>' +
            '<span>' + esc(p.updated_at || p.created_at) + '</span>' +
          '</div>' + tagsHtml +
        '</div>' +
      '</a>';
    }).join("");
  } catch (e) {
    if (e.name !== 'AbortError') {
      console.error(e);
    }
  }
}

function renderProfilePreview(profile) {
  let social = (profile.social || []).map(s =>
    "<div>• <b>" + esc(s.platform) + "</b>: " + esc(s.title) + " " + (s.url ? "<a href='" + esc(s.url) + "' target='_blank' rel='noopener'>" + esc(s.url) + "</a>" : "") + "</div>"
  ).join("");
  let aliases = (profile.phonebook_aliases || []).length
    ? "<div>• Книги: " + profile.phonebook_aliases.map(esc).join(", ") + "</div>" : "";
  
  return "<div><b>Телефон:</b> " + formatPhone(profile.phone) + "</div>" +
    "<div><b>ФИО:</b> " + (esc(profile.name) || "—") + "</div>" +
    "<div><b>Оператор:</b> " + (esc(profile.operator) || "—") + " · <b>Страна:</b> " + (esc(profile.country) || "—") + "</div>" +
    "<div><b>ДР:</b> " + (esc(profile.birth_date) || "—") + " · <b>Возраст:</b> " + (profile.age ?? "—") + "</div>" +
    aliases + social;
}

let pendingImportText = "";

function showConfirmPerson(data) {
  pendingImportText = document.getElementById("importText").value;
  const modal = document.getElementById("confirmPersonModal");
  document.getElementById("confirmMessage").textContent = data.message || "Выберите, к кому привязать эти данные";
  document.getElementById("confirmProfile").innerHTML = renderProfilePreview(data.profile || {});
  const box = document.getElementById("confirmCandidates");
  const candidates = data.candidates || [];
  
  if (!candidates.length) {
    box.innerHTML = '<p class="empty" style="padding:1rem">Подходящих контактов в базе нет</p>';
  } else {
    box.innerHTML = candidates.map(c => 
      '<button type="button" class="person-card confirm-pick" data-id="' + c.id + '" style="width:100%;text-align:left;cursor:pointer">' +
        '<div class="avatar">' + initials(c.name, c.phone) + '</div>' +
        '<div class="person-info">' +
          '<div class="person-name">' + (esc(c.name) || "Без имени") + '</div>' +
          '<div class="person-phone">' + formatPhone(c.phone) + '</div>' +
          '<div class="person-meta">' + esc(c.match_reason || "") + '</div>' +
        '</div>' +
      '</button>'
    ).join("");
  }
  
  box.querySelectorAll(".confirm-pick").forEach(btn => {
    btn.addEventListener("click", async () => {
      modal.close();
      await doImport({ person_id: Number(btn.dataset.id) });
    });
  });
  modal.showModal();
}

function showImportSuccess(data) {
  const result = document.getElementById("importResult");
  result.classList.remove("hidden", "err");
  result.classList.add("ok");
  if (data.mode === "plain") {
    result.innerHTML =
      "Импорт выполнен.<br>" +
      "Блоков: <b>" + (data.blocks || 0) + "</b>, новых: <b>" + (data.people_created || 0) + "</b>, записей: <b>" + (data.records_added || 0) + "</b>" +
      ((data.errors || []).length ? "<br>Пропущено: " + data.errors.length + "<br>" + data.errors.map(e => "• " + esc(e)).join("<br>") : "");
  } else {
    const r = data.result || {};
    result.innerHTML =
      "Анкета сохранена к контакту #<b>" + r.person_id + "</b><br>" +
      "Соцсети: <b>" + (r.social_added || 0) + "</b>, псевдонимы: <b>" + (r.aliases_added || 0) + "</b>" +
      (data.auto_matched ? "<br>Автопривязка по телефону" : "") +
      (data.auto_created ? "<br>Создан новый контакт" : "") +
      (r.person_id ? '<br><a href="/person/' + r.person_id + '">Открыть карточку →</a>' : "");
  }
}

async function doImport(extra = {}) {
  const text = pendingImportText || document.getElementById("importText").value;
  const defaultPhone = document.getElementById("defaultPhone").value;
  if (!text.trim()) return;
  const btn = document.getElementById("importBtn");
  btn.disabled = true;
  try {
    const data = await api("/api/import", {
      method: "POST",
      body: JSON.stringify({
        text,
        default_phone: defaultPhone || null,
        ...extra,
      }),
    });
    if (data.need_confirm) {
      showConfirmPerson(data);
      return;
    }
    showImportSuccess(data);
    document.getElementById("importText").value = "";
    pendingImportText = "";
    await loadStats();
    await loadPeople();
    toast("Импорт завершён");
  } catch (e) {
    const result = document.getElementById("importResult");
    result.classList.remove("hidden", "ok");
    result.classList.add("err");
    result.textContent = e.message;
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
  }
}

document.getElementById("confirmCancel")?.addEventListener("click", () => {
  pendingImportText = "";
  document.getElementById("confirmPersonModal").close();
});

document.getElementById("confirmNew")?.addEventListener("click", async () => {
  document.getElementById("confirmPersonModal").close();
  await doImport({ force_new: true });
});

document.getElementById("previewBtn").addEventListener("click", async () => {
  const text = document.getElementById("importText").value;
  if (!text.trim()) return;
  
  const data = await api("/api/preview", { method: "POST", body: JSON.stringify({ text }) });
  const area = document.getElementById("previewArea");
  area.classList.remove("hidden");

  // Режим 1: Отображение карточки структурированной анкеты
  if (data.mode === "profile") {
    let candsHtml = "";
    if (data.candidates && data.candidates.length > 0) {
      candsHtml = data.candidates.map(c => {
        return "<div>• #" + c.id + " " + esc(c.name || "без имени") + " · " + formatPhone(c.phone) + " · " + esc(c.match_reason || "") + "</div>";
      }).join("");
    } else {
      candsHtml = "<div>В базе пока нет похожих контактов — будет создан новый</div>";
    }
    
    let confirmText = data.need_confirm ? " — нужно будет подтвердить владельца" : "";
    
    area.innerHTML = 
      "<p><b>Распознана анкета</b>" + confirmText + "</p>" +
      renderProfilePreview(data.profile) +
      "<div style='margin-top:.75rem'><b>Кандидаты:</b></div>" + candsHtml;
    return;
  }

  // Режим 2: Отображение разбитых блоков неструктурированного текста
  let blocksHtml = "";
  if (data.blocks && data.blocks.length > 0) {
    blocksHtml = data.blocks.map((b, i) => {
      let phonesText = (b.phones || []).map(formatPhone).join(", ") || "—";
      let nameText = b.name ? " · " + esc(b.name) : "";
      let dateText = b.date ? " · " + b.date : "";
      let timeText = b.time ? " " + b.time : "";
      let textSnippet = esc((b.text || "").slice(0, 220));
      
      return "<div class='preview-block' style='margin-bottom:1rem; padding:0.5rem; border-left:3px solid var(--primary, #3b82f6);'>" +
               "<b>#" + (i + 1) + "</b> " + phonesText + nameText + dateText + timeText +
               " <span class='badge badge-" + b.category + "'>" + b.category + "</span>" +
               "<div style='margin-top:.3rem; color:var(--muted, #64748b)'>" + textSnippet + "</div>" +
             "</div>";
    }).join("");
  }

  area.innerHTML = "<p><b>Блоков: " + data.total + "</b> (показано " + (data.blocks || []).length + ")</p>" + blocksHtml;
});

document.getElementById("importBtn").addEventListener("click", async () => {
  pendingImportText = document.getElementById("importText").value;
  await doImport();
});

document.getElementById("importFile")?.addEventListener("change", async () => {
  const input = document.getElementById("importFile");
  const file = input.files && input.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  const defaultPhone = document.getElementById("defaultPhone").value;
  if (defaultPhone) fd.append("default_phone", defaultPhone);
  try {
    const res = await fetch("/api/import/file", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Ошибка импорта файла");
    if (data.need_confirm) {
      const text = await file.text();
      document.getElementById("importText").value = text;
      pendingImportText = text;
      showConfirmPerson(data);
      return;
    }
    showImportSuccess(data);
    await loadStats();
    await loadPeople();
    toast("Файл импортирован");
  } catch (e) {
    toast(e.message, "err");
  } finally {
    input.value = "";
  }
});

// VCF Import
document.getElementById("importVcfBtn").addEventListener("click", async () => {
  const input = document.getElementById("vcfFile");
  const file = input.files && input.files[0];
  if (!file) {
    toast("Выберите VCF файл", "err");
    return;
  }

  const fd = new FormData();
  fd.append("file", file);

  try {
    const res = await fetch("/api/import/vcf", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Ошибка импорта VCF");

    const result = document.getElementById("vcfResult");
    result.classList.remove("hidden", "err");
    result.classList.add("ok");
    result.innerHTML = `Импортировано контактов: <b>${data.imported}</b> из ${data.total}`;

    await loadStats();
    await loadPeople();
    toast("VCF импортирован");
  } catch (e) {
    const result = document.getElementById("vcfResult");
    result.classList.remove("hidden", "ok");
    result.classList.add("err");
    result.textContent = e.message;
    toast(e.message, "err");
  } finally {
    input.value = "";
  }
});

document.getElementById("createTagBtn").addEventListener("click", async () => {
  const name = document.getElementById("newTagName").value.trim();
  const color = document.getElementById("newTagColor").value;
  if (!name) return;
  await api("/api/tags", { method: "POST", body: JSON.stringify({ name, color }) });
  document.getElementById("newTagName").value = "";
  await loadTags();
  toast("Тег создан");
});

function exportUrl(fmt) {
  const tag = document.getElementById("tagFilter").value;
  let url = "/api/export?format=" + fmt;
  if (tag) url += "&tag=" + tag;
  return url;
}

async function doBackup() {
  try {
    const res = await api("/api/backup", { method: "POST" });
    toast("Backup: " + res.filename);
  } catch (e) {
    toast(e.message, "err");
  }
}

["exportCsvBtn", "exportCsvBtn2"].forEach(id => {
  document.getElementById(id)?.addEventListener("click", () => { location.href = exportUrl("csv"); });
});
["exportXlsxBtn", "exportXlsxBtn2"].forEach(id => {
  document.getElementById(id)?.addEventListener("click", () => { location.href = exportUrl("xlsx"); });
});
["backupBtn", "backupBtn2"].forEach(id => {
  document.getElementById(id)?.addEventListener("click", doBackup);
});

// Name-only profiles: show for manual review, never delete automatically.
document.getElementById("findIncompleteBtn")?.addEventListener("click", async () => {
  try {
    const rows = await api("/api/people/incomplete");
    const card = document.getElementById("incompleteCard");
    const list = document.getElementById("incompleteList");
    if (!rows.length) {
      list.innerHTML = '<p class="empty">Профилей только с именем не найдено</p>';
    } else {
      list.innerHTML = rows.map(person => `
        <div class="duplicate-item">
          <div class="duplicate-info"><strong>${esc(person.name)}</strong> <span>Профиль #${person.id}</span></div>
          <a class="btn btn-sm btn-ghost" href="/person/${person.id}">Открыть профиль</a>
        </div>
      `).join("");
    }
    card.classList.remove("hidden");
  } catch (e) {
    toast(e.message, "err");
  }
});

// Duplicates
document.getElementById("findDuplicatesBtn").addEventListener("click", async () => {
  try {
    const duplicates = await api("/api/duplicates");
    const card = document.getElementById("duplicatesCard");
    const list = document.getElementById("duplicatesList");

    if (!duplicates.length) {
      list.innerHTML = '<p class="empty">Дубликатов не найдено</p>';
      card.classList.remove("hidden");
      return;
    }

    list.innerHTML = duplicates.map((d, index) => `
      <div class="duplicate-item" data-group="${index}">
        <div class="duplicate-info">
          <strong>${d.type === "phone" ? "Совпадение телефона" : d.type === "email" ? "Совпадение email" : "Совпадающие имена — проверить вручную"}:</strong> ${esc(d.value)}
          <span>(${d.count} профилей)</span>
        </div>
        ${d.warning ? `<p class="duplicate-warning">${esc(d.warning)}</p>` : ""}
        <div class="duplicate-contacts">
          ${d.ids.map((id, i) => `
            <label class="duplicate-contact">
              <input type="radio" name="keep-duplicate-${index}" value="${id}" ${i === 0 ? "checked" : ""}>
              <span>ID: ${id} — ${esc(d.names[i] || "Без имени")}</span>
            </label>
          `).join("")}
        </div>
        <button class="btn btn-sm btn-primary merge-duplicates" data-group="${index}">Объединить выбранные</button>
      </div>
    `).join("");

    card.classList.remove("hidden");

    list.querySelectorAll(".merge-duplicates").forEach(btn => {
      btn.addEventListener("click", async () => {
        const group = duplicates[Number(btn.dataset.group)];
        const selected = list.querySelector(`input[name="keep-duplicate-${btn.dataset.group}"]:checked`);
        if (!selected) return;
        const keepId = Number(selected.value);
        const mergeIds = group.ids.map(Number).filter(id => id !== keepId);
        if (!mergeIds.length) return;

        const warning = group.type === "name"
          ? "\\nСовпадает только имя. Убедись, что это один и тот же человек."
          : "\\nПеред объединением проверь данные профилей.";
        if (!confirm(`Объединить ${mergeIds.length} профилей в профиль #${keepId}?${warning} Все связанные данные будут перенесены.`)) return;

        btn.disabled = true;
        try {
          const result = await api("/api/duplicates/merge", {
            method: "POST",
            body: JSON.stringify({ keep_id: keepId, merge_ids: mergeIds }),
          });
          toast(`Объединено профилей: ${result.merged}`);
          document.getElementById("findDuplicatesBtn").click();
          await loadStats();
          await loadPeople();
        } catch (e) {
          toast(e.message, "err");
        } finally {
          btn.disabled = false;
        }
      });
    });
  } catch (e) {
    toast(e.message, "err");
  }
});

const modal = document.getElementById("addPersonModal");
if (document.getElementById("addPersonBtn")) {
  document.getElementById("addPersonBtn").addEventListener("click", () => modal.showModal());
}
if (document.getElementById("cancelAdd")) {
  document.getElementById("cancelAdd").addEventListener("click", () => modal.close());
}

document.getElementById("addPersonForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = Object.fromEntries(new FormData(e.target).entries());
  try {
    const res = await api("/api/people", { method: "POST", body: JSON.stringify(body) });
    modal.close();
    e.target.reset();
    location.href = "/person/" + res.id;
  } catch (err) {
    toast(err.message, "err");
  }
});

let searchTimer;
document.getElementById("searchInput").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(loadPeople, 250);
});
document.getElementById("sortSelect").addEventListener("change", loadPeople);
document.getElementById("tagFilter").addEventListener("change", loadPeople);
document.getElementById("favoriteFilter").addEventListener("change", loadPeople);
document.getElementById("presetSelect").addEventListener("change", async () => {
  const presetId = document.getElementById("presetSelect").value;
  if (!presetId) return;

  try {
    const presets = await api("/api/search-presets");
    const preset = presets.find(p => p.id == presetId);
    if (preset) {
      document.getElementById("searchInput").value = preset.search || "";
      document.getElementById("sortSelect").value = preset.sort || "updated";
      document.getElementById("tagFilter").value = preset.tag_id || "";
      await loadPeople();
      toast("Пресет применён");
    }
  } catch (e) {
    toast(e.message, "err");
  }
});

document.getElementById("presetSelect").addEventListener("contextmenu", async (e) => {
  const presetId = document.getElementById("presetSelect").value;
  if (!presetId) return;
  e.preventDefault();

  if (confirm("Удалить этот пресет?")) {
    try {
      await api("/api/search-presets/" + presetId, { method: "DELETE" });
      document.getElementById("presetSelect").value = "";
      await loadPresets();
      toast("Пресет удалён");
    } catch (e) {
      toast(e.message, "err");
    }
  }
});

document.getElementById("savePresetBtn").addEventListener("click", () => {
  document.getElementById("presetForm").reset();
  document.getElementById("presetModal").showModal();
});

document.getElementById("cancelPreset").addEventListener("click", () => {
  document.getElementById("presetModal").close();
});

document.getElementById("presetForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = Object.fromEntries(new FormData(e.target).entries());
  try {
    await api("/api/search-presets", {
      method: "POST",
      body: JSON.stringify({
        name: body.name,
        search: document.getElementById("searchInput").value,
        sort: document.getElementById("sortSelect").value,
        tag_id: document.getElementById("tagFilter").value || null,
      }),
    });
    document.getElementById("presetModal").close();
    await loadPresets();
    toast("Пресет сохранён");
  } catch (e) {
    toast(e.message, "err");
  }
});

// Выбор контактов
document.getElementById("selectAllBtn").addEventListener("change", (e) => {
  document.querySelectorAll(".person-checkbox").forEach(chk => {
    chk.checked = e.target.checked;
  });
  updateBatchButton();
});

function updateBatchButton() {
  const selected = document.querySelectorAll(".person-checkbox:checked");
  const btn = document.getElementById("batchExportBtn");
  btn.disabled = selected.length === 0;
  btn.textContent = selected.length > 0 ? `Экспорт (${selected.length})` : "Экспорт выбранных";
}

document.addEventListener("change", (e) => {
  if (e.target.classList.contains("person-checkbox")) {
    updateBatchButton();
  }
});

document.getElementById("batchExportBtn").addEventListener("click", async () => {
  const selected = [...document.querySelectorAll(".person-checkbox:checked")].map(chk => parseInt(chk.dataset.id));
  if (selected.length === 0) return;

  try {
    const res = await fetch("/api/batch/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ person_ids: selected, format: "csv" }),
    });
    if (!res.ok) {
      const data = await res.json();
      throw new Error(data.error || "Ошибка экспорта");
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "people_batch_export.csv";
    a.click();
    URL.revokeObjectURL(url);
    toast("Экспорт выполнен");
  } catch (e) {
    toast(e.message, "err");
  }
});

loadStats();
loadTags();
loadPeople();
loadPresets();


