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

function toast(msg, type = "ok") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast ${type}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

let graphData = { nodes: [], links: [] };

async function loadGraphData() {
  const people = await api("/api/people");
  const nodes = people.map(p => ({
    id: p.id,
    name: p.name || "Без имени",
    phone: p.phone,
    record_count: p.record_count,
    is_favorite: p.is_favorite,
  }));

  const links = [];
  for (const person of people) {
    const relationships = await api(`/api/people/${person.id}/relationships`);
    relationships.forEach(r => {
      const targetId = r.related_person_id || (r.person_id === person.id ? r.related_person_id : r.person_id);
      if (targetId && targetId !== person.id) {
        links.push({
          source: person.id,
          target: targetId,
          type: r.relationship_type || "related",
          notes: r.notes,
        });
      }
    });
  }

  graphData = { nodes, links };
  renderGraph();
}

function renderGraph() {
  const container = document.getElementById("graphContainer");
  container.innerHTML = "";

  const width = container.clientWidth;
  const height = container.clientHeight;

  const showNames = document.getElementById("showNames").checked;
  const showPhones = document.getElementById("showPhones").checked;

  const svg = d3.select("#graphContainer")
    .append("svg")
    .attr("width", width)
    .attr("height", height);

  const simulation = d3.forceSimulation(graphData.nodes)
    .force("link", d3.forceLink(graphData.links).id(d => d.id).distance(150))
    .force("charge", d3.forceManyBody().strength(-300))
    .force("center", d3.forceCenter(width / 2, height / 2))
    .force("collision", d3.forceCollide().radius(50));

  const link = svg.append("g")
    .selectAll("line")
    .data(graphData.links)
    .enter()
    .append("line")
    .attr("stroke", "#3a4356")
    .attr("stroke-width", 2);

  const node = svg.append("g")
    .selectAll("g")
    .data(graphData.nodes)
    .enter()
    .append("g")
    .call(d3.drag()
      .on("start", dragstarted)
      .on("drag", dragged)
      .on("end", dragended));

  node.append("circle")
    .attr("r", d => d.is_favorite ? 25 : 20)
    .attr("fill", d => d.is_favorite ? "#d97706" : "#3b82f6")
    .attr("stroke", "#2a3140")
    .attr("stroke-width", 2);

  if (showNames) {
    node.append("text")
      .attr("dy", -25)
      .attr("text-anchor", "middle")
      .style("fill", "#eef1f6")
      .style("font-size", "12px")
      .text(d => d.name);
  }

  if (showPhones) {
    node.append("text")
      .attr("dy", 35)
      .attr("text-anchor", "middle")
      .style("fill", "#a7b0c0")
      .style("font-size", "10px")
      .text(d => d.phone);
  }

  node.on("click", (event, d) => {
    window.location.href = `/person/${d.id}`;
  });

  simulation.on("tick", () => {
    link
      .attr("x1", d => d.source.x)
      .attr("y1", d => d.source.y)
      .attr("x2", d => d.source.x)
      .attr("y2", d => d.source.y);

    node.attr("transform", d => `translate(${d.x},${d.y})`);
  });

  function dragstarted(event, d) {
    if (!event.active) simulation.alphaTarget(0.3).restart();
    d.fx = d.x;
    d.fy = d.y;
  }

  function dragged(event, d) {
    d.fx = event.x;
    d.fy = event.y;
  }

  function dragended(event, d) {
    if (!event.active) simulation.alphaTarget(0);
    d.fx = null;
    d.fy = null;
  }
}

document.getElementById("refreshBtn").addEventListener("click", loadGraphData);

document.getElementById("showNames").addEventListener("change", renderGraph);
document.getElementById("showPhones").addEventListener("change", renderGraph);

document.getElementById("autoDetectBtn").addEventListener("click", async () => {
  try {
    const result = await api("/api/relationships/auto-detect", { method: "POST" });
    toast(`Найдено ${result.suggestions.length} возможных связей`);
    showSuggestions(result.suggestions);
  } catch (e) {
    toast(e.message, "err");
  }
});

function showSuggestions(suggestions) {
  const container = document.getElementById("relationshipSuggestions");
  const list = document.getElementById("suggestionsList");
  container.classList.remove("hidden");

  list.innerHTML = suggestions.map(s => `
    <div class="relationship-item">
      <div class="relationship-info">
        <b>${esc(s.person1_name)}</b> → <b>${esc(s.person2_name)}</b>
        <span class="badge badge-info">${esc(s.reason)}</span>
      </div>
      <button class="btn btn-sm btn-primary" onclick="addSuggestedRelationship(${s.person1_id}, ${s.person2_id}, '${s.reason}')">Добавить</button>
    </div>
  `).join("");
}

async function addSuggestedRelationship(id1, id2, reason) {
  try {
    await api(`/api/people/${id1}/relationships`, {
      method: "POST",
      body: JSON.stringify({
        related_person_id: id2,
        relationship_type: "auto",
        notes: reason,
      }),
    });
    toast("Связь добавлена");
    await loadGraphData();
  } catch (e) {
    toast(e.message, "err");
  }
}

loadGraphData();
