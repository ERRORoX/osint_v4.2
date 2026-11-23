/* OSINT Panel — shared profile control, injected on every workspace page. */
(function () {
  "use strict";
  const MENU_ID = "osint-shared-profile-menu";
  if (document.getElementById("osint-shared-profile")) return;

  function removeLegacyProfile() {
    const button = document.getElementById("btn-user-menu");
    const menu = document.getElementById("user-menu");
    if (button) {
      const wrapper = button.closest("#header-user, .app-header-user, .user-profile, .user-control");
      if (wrapper) wrapper.remove();
      else button.remove();
    }
    if (menu) menu.remove();
  }

  function mount() {
    if (document.getElementById("osint-shared-profile")) return;
    removeLegacyProfile();

    // Pick the actual header action area by priority. querySelector with a selector list
    // follows DOM order, which previously placed the profile in left-side header containers.
    const host = document.querySelector(".app-header-right") ||
      document.querySelector(".topbar-actions") ||
      document.querySelector(".osint-header-inner") ||
      document.querySelector("header.topbar");
    const dock = document.createElement("div");
    dock.className = "osint-shared-profile";
    dock.id = "osint-shared-profile";
    dock.innerHTML = '<button class="osint-profile-trigger" type="button" aria-expanded="false" aria-haspopup="menu" aria-controls="' + MENU_ID + '">' +
      '<span class="osint-profile-avatar" aria-hidden="true">A</span>' +
      '<span class="osint-profile-copy"><strong>Admin</strong><small>Локальный профиль</small></span>' +
      '<svg class="osint-profile-chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4"/></svg></button>' +
      '<div class="osint-profile-menu" id="' + MENU_ID + '" role="menu" hidden>' +
      '<div class="osint-profile-menu-head"><span class="osint-profile-menu-avatar">A</span><span><strong>Admin</strong><small>Локальный профиль</small></span><span class="osint-profile-local">LOCAL</span></div>' +
      '<a role="menuitem" href="/" class="osint-profile-menu-link"><span>⌂</span><span><strong>Главная</strong><small>Центр OSINT Panel</small></span><b>→</b></a>' +
      '<a role="menuitem" href="/modules/intelligence-center/" class="osint-profile-menu-link"><span>▤</span><span><strong>DATA CENTER</strong><small>Расследования · файлы · архив</small></span><b>→</b></a><a role="menuitem" href="/modules/people-database/" class="osint-profile-menu-link"><span>◎</span><span><strong>PEOPLE DATABASE</strong><small>Профили людей и связи</small></span><b>→</b></a>' +
      '<a role="menuitem" href="/p/settings/" class="osint-profile-menu-link"><span>⚙</span><span><strong>Настройки</strong><small>Параметры и API</small></span><b>→</b></a>' +
      '<a role="menuitem" href="/modules/ai-agent/" class="osint-profile-menu-link"><span>✳</span><span><strong>ИИ-помощник</strong><small>Помощь в анализе</small></span><b>→</b></a>' +
      '<a role="menuitem" href="/p/modules/" class="osint-profile-menu-link"><span>▦</span><span><strong>Менеджер модулей</strong><small>Состояние инструментов</small></span><b>→</b></a>' +
      '</div>';
    if (host) {
      host.appendChild(dock);
    } else {
      dock.classList.add("osint-profile-floating");
      document.body.appendChild(dock);
    }

    const trigger = dock.querySelector(".osint-profile-trigger");
    const menu = dock.querySelector(".osint-profile-menu");
    const close = () => { trigger.setAttribute("aria-expanded", "false"); menu.hidden = true; };
    trigger.addEventListener("click", () => {
      const open = trigger.getAttribute("aria-expanded") !== "true";
      trigger.setAttribute("aria-expanded", String(open));
      menu.hidden = !open;
    });
    document.addEventListener("click", event => { if (!dock.contains(event.target)) close(); });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && !menu.hidden) { close(); trigger.focus(); }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount, { once: true });
  else mount();
})();
