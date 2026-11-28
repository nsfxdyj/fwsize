import json
from pathlib import Path


PAGE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>fwsize — firmware footprint</title>
<style>
:root {
  color-scheme: light;
  --paper: #fafafa;
  --ink: #141413;
  --muted: #65635f;
  --rule: #d3d3d3;
  --soft: #f5f5f5;
  --growth: #d55930;
  --reduction: #607bb8;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 14px;
  line-height: 1.5;
}
.mono, .number, th, td:not(:first-child), .eyebrow {
  font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
  font-variant-numeric: tabular-nums;
}
.masthead {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(280px, 42%);
  gap: 32px;
  padding: 38px max(24px, calc((100vw - 1400px) / 2));
  border-bottom: 6px solid var(--ink);
}
.eyebrow {
  margin: 0 0 12px;
  font-size: 11px;
  letter-spacing: .16em;
  text-transform: uppercase;
}
h1 {
  max-width: 800px;
  margin: 0;
  font-size: clamp(34px, 5vw, 68px);
  font-weight: 650;
  letter-spacing: -.045em;
  line-height: .98;
}
.source {
  align-self: end;
  margin: 0;
  overflow-wrap: anywhere;
  color: var(--muted);
  font-size: 12px;
}
main { max-width: 1400px; margin: 0 auto; padding: 0 24px 56px; }
.summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  border-bottom: 1px solid var(--ink);
}
.metric { padding: 24px 20px 24px 0; }
.metric + .metric { border-left: 1px solid var(--rule); padding-left: 20px; }
.metric-label { margin: 0 0 8px; color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .08em; }
.metric-value { margin: 0; font-size: clamp(22px, 3vw, 34px); font-weight: 600; letter-spacing: -.03em; }
.metric-note { margin: 5px 0 0; color: var(--muted); font-size: 12px; }
section.data { margin-top: 42px; }
.section-heading { display: flex; align-items: baseline; justify-content: space-between; gap: 16px; margin-bottom: 12px; }
h2 { margin: 0; font-size: 18px; letter-spacing: -.015em; }
.section-note { margin: 0; color: var(--muted); font-size: 12px; }
.controls {
  position: sticky;
  top: 0;
  z-index: 2;
  display: grid;
  grid-template-columns: minmax(220px, 1fr) 180px 180px;
  gap: 1px;
  margin: 0 0 16px;
  background: var(--rule);
  border: 1px solid var(--rule);
}
.control { display: grid; gap: 4px; padding: 9px 12px; background: var(--paper); }
.control label { color: var(--muted); font-size: 10px; letter-spacing: .1em; text-transform: uppercase; }
input, select {
  width: 100%;
  min-width: 0;
  padding: 2px 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--ink);
  font: inherit;
}
input:focus-visible, select:focus-visible { box-shadow: 0 2px 0 var(--ink); }
.table-wrap { overflow-x: auto; border-top: 1px solid var(--ink); }
table { width: 100%; border-collapse: collapse; }
th {
  padding: 10px 12px;
  border-bottom: 1px solid var(--ink);
  color: var(--muted);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: .08em;
  text-align: right;
  text-transform: uppercase;
  white-space: nowrap;
}
td { padding: 10px 12px; border-bottom: 1px solid var(--rule); text-align: right; white-space: nowrap; }
th:first-child, td:first-child { padding-left: 0; text-align: left; white-space: normal; overflow-wrap: anywhere; }
th:last-child, td:last-child { padding-right: 0; }
tbody tr:hover { background: var(--soft); }
.empty { padding: 24px 0; color: var(--muted); text-align: left !important; }
.bar-track { display: inline-block; width: 110px; height: 7px; margin-right: 10px; background: #e8e8e8; vertical-align: middle; }
.bar-fill { display: block; height: 100%; background: var(--ink); }
.delta-track { position: relative; display: inline-block; width: 120px; height: 8px; background: #e8e8e8; vertical-align: middle; }
.delta-track::after { content: ""; position: absolute; left: 50%; top: -3px; width: 1px; height: 14px; background: var(--ink); }
.delta-fill { position: absolute; top: 0; height: 100%; }
.delta-fill.positive { left: 50%; background: var(--growth); }
.delta-fill.negative { right: 50%; background: var(--reduction); }
.positive-text { color: var(--growth); }
.negative-text { color: var(--reduction); }
.status { display: inline-block; min-width: 64px; font-size: 11px; text-transform: uppercase; letter-spacing: .06em; }
footer { max-width: 1400px; margin: 0 auto; padding: 20px 24px 36px; border-top: 1px solid var(--rule); color: var(--muted); font-size: 12px; }
footer p { max-width: 850px; margin: 0; }
[hidden] { display: none !important; }
@media (max-width: 760px) {
  .masthead { grid-template-columns: 1fr; gap: 20px; padding: 28px 20px; }
  main { padding: 0 20px 40px; }
  .summary { grid-template-columns: 1fr; }
  .metric { padding: 16px 0; }
  .metric + .metric { border-left: 0; border-top: 1px solid var(--rule); padding-left: 0; }
  .controls { position: static; grid-template-columns: 1fr; }
  .section-heading { align-items: flex-start; flex-direction: column; gap: 4px; }
  th, td { padding: 9px 8px; }
}
@media print {
  .controls { display: none; }
  .table-wrap { overflow: visible; }
  body { background: white; }
  .masthead { padding: 20px 0; }
  main { padding: 0; }
  section.data { break-inside: avoid; }
}
</style>
</head>
<body>
<header class="masthead">
  <div>
    <p class="eyebrow">fwsize / <span id="mode">report</span></p>
    <h1 id="title">Firmware footprint</h1>
  </div>
  <p id="source" class="source mono"></p>
</header>
<main>
  <section id="summary" class="summary" aria-label="Memory summary"></section>
  <section class="data" aria-labelledby="sections-title">
    <div class="section-heading">
      <h2 id="sections-title">Allocated sections</h2>
      <p id="sections-note" class="section-note"></p>
    </div>
    <div class="table-wrap">
      <table>
        <thead id="section-head"></thead>
        <tbody id="section-body"></tbody>
      </table>
    </div>
  </section>
  <section class="data" aria-labelledby="symbols-title">
    <div class="section-heading">
      <h2 id="symbols-title">Symbols</h2>
      <p id="row-count" class="section-note"></p>
    </div>
    <div class="controls">
      <div class="control">
        <label for="search">Search symbols</label>
        <input id="search" type="search" autocomplete="off" placeholder="name or section">
      </div>
      <div class="control">
        <label for="sort">Sort by</label>
        <select id="sort">
          <option value="size">Size, largest first</option>
          <option value="name">Name, A–Z</option>
          <option value="section">Section, A–Z</option>
        </select>
      </div>
      <div id="status-control" class="control">
        <label for="status">Change</label>
        <select id="status">
          <option value="all">All changes</option>
          <option value="added">Added</option>
          <option value="removed">Removed</option>
          <option value="changed">Changed</option>
        </select>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead id="symbol-head"></thead>
        <tbody id="symbol-body"></tbody>
      </table>
    </div>
  </section>
</main>
<footer>
  <p>Flash counts allocated non-NOBITS sections. RAM counts allocated writable sections. Linker scripts can define different device-specific costs; compare these numbers with your actual memory map.</p>
</footer>
<noscript>This report needs JavaScript for tables and filtering. No network access is required.</noscript>
<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script>
"use strict";
const report = JSON.parse(document.getElementById("report-data").textContent);
const isDiff = report.kind === "diff";

function element(tag, text, className) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (className) item.className = className;
  return item;
}

function bytes(value, signed = false) {
  if (value === 0) return "0 B";
  const sign = signed && value > 0 ? "+" : "";
  if (Math.abs(value) < 1024) return sign + value + " B";
  const units = ["KiB", "MiB", "GiB", "TiB"];
  let scaled = value;
  let unit = units[0];
  for (const candidate of units) {
    scaled /= 1024;
    unit = candidate;
    if (Math.abs(scaled) < 1024) break;
  }
  return sign + scaled.toFixed(1) + " " + unit;
}

function tableHeader(target, labels) {
  const row = element("tr");
  labels.forEach(label => row.append(element("th", label)));
  target.replaceChildren(row);
}

function cells(row, values) {
  values.forEach(value => {
    const cell = element("td");
    if (value instanceof Node) cell.append(value);
    else cell.textContent = value;
    row.append(cell);
  });
}

function emptyRow(target, columns, message) {
  const row = element("tr");
  const cell = element("td", message, "empty");
  cell.colSpan = columns;
  row.append(cell);
  target.replaceChildren(row);
}

function deltaText(value) {
  const item = element("span", bytes(value, true));
  if (value > 0) item.className = "positive-text";
  if (value < 0) item.className = "negative-text";
  return item;
}

function sizeBar(value, maximum) {
  const track = element("span", "", "bar-track");
  const fill = element("span", "", "bar-fill");
  fill.style.width = (maximum ? value / maximum * 100 : 0) + "%";
  track.append(fill);
  track.title = bytes(value);
  return track;
}

function deltaBar(value, maximum) {
  const track = element("span", "", "delta-track");
  const direction = value < 0 ? "negative" : "positive";
  const fill = element("span", "", "delta-fill " + direction);
  fill.style.width = (maximum ? Math.abs(value) / maximum * 50 : 0) + "%";
  track.append(fill);
  track.title = bytes(value, true);
  return track;
}

function renderSummary(items) {
  const target = document.getElementById("summary");
  target.replaceChildren();
  items.forEach(item => {
    const block = element("div", "", "metric");
    block.append(element("p", item.label, "metric-label"));
    block.append(element("p", item.value, "metric-value number"));
    block.append(element("p", item.note, "metric-note"));
    target.append(block);
  });
}

function renderSections() {
  const body = document.getElementById("section-body");
  if (isDiff) {
    document.getElementById("sections-title").textContent = "Section changes";
    document.getElementById("sections-note").textContent = report.sections.length + " changed sections";
    tableHeader(document.getElementById("section-head"), ["Section", "Old", "New", "Delta", "Trend"]);
    body.replaceChildren();
    if (!report.sections.length) {
      emptyRow(body, 5, "No section size changes");
      return;
    }
    const maximum = Math.max(...report.sections.map(item => Math.abs(item.delta)));
    report.sections.forEach(item => {
      const row = element("tr");
      cells(row, [item.name, bytes(item.old_size), bytes(item.new_size), deltaText(item.delta), deltaBar(item.delta, maximum)]);
      body.append(row);
    });
    return;
  }
  const sections = report.firmware.sections.filter(item => item.allocated).sort((a, b) => b.size - a.size || a.name.localeCompare(b.name));
  document.getElementById("sections-note").textContent = sections.length + " allocated sections";
  tableHeader(document.getElementById("section-head"), ["Section", "Size", "Type", "Flags", "Share"]);
  body.replaceChildren();
  if (!sections.length) {
    emptyRow(body, 5, "No allocated sections");
    return;
  }
  const maximum = Math.max(...sections.map(item => item.size));
  sections.forEach(item => {
    const row = element("tr");
    cells(row, [item.name, bytes(item.size), item.kind, item.writable ? "rw" : "ro", sizeBar(item.size, maximum)]);
    body.append(row);
  });
}

function symbolItems() {
  return isDiff ? report.symbols : report.firmware.symbols;
}

function renderSymbols() {
  const query = document.getElementById("search").value.trim().toLocaleLowerCase();
  const status = document.getElementById("status").value;
  const sort = document.getElementById("sort").value;
  let items = symbolItems().filter(item => {
    const matchesText = (item.name + " " + item.section).toLocaleLowerCase().includes(query);
    return matchesText && (!isDiff || status === "all" || item.status === status);
  });
  items = [...items].sort((a, b) => {
    if (sort === "name") return a.name.localeCompare(b.name) || a.section.localeCompare(b.section);
    if (sort === "section") return a.section.localeCompare(b.section) || a.name.localeCompare(b.name);
    const aSize = isDiff ? Math.abs(a.delta) : a.size;
    const bSize = isDiff ? Math.abs(b.delta) : b.size;
    return bSize - aSize || a.name.localeCompare(b.name);
  });
  const labels = isDiff ? ["Symbol", "Section", "Status", "Old", "New", "Delta"] : ["Symbol", "Size", "Section", "Type", "Binding"];
  tableHeader(document.getElementById("symbol-head"), labels);
  const body = document.getElementById("symbol-body");
  body.replaceChildren();
  document.getElementById("row-count").textContent = items.length + " of " + symbolItems().length + " rows";
  if (!items.length) {
    emptyRow(body, labels.length, "No symbols match these filters");
    return;
  }
  items.forEach(item => {
    const row = element("tr");
    if (isDiff) {
      cells(row, [item.name, item.section, element("span", item.status, "status"), bytes(item.old_size), bytes(item.new_size), deltaText(item.delta)]);
    } else {
      cells(row, [item.name, bytes(item.size), item.section, item.kind, item.binding]);
    }
    body.append(row);
  });
}

function initialize() {
  document.getElementById("mode").textContent = isDiff ? "build comparison" : "scan";
  if (isDiff) {
    document.getElementById("title").textContent = "Build delta";
    document.getElementById("source").textContent = report.old.source + "  →  " + report.new.source;
    document.getElementById("symbols-title").textContent = "Changed symbols";
    document.querySelector('#sort option[value="size"]').textContent = "Absolute delta, largest first";
    renderSummary([
      {label: "Old build", value: bytes(report.old.flash_bytes), note: "flash / " + bytes(report.old.ram_bytes) + " RAM"},
      {label: "New build", value: bytes(report.new.flash_bytes), note: "flash / " + bytes(report.new.ram_bytes) + " RAM"},
      {label: "Build delta", value: bytes(report.flash_delta, true), note: "flash / " + bytes(report.ram_delta, true) + " RAM"}
    ]);
  } else {
    document.getElementById("source").textContent = report.firmware.source + "  ·  ELF" + report.firmware.bits + "  ·  " + report.firmware.byte_order + "-endian";
    document.getElementById("symbols-title").textContent = "Symbol sizes";
    document.getElementById("status-control").hidden = true;
    document.querySelector(".controls").style.gridTemplateColumns = "minmax(220px, 1fr) 180px";
    renderSummary([
      {label: "Flash", value: bytes(report.firmware.flash_bytes), note: "allocated non-NOBITS sections"},
      {label: "RAM", value: bytes(report.firmware.ram_bytes), note: "allocated writable sections"},
      {label: "Symbols", value: String(report.firmware.symbols.length), note: report.firmware.symbols.length ? "sized static or dynamic symbols" : "section data only; image may be stripped"}
    ]);
  }
  renderSections();
  renderSymbols();
  document.getElementById("search").addEventListener("input", renderSymbols);
  document.getElementById("sort").addEventListener("change", renderSymbols);
  document.getElementById("status").addEventListener("change", renderSymbols);
}

initialize();
</script>
</body>
</html>
'''


def render_report(payload):
    data = json.dumps(payload, indent=2, ensure_ascii=False)
    data = data.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return PAGE.replace("__REPORT_DATA__", data)


def write_report(path, payload):
    Path(path).write_text(render_report(payload), encoding="utf-8")
