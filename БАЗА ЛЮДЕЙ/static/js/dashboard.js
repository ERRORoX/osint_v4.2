async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Ошибка запроса");
  return data;
}

function toast(msg, type = "ok") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast ${type}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

let charts = {};

async function loadAnalytics() {
  try {
    const data = await api("/api/analytics");
    renderCharts(data);
  } catch (e) {
    toast(e.message, "err");
  }
}

function renderCharts(data) {
  // Страны
  if (charts.countries) charts.countries.destroy();
  const ctxCountries = document.getElementById("countriesChart").getContext("2d");
  charts.countries = new Chart(ctxCountries, {
    type: "pie",
    data: {
      labels: data.countries.map(c => c.country),
      datasets: [{
        data: data.countries.map(c => c.count),
        backgroundColor: [
          "#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6",
          "#ec4899", "#06b6d4", "#84cc16", "#f97316", "#6366f1"
        ],
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom" } },
    },
  });

  // Операторы
  if (charts.operators) charts.operators.destroy();
  const ctxOperators = document.getElementById("operatorsChart").getContext("2d");
  charts.operators = new Chart(ctxOperators, {
    type: "bar",
    data: {
      labels: data.operators.map(o => o.operator),
      datasets: [{
        label: "Контакты",
        data: data.operators.map(o => o.count),
        backgroundColor: "#3b82f6",
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
    },
  });

  // Возраст
  if (charts.ages) charts.ages.destroy();
  const ctxAges = document.getElementById("agesChart").getContext("2d");
  charts.ages = new Chart(ctxAges, {
    type: "line",
    data: {
      labels: data.ages.map(a => a.age),
      datasets: [{
        label: "Контакты",
        data: data.ages.map(a => a.count),
        borderColor: "#10b981",
        backgroundColor: "rgba(16, 185, 129, 0.1)",
        fill: true,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
    },
  });

  // Теги
  if (charts.tags) charts.tags.destroy();
  const ctxTags = document.getElementById("tagsChart").getContext("2d");
  charts.tags = new Chart(ctxTags, {
    type: "doughnut",
    data: {
      labels: data.tags.map(t => t.name),
      datasets: [{
        data: data.tags.map(t => t.count),
        backgroundColor: data.tags.map(t => t.color),
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom" } },
    },
  });

  // Активность
  if (charts.activity) charts.activity.destroy();
  const ctxActivity = document.getElementById("activityChart").getContext("2d");
  charts.activity = new Chart(ctxActivity, {
    type: "line",
    data: {
      labels: data.activity.slice().reverse().map(a => a.date),
      datasets: [{
        label: "Новые контакты",
        data: data.activity.slice().reverse().map(a => a.count),
        borderColor: "#f59e0b",
        backgroundColor: "rgba(245, 158, 11, 0.1)",
        fill: true,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
    },
  });
}

document.getElementById("refreshBtn").addEventListener("click", loadAnalytics);

loadAnalytics();
