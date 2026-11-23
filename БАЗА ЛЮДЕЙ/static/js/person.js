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
    return `+${p[0]} (${p.slice(1, 4)}) ${p.slice(4, 7)}-${p.slice(7, 9)}-${p.slice(9)}`;
  }
  if (p.length >= 11) return `+${p}`;
  return p;
}

function initials(name, phone) {
  if (name) {
    return name.trim().split(/\s+/).map(p => p[0]).join("").slice(0, 2).toUpperCase();
  }
  return phone ? String(phone).slice(-2) : "?";
}

function toast(msg, type = "ok") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast ${type}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

const CATEGORY_LABELS = {
  info: "Инфо",
  message: "Сообщение",
  call: "Звонок",
  note: "Заметка",
};

let allTags = [];
let activeMediaType = "photo";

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

const savedTheme = localStorage.getItem("theme") || "dark";
setTheme(savedTheme);

document.getElementById("themeToggle")?.addEventListener("click", toggleTheme);

async function loadPerson() {
  const [data, tags] = await Promise.all([
    api(`/api/people/${PERSON_ID}`),
    api("/api/tags"),
  ]);
  allTags = tags;
  document.getElementById("personTitle").textContent =
    data.person.name || formatPhone(data.person.phone);
  renderPerson(data);
}

function renderPerson(data) {
  const p = data.person;
  const selected = new Set((data.tags || []).map(t => t.id));
  const social = data.social || [];
  const aliases = data.aliases || [];
  const relationships = data.relationships || [];
  const reminders = data.reminders || [];
  const container = document.getElementById("personContent");

  const avatarUrl = p.avatar ? "/uploads/avatars/" + p.avatar : null;
  const avatarHtml = avatarUrl
    ? '<div class="avatar-large"><img src="' + avatarUrl + '" alt=""></div>'
    : '<div class="avatar-large">' + initials(p.name, p.phone) + '</div>';

  const quickActions = [];
  if (p.phone) {
    quickActions.push('<a href="tel:' + esc(p.phone) + '" class="btn btn-sm btn-ghost" title="Позвонить">📞</a>');
  }
  if (p.email) {
    quickActions.push('<a href="mailto:' + esc(p.email) + '" class="btn btn-sm btn-ghost" title="Email">✉️</a>');
  }
  if (p.max) {
    quickActions.push('<a href="' + esc(p.max) + '" target="_blank" rel="noopener" class="btn btn-sm btn-ghost" title="MAX">🧢</a>');
  }
  social.forEach(s => {
    if (s.url) {
      let icon = "🔗";
      if (s.platform === "telegram") icon = "📱";
      else if (s.platform === "vk") icon = "💬";
      else if (s.platform === "instagram") icon = "📷";
      quickActions.push('<a href="' + esc(s.url) + '" target="_blank" rel="noopener" class="btn btn-sm btn-ghost" title="' + esc(s.platform) + '">' + icon + '</a>');
    }
  });

  container.innerHTML = `
    <div class="person-grid">
      <section class="card">
        <h2>Карточка</h2>
        <div class="person-header">
          <div class="avatar-wrapper">
            ${avatarHtml}
            <label class="avatar-upload" title="Загрузить аватар">
              <input type="file" id="avatarInput" accept="image/*" hidden>
              <span>📷</span>
            </label>
            ${avatarUrl ? '<button class="avatar-delete" id="avatarDelete" title="Удалить аватар">×</button>' : ''}
          </div>
          <div class="person-header-info">
            <div class="person-header-name">${esc(p.name) || "Без имени"}</div>
            <div class="person-header-phone">${formatPhone(p.phone)}</div>
            <div class="quick-actions">${quickActions.join("")}</div>
          </div>
        </div>
        <div class="field-group">
          <label style="display:flex;align-items:center;gap:.5rem">
            <input type="checkbox" id="editFavorite" ${p.is_favorite ? "checked" : ""} style="width:auto;margin:0">
            <span>Избранный контакт</span>
          </label>
        </div>
        <div class="field-group">
          <label>Имя / ФИО</label>
          <input type="text" id="editName" value="${esc(p.name || "")}">
        </div>
        <div class="field-group">
          <label>Телефон</label>
          <input type="tel" id="editPhone" value="${esc(p.phone || "")}">
        </div>
        <div class="field-group">
          <label>Оператор</label>
          <input type="text" id="editOperator" value="${esc(p.operator || "")}">
        </div>
        <div class="field-group">
          <label>Страна</label>
          <input type="text" id="editCountry" value="${esc(p.country || "")}">
        </div>
        <div class="field-group">
          <label>Регион</label>
          <input type="text" id="editRegion" value="${esc(p.region || "")}">
        </div>
        <div class="field-group">
          <label>Город</label>
          <input type="text" id="editCity" value="${esc(p.city || "")}">
        </div>
        <div class="field-group">
          <label>Адрес</label>
          <input type="text" id="editAddress" value="${esc(p.address || "")}">
        </div>
        <div class="field-group">
          <label>MAX</label>
          <input type="text" id="editMax" value="${esc(p.max || "")}" placeholder="https://max.ru/...">
        </div>
        <div class="field-group">
          <label>Мобильный банк</label>
          <input type="text" id="editBank" value="${esc(p.bank || "")}">
        </div>
        <div class="field-group">
          <label>Дата рождения</label>
          <input type="text" id="editBirthDate" value="${esc(p.birth_date || "")}" placeholder="YYYY-MM-DD">
        </div>
        <div class="field-group">
          <label>Возраст</label>
          <input type="number" id="editAge" value="${esc(p.age ?? "")}">
        </div>
        <div class="field-group">
          <label>Email</label>
          <input type="email" id="editEmail" value="${esc(p.email || "")}">
        </div>
        <div class="field-group">
          <label>Заметки</label>
          <textarea id="editNotes" rows="3">${esc(p.notes || "")}</textarea>
        </div>
        <div class="field-group">
          <label>Теги</label>
          <div class="tag-picker" id="tagPicker">
            ${allTags.length ? allTags.map(t => `
              <label class="tag-check" style="--tag:${t.color}">
                <input type="checkbox" value="${t.id}" ${selected.has(t.id) ? "checked" : ""}>
                <span>${esc(t.name)}</span>
              </label>
            `).join("") : '<span class="hint" style="margin:0">Создайте теги на главной странице</span>'}
          </div>
        </div>
        <div class="actions-row">
          <button class="btn btn-primary" id="saveBtn">Сохранить</button>
          <button class="btn btn-danger" id="deleteBtn">Удалить контакт</button>
        </div>
      </section>

      <section class="card">
        <h2>Записи (${data.records.length})</h2>
        <div class="add-record-form">
          <textarea id="newRecordText" rows="3" placeholder="Текст новой записи"></textarea>
          <div class="row">
            <input type="date" id="newRecordDate">
            <input type="time" id="newRecordTime">
            <select id="newRecordCategory">
              <option value="info">Инфо</option>
              <option value="message">Сообщение</option>
              <option value="call">Звонок</option>
              <option value="note">Заметка</option>
            </select>
            <button class="btn btn-primary" id="addRecordBtn">Добавить</button>
          </div>
        </div>
        <div class="records-list">
          ${data.records.length ? data.records.map(r => `
            <div class="record-item" data-id="${r.id}">
              <div class="record-meta">
                ${r.record_date ? `<span>${esc(r.record_date)}</span>` : ""}
                ${r.record_time ? `<span>${esc(r.record_time)}</span>` : ""}
                <span class="badge badge-${r.category}">${CATEGORY_LABELS[r.category] || r.category}</span>
                <button class="btn btn-sm btn-ghost edit-record" data-id="${r.id}">Изменить</button>
                <button class="btn btn-sm btn-danger delete-record" data-id="${r.id}">Удалить</button>
              </div>
              <div class="record-text" id="record-text-${r.id}">${esc(r.text)}</div>
            </div>
          `).join("") : '<p class="empty">Записей пока нет</p>'}
        </div>
      </section>
    </div>

    <section class="card section-gap">
      <h2>Соцсети и псевдонимы</h2>
      <div class="tools-grid">
        <div class="tool-item">
          <h3>Профили</h3>
          ${social.length ? social.map(s => `
            <div style="margin-bottom:.45rem">
              <b>${esc(s.platform)}</b>: ${esc(s.title || "")}
              ${s.url ? `<br><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.url)}</a>` : ""}
              ${s.extra ? `<br><span class="hint" style="margin:0">${esc(s.extra)}</span>` : ""}
            </div>
          `).join("") : '<p class="hint" style="margin:0">Нет соцсетей — импортируйте анкету</p>'}
        </div>
        <div class="tool-item">
          <h3>Телефонные книги / псевдонимы</h3>
          ${aliases.length
            ? `<div>${aliases.map(a => `<span class="tag-chip" style="--tag:#64748b">${esc(a.alias)}</span>`).join(" ")}</div>`
            : '<p class="hint" style="margin:0">Псевдонимов нет</p>'}
        </div>
      </div>
    </section>

    <section class="card section-gap">
      <h2>Связи с другими контактами</h2>
      <div class="add-relationship-form">
        <input type="text" id="relationshipSearch" placeholder="Поиск контакта для связи...">
        <select id="relationshipType">
          <option value="related">Связан</option>
          <option value="family">Семья</option>
          <option value="colleague">Коллега</option>
          <option value="friend">Друг</option>
          <option value="other">Другое</option>
        </select>
        <input type="text" id="relationshipNotes" placeholder="Заметка о связи">
        <button class="btn btn-primary" id="addRelationshipBtn">Добавить связь</button>
      </div>
      <div id="relationshipsList" class="relationships-list">
        ${relationships.length ? relationships.map(r => `
          <div class="relationship-item" data-id="${r.id}">
            <div class="relationship-info">
              <b>${esc(r.name || "Без имени")}</b>
              <span class="badge badge-info">${esc(r.relationship_type || "related")}</span>
              ${r.phone ? `<span style="color:var(--muted);font-size:.85rem">${formatPhone(r.phone)}</span>` : ""}
            </div>
            ${r.notes ? `<div class="relationship-notes">${esc(r.notes)}</div>` : ""}
            <button class="btn btn-sm btn-danger delete-relationship" data-id="${r.id}">Удалить</button>
          </div>
        `).join("") : '<p class="empty">Связей нет</p>'}
      </div>
    </section>

    <section class="card section-gap">
      <h2>Напоминания</h2>
      <div class="add-reminder-form">
        <input type="date" id="reminderDate">
        <input type="time" id="reminderTime">
        <input type="text" id="reminderTitle" placeholder="Заголовок">
        <button class="btn btn-primary" id="addReminderBtn">Добавить</button>
      </div>
      <div id="remindersList" class="reminders-list">
        ${reminders.length ? reminders.map(r => `
          <div class="reminder-item ${r.is_completed ? 'completed' : ''}" data-id="${r.id}">
            <div class="reminder-info">
              <input type="checkbox" class="reminder-check" ${r.is_completed ? 'checked' : ''}>
              <span class="reminder-title">${esc(r.title || 'Без заголовка')}</span>
              ${r.reminder_date ? `<span class="reminder-date">${esc(r.reminder_date)}</span>` : ''}
              ${r.reminder_time ? `<span class="reminder-time">${esc(r.reminder_time)}</span>` : ''}
            </div>
            <button class="btn btn-sm btn-danger delete-reminder" data-id="${r.id}">Удалить</button>
          </div>
        `).join("") : '<p class="empty">Напоминаний нет</p>'}
      </div>
    </section>

    <section class="card section-gap">
      <h2>История изменений</h2>
      <button class="btn btn-sm btn-ghost" id="loadAuditBtn">Загрузить историю</button>
      <div id="auditList" class="audit-list">
        <p class="empty">Нажмите "Загрузить историю"</p>
      </div>
    </section>

    <section class="card section-gap">
      <h2>Медиафайлы</h2>
      <div class="upload-tabs">
        <button class="upload-tab active" data-type="photo">Фото</button>
        <button class="upload-tab" data-type="voice">Голос</button>
        <button class="upload-tab" data-type="video">Видео</button>
      </div>
      <div class="upload-zone" id="uploadZone">
        <input type="file" id="fileInput">
        <p id="uploadHint">Нажмите или перетащите файл сюда</p>
        <p style="font-size:.8rem;margin-top:.4rem" id="uploadFormats">JPG, PNG, GIF, WEBP</p>
      </div>
      <input type="text" id="mediaCaption" placeholder="Подпись (необязательно)" style="margin-bottom:.85rem">
      <div class="media-grid">${renderMedia(data.media)}</div>
    </section>
  `;

  bindEvents();
}

function renderMedia(media) {
  if (!media.length) return '<p class="empty">Файлов нет</p>';
  return media.map(m => {
    const subdir = m.media_type === "photo" ? "photos" : m.media_type;
    const url = `/uploads/${subdir}/${m.filename}`;
    let content = "";
    if (m.media_type === "photo") content = `<img src="${url}" alt="${esc(m.original_name)}" class="media-img" data-url="${url}">`;
    else if (m.media_type === "voice") content = `<audio controls src="${url}"></audio>`;
    else content = `<video controls src="${url}" style="max-height:160px"></video>`;
    return `
      <div class="media-item">
        <button class="media-delete" data-id="${m.id}">×</button>
        ${content}
        <div class="media-caption">${esc(m.caption || m.original_name)}</div>
      </div>
    `;
  }).join("");
}

function selectedTagIds() {
  return [...document.querySelectorAll("#tagPicker input:checked")].map(el => Number(el.value));
}

function bindEvents() {
  document.getElementById("saveBtn").addEventListener("click", async () => {
    try {
      await api(`/api/people/${PERSON_ID}`, {
        method: "PUT",
      body: JSON.stringify({
          name: document.getElementById("editName").value,
          phone: document.getElementById("editPhone").value,
          email: document.getElementById("editEmail").value,
          notes: document.getElementById("editNotes").value,
          operator: document.getElementById("editOperator").value,
          country: document.getElementById("editCountry").value,
          region: document.getElementById("editRegion").value,
          city: document.getElementById("editCity").value,
          address: document.getElementById("editAddress").value,
          max: document.getElementById("editMax").value,
          bank: document.getElementById("editBank").value,
          birth_date: document.getElementById("editBirthDate").value,
          age: document.getElementById("editAge").value,
          tag_ids: selectedTagIds(),
          is_favorite: document.getElementById("editFavorite").checked,
        }),
      });
      toast("Сохранено");
      await loadPerson();
    } catch (e) {
      toast(e.message, "err");
    }
  });

  document.getElementById("deleteBtn").addEventListener("click", async () => {
    if (!confirm("Удалить контакт и все связанные данные?")) return;
    await api(`/api/people/${PERSON_ID}`, { method: "DELETE" });
    location.href = "/";
  });

  document.getElementById("addRecordBtn").addEventListener("click", async () => {
    const text = document.getElementById("newRecordText").value.trim();
    if (!text) return;
    try {
      await api(`/api/people/${PERSON_ID}/records`, {
        method: "POST",
        body: JSON.stringify({
          text,
          record_date: document.getElementById("newRecordDate").value || null,
          record_time: document.getElementById("newRecordTime").value || null,
          category: document.getElementById("newRecordCategory").value,
        }),
      });
      toast("Запись добавлена");
      await loadPerson();
    } catch (e) {
      toast(e.message, "err");
    }
  });

  document.querySelectorAll(".delete-record").forEach(btn => {
    btn.addEventListener("click", async () => {
      await api(`/api/records/${btn.dataset.id}`, { method: "DELETE" });
      await loadPerson();
    });
  });

  document.querySelectorAll(".edit-record").forEach(btn => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.id;
      const box = document.getElementById(`record-text-${id}`);
      const next = prompt("Текст записи:", box.textContent);
      if (next == null) return;
      await api(`/api/records/${id}`, {
        method: "PUT",
        body: JSON.stringify({ text: next }),
      });
      toast("Запись обновлена");
      await loadPerson();
    });
  });

  const hints = {
    photo: ["Нажмите или перетащите фото", "JPG, PNG, GIF, WEBP"],
    voice: ["Нажмите или перетащите аудио", "MP3, WAV, OGG, M4A"],
    video: ["Нажмите или перетащите видео", "MP4, AVI, MKV, MOV"],
  };

  document.querySelectorAll(".upload-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".upload-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      activeMediaType = tab.dataset.type;
      document.getElementById("uploadHint").textContent = hints[activeMediaType][0];
      document.getElementById("uploadFormats").textContent = hints[activeMediaType][1];
    });
  });

  const zone = document.getElementById("uploadZone");
  const fileInput = document.getElementById("fileInput");
  zone.addEventListener("click", () => fileInput.click());
  zone.addEventListener("dragover", e => { e.preventDefault(); zone.style.borderColor = "var(--primary)"; });
  zone.addEventListener("dragleave", () => { zone.style.borderColor = ""; });
  zone.addEventListener("drop", e => {
    e.preventDefault();
    zone.style.borderColor = "";
    if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
  });
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length) uploadFile(fileInput.files[0]);
  });

  document.querySelectorAll(".media-delete").forEach(btn => {
    btn.addEventListener("click", async () => {
      if (!confirm("Удалить файл?")) return;
      await api(`/api/media/${btn.dataset.id}`, { method: "DELETE" });
      await loadPerson();
    });
  });

  document.querySelectorAll(".media-img").forEach(img => {
    img.addEventListener("click", () => openLightbox(img.dataset.url));
    img.style.cursor = "pointer";
  });

  // Avatar upload
  const avatarInput = document.getElementById("avatarInput");
  if (avatarInput) {
    avatarInput.addEventListener("change", async () => {
      const file = avatarInput.files[0];
      if (!file) return;
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`/api/people/${PERSON_ID}/avatar`, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) {
        toast(data.error || "Ошибка загрузки аватара", "err");
        return;
      }
      toast("Аватар загружен");
      await loadPerson();
    });
  }

  // Avatar delete
  const avatarDelete = document.getElementById("avatarDelete");
  if (avatarDelete) {
    avatarDelete.addEventListener("click", async () => {
      if (!confirm("Удалить аватар?")) return;
      await api(`/api/people/${PERSON_ID}/avatar`, { method: "DELETE" });
      toast("Аватар удалён");
      await loadPerson();
    });
  }

  // Relationships
  document.getElementById("addRelationshipBtn").addEventListener("click", async () => {
    const search = document.getElementById("relationshipSearch").value.trim();
    const type = document.getElementById("relationshipType").value;
    const notes = document.getElementById("relationshipNotes").value.trim();

    if (!search) {
      toast("Введите имя или телефон контакта", "err");
      return;
    }

    // Поиск контакта
    const people = await api(`/api/people?search=${encodeURIComponent(search)}`);
    if (!people.length) {
      toast("Контакт не найден", "err");
      return;
    }

    let targetId;
    if (people.length === 1) {
      targetId = people[0].id;
    } else {
      const choice = prompt(`Найдено ${people.length} контактов. Введите ID: ${people.map(p => `#${p.id} ${p.name || p.phone}`).join(", ")}`);
      if (!choice) return;
      targetId = parseInt(choice);
      if (!people.find(p => p.id === targetId)) {
        toast("Неверный ID", "err");
        return;
      }
    }

    try {
      await api(`/api/people/${PERSON_ID}/relationships`, {
        method: "POST",
        body: JSON.stringify({
          related_person_id: targetId,
          relationship_type: type,
          notes: notes,
        }),
      });
      toast("Связь добавлена");
      document.getElementById("relationshipSearch").value = "";
      document.getElementById("relationshipNotes").value = "";
      await loadPerson();
    } catch (e) {
      toast(e.message, "err");
    }
  });

  document.querySelectorAll(".delete-relationship").forEach(btn => {
    btn.addEventListener("click", async () => {
      if (!confirm("Удалить связь?")) return;
      await api(`/api/relationships/${btn.dataset.id}`, { method: "DELETE" });
      toast("Связь удалена");
      await loadPerson();
    });
  });

  // Reminders
  document.getElementById("addReminderBtn").addEventListener("click", async () => {
    const date = document.getElementById("reminderDate").value;
    const time = document.getElementById("reminderTime").value;
    const title = document.getElementById("reminderTitle").value.trim();

    if (!title) {
      toast("Введите заголовок напоминания", "err");
      return;
    }

    try {
      await api(`/api/people/${PERSON_ID}/reminders`, {
        method: "POST",
        body: JSON.stringify({
          reminder_date: date || null,
          reminder_time: time || null,
          title: title,
        }),
      });
      toast("Напоминание добавлено");
      document.getElementById("reminderTitle").value = "";
      document.getElementById("reminderDate").value = "";
      document.getElementById("reminderTime").value = "";
      await loadPerson();
    } catch (e) {
      toast(e.message, "err");
    }
  });

  document.querySelectorAll(".reminder-check").forEach(chk => {
    chk.addEventListener("change", async () => {
      const id = chk.closest(".reminder-item").dataset.id;
      await api(`/api/reminders/${id}`, {
        method: "PUT",
        body: JSON.stringify({ is_completed: chk.checked }),
      });
      await loadPerson();
    });
  });

  document.querySelectorAll(".delete-reminder").forEach(btn => {
    btn.addEventListener("click", async () => {
      if (!confirm("Удалить напоминание?")) return;
      await api(`/api/reminders/${btn.dataset.id}`, { method: "DELETE" });
      toast("Напоминание удалено");
      await loadPerson();
    });
  });

  // Audit log
  document.getElementById("loadAuditBtn").addEventListener("click", async () => {
    try {
      const logs = await api(`/api/audit?entity_type=person&entity_id=${PERSON_ID}`);
      const list = document.getElementById("auditList");
      if (!logs.length) {
        list.innerHTML = '<p class="empty">История пуста</p>';
        return;
      }
      list.innerHTML = logs.map(l => `
        <div class="audit-item">
          <div class="audit-meta">
            <span class="badge badge-info">${esc(l.action)}</span>
            <span style="color:var(--muted);font-size:.85rem">${esc(l.created_at)}</span>
          </div>
          ${l.old_value ? `<div class="audit-diff"><strong>Было:</strong> <pre>${esc(l.old_value)}</pre></div>` : ''}
          ${l.new_value ? `<div class="audit-diff"><strong>Стало:</strong> <pre>${esc(l.new_value)}</pre></div>` : ''}
        </div>
      `).join("");
    } catch (e) {
      toast(e.message, "err");
    }
  });
}

async function uploadFile(file) {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("media_type", activeMediaType);
  fd.append("caption", document.getElementById("mediaCaption").value);
  const res = await fetch(`/api/people/${PERSON_ID}/media`, { method: "POST", body: fd });
  const data = await res.json();
  if (!res.ok) {
    toast(data.error || "Ошибка загрузки", "err");
    return;
  }
  document.getElementById("mediaCaption").value = "";
  toast("Файл загружен");
  await loadPerson();
}

// Lightbox functionality
const lightbox = document.getElementById("lightbox");
const lightboxImg = document.getElementById("lightboxImg");
const lightboxClose = document.querySelector(".lightbox-close");

function openLightbox(url) {
  lightboxImg.src = url;
  lightbox.classList.remove("hidden");
}

function closeLightbox() {
  lightbox.classList.add("hidden");
  lightboxImg.src = "";
}

lightboxClose.addEventListener("click", closeLightbox);
lightbox.addEventListener("click", (e) => {
  if (e.target === lightbox) closeLightbox();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !lightbox.classList.contains("hidden")) closeLightbox();
});

loadPerson();
