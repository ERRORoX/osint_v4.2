export function wireVerifyInPane(pane) {
  const btn = pane.querySelector(".u-verify-btn");
  if (!btn || btn.dataset.wired) return;
  btn.dataset.wired = "1";

  btn.addEventListener("click", async () => {
    const cards = [...pane.querySelectorAll("[data-verify-url]")];
    const urls = cards.map((c) => c.getAttribute("data-verify-url")).filter(Boolean);
    if (!urls.length) return;

    btn.disabled = true;
    btn.textContent = "Проверяю…";
    cards.forEach((c) => { const badge = c.querySelector("[data-verify-badge]"); if (badge) { badge.textContent = "Проверка…"; badge.title = ""; } });
    try {
      // The backend intentionally caps each request at 150 URLs.
      // Split large result sets into batches so every card gets a status.
      const results = [];
      const batchSize = 150;
      const totalBatches = Math.ceil(urls.length / batchSize);
      for (let offset = 0; offset < urls.length; offset += batchSize) {
        const batch = urls.slice(offset, offset + batchSize);
        btn.textContent = totalBatches > 1
          ? `Проверяю ${Math.floor(offset / batchSize) + 1}/${totalBatches}…`
          : "Проверяю…";
        const res = await fetch("/api/verify/links", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ urls: batch }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || data.success === false) {
          throw new Error(data.error || `Сервер вернул HTTP ${res.status}`);
        }
        if (Array.isArray(data.results)) results.push(...data.results);
      }
      const byUrl = new Map(results.map((r) => [String(r.url || ""), r]));

      for (const c of cards) {
        const u = String(c.getAttribute("data-verify-url") || "");
        const r = byUrl.get(u);
        const badge = c.querySelector("[data-verify-badge]");
        if (!badge) continue;
        badge.classList.remove("is-ok", "is-bad", "is-warn");
        if (!r) {
          badge.textContent = "—";
          continue;
        }
        if (r.hint === "not_found" || r.status === 404 || r.soft_404) {
          badge.textContent = "Не найден";
          badge.classList.add("is-bad");
          badge.title = r.soft_404 ? "Сайт вернул страницу-заглушку (soft 404)." : "Сервер сообщил, что страница не найдена.";
        } else if (r.hint === "blocked" || [401, 403, 429].includes(Number(r.status))) {
          badge.textContent = `${r.status || "Блокировка"}`;
          badge.classList.add("is-warn");
          badge.title = "Сайт ограничил проверку. Существование профиля неизвестно.";
        } else if (r.hint === "reachable_unconfirmed" || r.ok) {
          badge.textContent = `${r.status || 200} · профиль не подтверждён`;
          badge.classList.add("is-warn");
          badge.title = r.redirected_to_root
            ? "Ссылка перенаправила на главную страницу сайта. Профиль не подтверждён."
            : "Страница отвечает, но HTTP 200 не доказывает существование профиля.";
        } else {
          badge.textContent = String(r.error || r.hint || "Не проверено");
          badge.classList.add("is-warn");
          badge.title = r.detail || "Не удалось надёжно проверить ссылку.";
        }
      }
    } catch (e) {
      console.warn("[username] verify failed", e);
      cards.forEach((card) => {
        const badge = card.querySelector("[data-verify-badge]");
        if (!badge) return;
        badge.textContent = "Ошибка проверки";
        badge.classList.remove("is-ok", "is-bad");
        badge.classList.add("is-warn");
        badge.title = e?.message || "Не удалось проверить ссылку.";
      });
      btn.title = e?.message || "Не удалось проверить ссылки.";
    } finally {
      btn.disabled = false;
      btn.textContent = "Проверить найденные";
    }
  });
}

