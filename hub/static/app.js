"use strict";
const $ = (id) => document.getElementById(id);
const node = (tag, text) => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};
const demos = {
  pipeline:
    "Calculate hydrogen pipeline pressure drop for 50 km, 500 mm, 8 MPa absolute, 313.15 K, 6 kg/s and 20 µm roughness.",
  cooling: "Compare cooling strategies for normal operation at seed 57.",
  copilot:
    "A chiller removes 30 kW of heat for 2 hours with COP 3. How many electrical kWh?",
  microscopy: "Show synthetic segmentation benchmark condition c03.",
};
let tools = {},
  curves = [],
  activeTool = "";
async function api(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw Error("HTTP " + res.status);
  return res.json();
}
function fields(key, parsed = {}) {
  activeTool = key;
  $("params").replaceChildren();
  $("limits").textContent = tools[key]?.limits || "";
  if (!key) return;
  for (const [name, s] of Object.entries(tools[key].input.properties)) {
    if (name === "question") continue;
    const label = node("label", s.description || name);
    let el;
    if (s.enum) {
      el = node("select", "");
      el.add(new Option("Use request or default", ""));
      s.enum.forEach((v) => el.add(new Option(v, v)));
    } else {
      el = node("input", "");
      el.type = s.type === "string" ? "text" : "number";
      el.step = s.type === "integer" ? "1" : "any";
      el.placeholder =
        s.default != null ? String(s.default) : "Enter if absent from request";
    }
    el.dataset.field = name;
    el.value = parsed[name] ?? "";
    label.append(el);
    $("params").append(label);
  }
}
async function availability() {
  const status = await api("/api/availability");
  $("cards").replaceChildren();
  for (const [key, t] of Object.entries(tools)) {
    const b = node("button", "");
    b.className = "card";
    b.append(
      node("strong", t.name),
      node("span", t.description),
      node("small", status[key]),
    );
    b.onclick = () => {
      $("tool").value = key;
      $("question").value = demos[key];
      fields(key);
    };
    $("cards").append(b);
  }
}
function graph() {
  const s = curves[+$("series").value];
  if (!s) return;
  const c = $("chart"),
    ctx = c.getContext("2d"),
    pts = s.points;
  const xs = pts.map((p) => p[0]),
    ys = pts.map((p) => p[1]),
    min = Math.min(...ys),
    max = Math.max(...ys);
  const x = (v) => 65 + (625 * (v - xs[0])) / (xs.at(-1) - xs[0] || 1),
    y = (v) => 183 - (145 * (v - min)) / (max - min || 1);
  ctx.clearRect(0, 0, c.width, c.height);
  ctx.font = "14px Segoe UI";
  ctx.fillStyle = "#3b555c";
  ctx.strokeStyle = "#d6e0de";
  for (let i = 0; i < 4; i++) {
    let v = min + ((max - min) * i) / 3;
    ctx.fillText(v.toFixed(2), 4, y(v) + 4);
    ctx.beginPath();
    ctx.moveTo(60, y(v));
    ctx.lineTo(695, y(v));
    ctx.stroke();
  }
  ctx.fillText(s.y_unit, 5, 20);
  ctx.fillText(xs[0].toFixed(0), 61, 211);
  ctx.fillText(xs.at(-1).toFixed(0) + " " + s.x_unit, 480, 211);
  ctx.strokeStyle = "#007d70";
  ctx.lineWidth = 2;
  ctx.beginPath();
  pts.forEach(([a, b], i) =>
    i ? ctx.lineTo(x(a), y(b)) : ctx.moveTo(x(a), y(b)),
  );
  ctx.stroke();
  const p = pts[+$("sample").value] || pts[0];
  ctx.beginPath();
  ctx.arc(x(p[0]), y(p[1]), 4, 0, Math.PI * 2);
  ctx.fillStyle = "#bf592a";
  ctx.fill();
  $("readout").textContent =
    s.label +
    " · " +
    p[0].toFixed(2) +
    " " +
    s.x_unit +
    " · " +
    p[1].toFixed(3) +
    " " +
    s.y_unit;
}
function show(data) {
  const out = $("output");
  out.replaceChildren(
    node(
      "strong",
      data.status.toUpperCase() + " · " + (tools[data.tool]?.name || "Hub"),
    ),
    node("p", data.message),
  );
  const r = data.result || {};
  if (r.metrics?.length) {
    const grid = node("div", "");
    grid.className = "metrics";
    for (const m of r.metrics) {
      let tile = node("div", "");
      tile.className = "metric";
      tile.append(
        node("small", m.label),
        node("b", Number(m.value.toPrecision(5)) + " " + m.unit),
      );
      grid.append(tile);
    }
    out.append(grid);
  }
  if (r.details?.comparison) {
    const table = node("table", ""),
      head = node("tr", "");
    for (const col of [
      "Strategy",
      "Outside limits",
      "Cooling energy",
      "Server peak",
    ]) {
      const th = node("th", col);
      head.append(th);
    }
    table.append(head);
    for (const [name, row] of Object.entries(r.details.comparison)) {
      const tr = node("tr", "");
      for (const val of [
        name,
        row.violation_minutes + " min",
        row.cooling_kwh.toFixed(1) + " kWh",
        row.server_peak_c.toFixed(1) + " °C",
      ])
        tr.append(node("td", val));
      table.append(tr);
    }
    out.append(table);
  }
  curves = r.series || [];
  $("plot").hidden = !curves.length;
  $("series").replaceChildren();
  curves.forEach((s, i) => $("series").add(new Option(s.label, i)));
  if (curves.length) resetPlot();
  const src = $("sources");
  src.replaceChildren();
  if (data.limits) src.append(node("p", data.limits));
  for (const u of [data.source, ...(r.citations || [])].filter(Boolean)) {
    const a = node(
      "a",
      u.startsWith("http://127.")
        ? "Local application evidence"
        : "Public application evidence",
    );
    a.href = u;
    a.target = "_blank";
    a.rel = "noopener";
    src.append(a);
  }
  const d = node("details", "");
  d.append(
    node("summary", "Inputs, outputs and provenance"),
    node("pre", JSON.stringify(data, null, 2)),
  );
  src.append(d);
  $("download").hidden = false;
  $("download").href = "/api/runs/" + data.id + "/report";
  if (data.status === "missing") {
    $("tool").value = data.tool;
    fields(data.tool, data.parsed);
  }
}
function resetPlot() {
  const s = curves[+$("series").value];
  $("sample").max = s.points.length - 1;
  $("sample").value = 0;
  graph();
}
async function historyView() {
  const rows = await api("/api/history");
  $("runs").replaceChildren();
  if (!rows.length) $("runs").textContent = "No runs in this session.";
  for (const r of rows.slice(0, 15)) {
    const b = node("button", r.question);
    b.append(
      node(
        "small",
        r.timestamp + " · " + r.status + " · " + r.elapsed_ms + " ms",
      ),
    );
    b.onclick = async () => show(await api("/api/runs/" + r.id));
    $("runs").append(b);
  }
}
$("form").onsubmit = async (e) => {
  e.preventDefault();
  $("run").disabled = true;
  $("output").textContent = "Running request…";
  $("plot").hidden = true;
  $("download").hidden = true;
  $("sources").replaceChildren();
  try {
    const params = {};
    for (const el of $("params").querySelectorAll("[data-field]"))
      if (el.value !== "")
        params[el.dataset.field] =
          el.type === "number" ? Number(el.value) : el.value;
    const task = {
      question: $("question").value,
      tool: $("tool").value || null,
      mode: $("mode").value,
      parameters: params,
    };
    show(
      await api("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(task),
      }),
    );
    await historyView();
  } catch (err) {
    $("output").textContent = String(err);
  } finally {
    $("run").disabled = false;
  }
};
$("series").onchange = resetPlot;
$("sample").oninput = graph;
$("tool").onchange = () => fields($("tool").value);
$("refresh").onclick = availability;
(async () => {
  tools = await api("/api/tools");
  for (const [k, t] of Object.entries(tools))
    $("tool").add(new Option(t.name, k));
  await Promise.all([availability(), historyView()]);
})().catch((err) => ($("output").textContent = String(err)));
