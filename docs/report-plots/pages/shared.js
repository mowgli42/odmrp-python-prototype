/* D3 helpers for ODMRP report mockups (LOS-calc_ADS-B layout patterns). */
/* global d3 */

export async function loadSummary() {
  const res = await fetch("../data/summary.json");
  if (!res.ok) throw new Error(`Failed to load summary.json (${res.status})`);
  return res.json();
}

export function tooltip() {
  return d3.select("body").append("div").attr("class", "tooltip");
}

export function sizeOf(el, fallbackH = 300) {
  const w = el.clientWidth || 800;
  const h = el.clientHeight || fallbackH;
  return { w, h, margin: { top: 28, right: 48, bottom: 44, left: 52 } };
}

export function svgRoot(el, w, h) {
  d3.select(el).selectAll("*").remove();
  return d3.select(el).append("svg").attr("viewBox", `0 0 ${w} ${h}`).attr("width", "100%").attr("height", "100%");
}

export function drawBars(el, items, { xLabel, yLabel, color = "#00ff88", title } = {}) {
  const { w, h, margin } = sizeOf(el);
  const svg = svgRoot(el, w, h);
  const iw = w - margin.left - margin.right;
  const ih = h - margin.top - margin.bottom;
  const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
  if (title) {
    svg.append("text").attr("x", margin.left).attr("y", 16).attr("fill", "#a0b0b2").attr("font-size", 13).text(title);
  }
  const x = d3.scaleBand().domain(items.map((d) => d.label)).range([0, iw]).padding(0.25);
  const y = d3.scaleLinear().domain([0, d3.max(items, (d) => d.value) || 1]).nice().range([ih, 0]);
  g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""));
  g.append("g").attr("class", "axis").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
  g.append("g").attr("class", "axis").call(d3.axisLeft(y).ticks(5));
  g.selectAll("rect").data(items).join("rect")
    .attr("x", (d) => x(d.label))
    .attr("y", (d) => y(d.value))
    .attr("width", x.bandwidth())
    .attr("height", (d) => ih - y(d.value))
    .attr("fill", (d) => d.color || color);
  svg.append("text").attr("x", w / 2).attr("y", h - 6).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(xLabel || "");
  svg.append("text").attr("transform", `translate(14,${h / 2}) rotate(-90)`).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(yLabel || "");
}

export function drawMultiLine(el, series, { xLabel, yLabel, title, y2 } = {}) {
  const { w, h, margin } = sizeOf(el, 340);
  const right = y2 ? 56 : margin.right;
  const svg = svgRoot(el, w, h);
  const iw = w - margin.left - right;
  const ih = h - margin.top - margin.bottom;
  const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
  if (title) svg.append("text").attr("x", margin.left).attr("y", 16).attr("fill", "#a0b0b2").attr("font-size", 13).text(title);

  const allX = series.flatMap((s) => s.points.map((p) => p.x));
  const allY = series.flatMap((s) => s.points.map((p) => p.y));
  const x = d3.scaleLinear().domain(d3.extent(allX)).nice().range([0, iw]);
  const y = d3.scaleLinear().domain([0, d3.max(allY) || 1]).nice().range([ih, 0]);
  g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""));
  g.append("g").attr("class", "axis").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8));
  g.append("g").attr("class", "axis").call(d3.axisLeft(y).ticks(6));

  const line = d3.line().x((d) => x(d.x)).y((d) => y(d.y));
  for (const s of series.filter((s) => !s.secondary)) {
    g.append("path").datum(s.points).attr("fill", "none").attr("stroke", s.color).attr("stroke-width", 2).attr("d", line);
    g.selectAll(null).data(s.points).join("circle")
      .attr("cx", (d) => x(d.x)).attr("cy", (d) => y(d.y)).attr("r", 3).attr("fill", s.color);
  }

  if (y2) {
    const sec = series.filter((s) => s.secondary);
    const yR = d3.scaleLinear().domain([0, d3.max(sec.flatMap((s) => s.points.map((p) => p.y))) || 1]).nice().range([ih, 0]);
    g.append("g").attr("class", "axis").attr("transform", `translate(${iw},0)`).call(d3.axisRight(yR).ticks(5));
    const line2 = d3.line().x((d) => x(d.x)).y((d) => yR(d.y));
    for (const s of sec) {
      g.append("path").datum(s.points).attr("fill", "none").attr("stroke", s.color).attr("stroke-width", 2).attr("stroke-dasharray", "4 3").attr("d", line2);
      g.selectAll(null).data(s.points).join("circle")
        .attr("cx", (d) => x(d.x)).attr("cy", (d) => yR(d.y)).attr("r", 3).attr("fill", s.color);
    }
    svg.append("text").attr("x", w - 8).attr("y", 16).attr("text-anchor", "end").attr("fill", "#a0b0b2").attr("font-size", 11).text(y2);
  }

  svg.append("text").attr("x", w / 2).attr("y", h - 6).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(xLabel || "");
  svg.append("text").attr("transform", `translate(14,${h / 2}) rotate(-90)`).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(yLabel || "");
}

export function drawStackedArea(el, keys, rows, colors, { xLabel, yLabel, title } = {}) {
  const { w, h, margin } = sizeOf(el, 320);
  const svg = svgRoot(el, w, h);
  const iw = w - margin.left - margin.right;
  const ih = h - margin.top - margin.bottom;
  const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
  if (title) svg.append("text").attr("x", margin.left).attr("y", 16).attr("fill", "#a0b0b2").attr("font-size", 13).text(title);

  const stack = d3.stack().keys(keys);
  const series = stack(rows);
  const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d.t)).range([0, iw]);
  const y = d3.scaleLinear().domain([0, d3.max(series, (s) => d3.max(s, (d) => d[1])) || 1]).nice().range([ih, 0]);
  g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""));
  g.append("g").attr("class", "axis").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8));
  g.append("g").attr("class", "axis").call(d3.axisLeft(y).ticks(5));
  const area = d3.area().x((d) => x(d.data.t)).y0((d) => y(d[0])).y1((d) => y(d[1]));
  g.selectAll("path").data(series).join("path")
    .attr("fill", (d) => colors[d.key])
    .attr("fill-opacity", 0.75)
    .attr("d", area);
  svg.append("text").attr("x", w / 2).attr("y", h - 6).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(xLabel || "");
  svg.append("text").attr("transform", `translate(14,${h / 2}) rotate(-90)`).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(yLabel || "");
}

export function drawTopology(el, run, { title } = {}) {
  const { w, h, margin } = sizeOf(el, 440);
  const svg = svgRoot(el, w, h);
  if (title) svg.append("text").attr("x", margin.left).attr("y", 18).attr("fill", "#a0b0b2").attr("font-size", 13).text(title);

  const positions = Object.entries(run.positions).map(([id, p]) => ({ id: +id, ...p }));
  const xs = positions.map((p) => p.x);
  const ys = positions.map((p) => p.y);
  const pad = 40;
  const x = d3.scaleLinear().domain([d3.min(xs) - 20, d3.max(xs) + 20]).range([pad, w - pad]);
  const y = d3.scaleLinear().domain([d3.min(ys) - 20, d3.max(ys) + 20]).range([h - pad, pad + 10]);

  const fg = new Set(run.fg_nodes_seen || []);
  const members = new Set(run.member_nodes_seen || []);
  const g = svg.append("g");

  // radio range for selected source 0
  const src = positions.find((p) => p.id === 0);
  if (src) {
    const rPx = Math.abs(x(src.x + (run.radio_range || 130)) - x(src.x));
    g.append("circle")
      .attr("cx", x(src.x)).attr("cy", y(src.y)).attr("r", rPx)
      .attr("fill", "rgba(0,255,136,0.04)").attr("stroke", "#2a3536").attr("stroke-dasharray", "4 4");
  }

  g.selectAll("line.link").data(run.links || []).join("line")
    .attr("class", "link")
    .attr("x1", (d) => x(positions.find((p) => p.id === d[0]).x))
    .attr("y1", (d) => y(positions.find((p) => p.id === d[0]).y))
    .attr("x2", (d) => x(positions.find((p) => p.id === d[1]).x))
    .attr("y2", (d) => y(positions.find((p) => p.id === d[1]).y))
    .attr("stroke", (d) => (fg.has(d[0]) && fg.has(d[1])) || (fg.has(d[0]) && members.has(d[1])) || (members.has(d[0]) && fg.has(d[1])) ? "#f59e0b" : "#3a4546")
    .attr("stroke-width", (d) => (fg.has(d[0]) || fg.has(d[1])) ? 3 : 1.5);

  const nodes = g.selectAll("g.node").data(positions).join("g")
    .attr("class", "node")
    .attr("transform", (d) => `translate(${x(d.x)},${y(d.y)})`);

  nodes.filter((d) => fg.has(d.id)).append("circle")
    .attr("r", 18).attr("fill", "rgba(251,191,36,0.18)").attr("stroke", "#fbbf24").attr("stroke-width", 1.5);

  nodes.filter((d) => members.has(d.id)).append("circle")
    .attr("r", 14).attr("fill", "none").attr("stroke", "#34d399").attr("stroke-width", 2);

  nodes.append("rect")
    .attr("x", (d) => (d.id === 0 ? -9 : -8))
    .attr("y", (d) => (d.id === 0 ? -9 : -8))
    .attr("width", (d) => (d.id === 0 ? 18 : 16))
    .attr("height", (d) => (d.id === 0 ? 18 : 16))
    .attr("rx", (d) => (d.id === 0 ? 2 : 8))
    .attr("fill", (d) => (d.id === 0 ? "#3b82f6" : "#1a2324"))
    .attr("stroke", (d) => (d.id === 0 ? "#60a5fa" : "#a0b0b2"))
    .attr("stroke-width", 1.5);

  nodes.append("text")
    .attr("text-anchor", "middle").attr("dy", "0.35em")
    .attr("fill", "#e0e8e9").attr("font-size", 11).attr("font-weight", 600)
    .text((d) => d.id);

  nodes.append("text")
    .attr("text-anchor", "middle").attr("y", 26)
    .attr("fill", "#a0b0b2").attr("font-size", 10)
    .text((d) => {
      const tags = [];
      if (d.id === 0) tags.push("SRC");
      if (fg.has(d.id)) tags.push("FG");
      if (members.has(d.id)) tags.push("MEM");
      return tags.join("·");
    });
}

export function drawHistogram(el, values, { xLabel, yLabel, title, color = "#00ff88", bins = 12 } = {}) {
  const { w, h, margin } = sizeOf(el, 300);
  const svg = svgRoot(el, w, h);
  const iw = w - margin.left - margin.right;
  const ih = h - margin.top - margin.bottom;
  const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
  if (title) svg.append("text").attr("x", margin.left).attr("y", 16).attr("fill", "#a0b0b2").attr("font-size", 13).text(title);
  if (!values.length) {
    g.append("text").attr("x", iw / 2).attr("y", ih / 2).attr("text-anchor", "middle").attr("fill", "#a0b0b2").text("No latency samples");
    return;
  }
  const x = d3.scaleLinear().domain(d3.extent(values)).nice().range([0, iw]);
  const hist = d3.bin().domain(x.domain()).thresholds(bins)(values);
  const y = d3.scaleLinear().domain([0, d3.max(hist, (d) => d.length) || 1]).nice().range([ih, 0]);
  g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""));
  g.append("g").attr("class", "axis").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8));
  g.append("g").attr("class", "axis").call(d3.axisLeft(y).ticks(5));
  g.selectAll("rect").data(hist).join("rect")
    .attr("x", (d) => x(d.x0) + 1)
    .attr("y", (d) => y(d.length))
    .attr("width", (d) => Math.max(0, x(d.x1) - x(d.x0) - 2))
    .attr("height", (d) => ih - y(d.length))
    .attr("fill", color);
  svg.append("text").attr("x", w / 2).attr("y", h - 6).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(xLabel || "");
  svg.append("text").attr("transform", `translate(14,${h / 2}) rotate(-90)`).attr("text-anchor", "middle").attr("fill", "#a0b0b2").attr("font-size", 11).text(yLabel || "");
}

export function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}
