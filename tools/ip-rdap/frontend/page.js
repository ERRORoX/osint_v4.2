(() => {
  "use strict";
  const form = document.getElementById("iprdap-form");
  const input = document.getElementById("ip-address");
  const result = document.getElementById("ip-result");
  const button = document.getElementById("ip-submit");
  const status = document.getElementById("ip-status");
  const graphStatus = document.getElementById("ip-graph-status");
  const copyButton = document.getElementById("ip-copy");
  if (!form || !input || !result || !button || !status || !graphStatus || !copyButton) return;

  let requestId = 0;
  let lastOutput = "";

  function setStatus(message, state) {
    status.textContent = message;
    status.dataset.state = state || "idle";
  }

  function stableId(type, value) {
    let hash = 2166136261;
    const source = String(value || "").trim().toLowerCase();
    for (let i = 0; i < source.length; i += 1) {
      hash ^= source.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return type + ":" + (hash >>> 0).toString(16).padStart(8, "0");
  }

  function parseOutput(output) {
    const fields = {};
    String(output || "").split("\n").forEach((line) => {
      const separator = line.indexOf(":");
      if (separator < 0) return;
      fields[line.slice(0, separator).trim()] = line.slice(separator + 1).trim();
    });
    return fields;
  }

  function formatDate(value) {
    if (!value || value === "—") return "Нет данных";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    const parts = value.match(/^(\\d{4})-(\\d{2})-(\\d{2})T(\\d{2}):(\\d{2})/);
    const zoneMatch = value.match(/([+-])(\\d{2}):(\\d{2})$/);
    const formatted = parts
      ? new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "long", year: "numeric" }).format(new Date(Date.UTC(Number(parts[1]), Number(parts[2]) - 1, Number(parts[3])))) + ", " + parts[4] + ":" + parts[5]
      : new Intl.DateTimeFormat("ru-RU", { dateStyle: "long", timeStyle: "short" }).format(date);
    const zone = zoneMatch ? " (UTC" + (zoneMatch[1] === "+" ? "+" : "−") + zoneMatch[2] + ":" + zoneMatch[3] + ")" : " (UTC)";
    return formatted + zone;
  }

  function createValue(label, value, options = {}) {
    const item = document.createElement("div");
    item.className = "iprdap-field" + (options.wide ? " is-wide" : "") + (options.emphasis ? " is-emphasis" : "");
    const name = document.createElement("span");
    name.className = "iprdap-field-label";
    name.textContent = label;
    const content = document.createElement("strong");
    content.className = "iprdap-field-value" + (options.mono ? " is-mono" : "");
    content.textContent = value && value !== "—" ? value : "Не указана регистратором";
    item.append(name, content);
    return item;
  }

  function renderResult(output) {
    const data = parseOutput(output);
    const sections = [
      { title: "Основные сведения", className: "primary", fields: [
        ["IP-адрес", data.IP, { emphasis: true, mono: true }],
        ["Версия протокола", data.Версия],
        ["Организация", data.Организация, { wide: true }],
        ["Страна", data.Страна]
      ]},
      { title: "Сетевая информация", className: "", fields: [
        ["Диапазон сети", data.Сеть, { wide: true, mono: true }],
        ["CIDR", data.CIDR, { wide: true, mono: true }],
        ["Название сети", data["Название сети"], { wide: true }],
        ["Тип выделения", data.Тип, { wide: true }]
      ]},
      { title: "Регистрационные события", className: "", fields: [
        ["Дата регистрации", formatDate(data.Регистрация)],
        ["Последнее изменение", formatDate(data.Изменено)],
        ["Источник данных", data.Источник || "RDAP"]
      ]},
      { title: "BGP / автономная система", className: "", fields: [
        ["Origin ASN", data.ASN],
        ["BGP-префикс", data["BGP-префикс"], { wide: true, mono: true }],
        ["Страна ASN", data["ASN-страна"]],
        ["Реестр ASN", data["ASN-реестр"]],
        ["Дата выделения ASN", data["ASN-регистрация"]],
        ["Организация ASN", data["ASN-организация"], { wide: true }],
        ["Источник BGP", data["Источник ASN"], { wide: true }]
      ]},
      { title: "InternetDB / наблюдаемая поверхность", className: "", fields: [
        ["Порты из снимка", data["InternetDB-порты"], { mono: true }],
        ["Hostnames", data["InternetDB-hostnames"], { wide: true }],
        ["Теги", data["InternetDB-теги"], { wide: true }],
        ["CPE / обнаруженное ПО", data["InternetDB-CPE"], { wide: true }],
        ["CVE-идентификаторы", data["InternetDB-CVE"], { wide: true }],
        ["Источник", data["Источник InternetDB"], { wide: true }]
      ]}
    ];

    result.replaceChildren();
    sections.forEach((section) => {
      const group = document.createElement("section");
      group.className = "iprdap-data-section" + (section.className ? " " + section.className : "");
      const heading = document.createElement("h3");
      heading.className = "iprdap-data-title";
      heading.textContent = section.title;
      const grid = document.createElement("div");
      grid.className = "iprdap-data-grid";
      section.fields.forEach(([label, value, options]) => {
        grid.appendChild(createValue(label, value, options || {}));
      });
      group.append(heading, grid);
      result.appendChild(group);
    });
  }

  function extractField(output, label) {
    const prefix = label.toLowerCase() + ":";
    const line = String(output || "").split("\n").find((item) => item.trim().toLowerCase().startsWith(prefix));
    return line ? line.slice(line.indexOf(":") + 1).trim() : "";
  }

  async function saveToGraph(ip, output) {
    const fields = parseOutput(output);
    const value = (label) => {
      const raw = String(fields[label] || "").trim();
      return raw && raw !== "—" && raw.toLowerCase() !== "не указана" ? raw : "";
    };
    const organization = value("Организация");
    const network = value("Сеть");
    const cidr = value("CIDR");
    const networkName = value("Название сети");
    const allocationType = value("Тип");
    const country = value("Страна");
    const version = value("Версия");
    const registered = value("Регистрация");
    const changed = value("Изменено");
    const source = value("Источник") || "RDAP";
    const asn = value("ASN");
    const bgpPrefix = value("BGP-префикс");
    const asnCountry = value("ASN-страна");
    const asnRegistry = value("ASN-реестр");
    const asnAllocated = value("ASN-регистрация");
    const asnOrganization = value("ASN-организация");
    const dbPorts = value("InternetDB-порты");
    const dbHosts = value("InternetDB-hostnames");
    const dbTags = value("InternetDB-теги");
    const dbCpes = value("InternetDB-CPE");
    const dbCves = value("InternetDB-CVE");
    const ipId = stableId("ip", ip);

    const ipDetails = [
      "Источник: IP Registry / " + source,
      version && "Версия: " + version,
      network && "Диапазон сети: " + network,
      cidr && "CIDR: " + cidr,
      networkName && "Название сети: " + networkName,
      allocationType && "Тип выделения: " + allocationType,
      country && "Страна: " + country,
      organization && "Организация: " + organization,
      registered && "Дата регистрации: " + registered,
      changed && "Последнее изменение: " + changed,
      asn && "Origin ASN: " + asn,
      bgpPrefix && "BGP-префикс: " + bgpPrefix,
      asnCountry && "Страна ASN: " + asnCountry,
      asnRegistry && "Реестр ASN: " + asnRegistry,
      asnAllocated && "Выделен ASN: " + asnAllocated,
      asnOrganization && "Организация ASN: " + asnOrganization,
      dbPorts && "InternetDB-порты: " + dbPorts,
      dbHosts && "InternetDB-hostnames: " + dbHosts,
      dbTags && "InternetDB-теги: " + dbTags,
      dbCpes && "InternetDB-CPE: " + dbCpes,
      dbCves && "InternetDB-CVE: " + dbCves
    ].filter(Boolean).join("\\n");

    const nodes = [{
      id: ipId,
      type: "ip",
      label: ip,
      details: ipDetails
    }];
    const edges = [];

    if (organization) {
      const orgId = stableId("organization", organization);
      const organizationDetails = [
        "Организация-владелец сети по данным RDAP.",
        country && "Страна: " + country,
        network && "Диапазон сети: " + network,
        cidr && "CIDR: " + cidr,
        networkName && "Название сети: " + networkName,
        allocationType && "Тип выделения: " + allocationType,
        registered && "Дата регистрации: " + registered,
        changed && "Последнее изменение: " + changed,
        "Источник: " + source
      ].filter(Boolean).join("\\n");
      nodes.push({
        id: orgId,
        type: "organization",
        label: organization.slice(0, 180),
        details: organizationDetails
      });
      edges.push({ source: ipId, target: orgId, label: "регистрация сети" });
    }

    const response = await fetch("/api/graph/merge", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ nodes, edges })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Не удалось сохранить IP в графе.");
    return { edges: edges.length, total: Array.isArray(data.nodes) ? data.nodes.length : null };
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const ip = input.value.trim();
    if (!ip) { setStatus("Введите IP-адрес.", "error"); input.focus(); return; }
    const currentRequest = ++requestId;
    button.disabled = true;
    copyButton.disabled = true;
    lastOutput = "";
    result.textContent = "Получение регистрационных данных…";
    setStatus("Выполняется запрос к RDAP", "loading");
    graphStatus.textContent = "Граф расследований: ожидание успешного результата RDAP.";

    try {
      const response = await fetch("/api/tools/ip-rdap/run", {
        method: "POST", headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify({ ip })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.success) throw new Error(data.error || "Не удалось выполнить RDAP-запрос.");
      if (currentRequest !== requestId) return;

      lastOutput = String(data.output || "").trim() || "RDAP вернул пустой ответ.";
      renderResult(lastOutput);
      copyButton.disabled = !lastOutput;
      setStatus("Регистрационные сведения получены", "success");

      try {
        const saved = await saveToGraph(ip, lastOutput);
        if (currentRequest !== requestId) return;
        graphStatus.textContent = "Граф расследований: IP сохранён" +
          (saved.edges ? " вместе со связью с организацией" : "") +
          (saved.total !== null ? ". Всего узлов в графе: " + saved.total : ".") +
          " Откройте главный экран → Граф расследований.";
        graphStatus.dataset.state = "success";
      } catch (graphError) {
        if (currentRequest !== requestId) return;
        graphStatus.textContent = "RDAP-поиск выполнен, но сохранить запись в граф не удалось: " + (graphError.message || "ошибка сервера");
        graphStatus.dataset.state = "error";
      }
    } catch (error) {
      if (currentRequest !== requestId) return;
      result.textContent = error.message || "Не удалось выполнить запрос.";
      setStatus("Проверка не выполнена", "error");
      graphStatus.textContent = "Граф расследований не изменён: запись добавляется только после успешного RDAP-поиска.";
    } finally {
      if (currentRequest === requestId) button.disabled = false;
    }
  });

  copyButton.addEventListener("click", async () => {
    if (!lastOutput) return;
    try {
      await navigator.clipboard.writeText(lastOutput);
      copyButton.textContent = "Скопировано";
      window.setTimeout(() => { copyButton.textContent = "Копировать"; }, 1400);
    } catch {
      setStatus("Браузер не разрешил копирование. Выделите текст результата вручную.", "error");
    }
  });
})();