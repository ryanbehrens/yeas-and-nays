/* The Budget (budget.html) and Your Budget (your-budget.html): where federal money goes and comes from, the debt limit, and a
   build-your-own-budget sandbox. Each part is drawn only when its elements are on the page.
   Data: window.BUDGET (assets/budget-data.js, built by data/build_budget_data.py). Everything reads one "level" (BUDGET.levels.us);
   a state can be added later as BUDGET.levels.<code> with the same shape and a picker that sets LV. */
(function(){
  const B = window.BUDGET; if (!B || !window.d3) return;
  const LV = B.levels.us;
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[c]);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const tip = document.createElement("div"); tip.className = "tooltip"; document.body.appendChild(tip);
  const showTip = (ev, h) => { tip.innerHTML = h; tip.classList.add("on"); tip.style.left = Math.min(ev.clientX + 14, innerWidth - 290) + "px"; tip.style.top = (ev.clientY + 14) + "px"; };
  const hideTip = () => tip.classList.remove("on");
  const sum = a => a.reduce((s, v) => s + (v || 0), 0);

  /* ---------- Explain buttons ---------- */
  document.querySelectorAll(".bexp").forEach(b => b.addEventListener("click", () => {
    const p = document.getElementById(b.getAttribute("aria-controls")), open = b.getAttribute("aria-expanded") !== "true";
    b.setAttribute("aria-expanded", String(open)); p.hidden = !open; b.textContent = open ? "Hide explanation" : "Explain";
  }));

  /* ---------- data access ---------- */
  const F = B.functions, FK = F.map(f => f.key), FL = Object.fromEntries(F.map(f => [f.key, f]));
  const RV = B.revenues, RK = RV.map(r => r.key), RL = Object.fromEntries(RV.map(r => [r.key, r]));
  const HY = LV.years, LAST = HY[HY.length - 1], P = LV.projection, PY = P.years.filter(y => y > LAST);
  const ALL = HY.concat(PY), FIRST = HY[0], END = ALL[ALL.length - 1];
  const pi = y => P.years.indexOf(y);
  const out = (k, y) => y <= LAST ? LV.outlays[k][HY.indexOf(y)] : P.outlays[k][pi(y)];
  const rev = (k, y) => y <= LAST ? LV.revenue[k][HY.indexOf(y)] : P.revenue[k][pi(y)];
  const totOut = y => y <= LAST ? LV.total_outlays[HY.indexOf(y)] : sum(FK.map(k => out(k, y)));
  const totRev = y => y <= LAST ? LV.total_revenue[HY.indexOf(y)] : sum(RK.map(k => rev(k, y)));
  const gdp = y => y <= LAST ? LV.gdp[y] : P.gdp[pi(y)];
  const CPI_BASE = LV.cpi["2025"];
  const has = (u, y) => u === "real" ? LV.cpi[y] != null : u === "pp" ? LV.pop[y] != null : true;
  const projected = y => y > LAST;
  const date = s => new Date(s + "T12:00:00"), fmtD = s => date(s).toLocaleDateString("en-US", {month: "short", day: "numeric", year: "numeric"});
  const DL = LV.debt_limit_now, dlDate = date(DL.date).toLocaleDateString("en-US", {month: "long", day: "numeric", year: "numeric"});

  /* ---------- formatting ---------- */
  const COLOR = {defense:"--def", socsec:"#3f9f75", medicare:"#7ccaa4", health:"#2f9e8f", income:"#5fb3c9", veterans:"#9bbf5a", education:"#d4b13a",
    transport:"#c97a9a", justice:"#b0a08a", intl:"#6f8fa8", environment:"#6fae6f", science:"#d98c6a", community:"#a8946b", agriculture:"#b5c26b",
    govt:"#8a988f", energy:"#9fd0c0", commerce:"#7f9cc9", interest:"--int", offsetting:"#5a6760",
    individual:"#3f9f75", payroll:"#7ccaa4", corporate:"#5fb3c9", customs:"#e0a23a", excise:"#8a988f", estate:"#a8946b", misc:"#5a6760",
    social:"#3f9f75", military:"--def", other:"#8a988f"};
  const col = k => { const c = COLOR[k] || "#8a988f"; return c.startsWith("--") ? css(c) : c; };
  const short = l => l.replace(/\s*\(.*\)$/, "");
  const fmtB = (v, dp) => { // v in billions
    const a = Math.abs(v), s = v < 0 ? "−" : "";
    if (a >= 1000) return `${s}$${(a / 1000).toFixed(dp == null ? 2 : dp)} trillion`;
    return `${s}$${a >= 10 ? Math.round(a).toLocaleString() : a.toFixed(1)} billion`;
  };
  const axB = v => { const a = Math.abs(v), s = v < 0 ? "−" : ""; return a >= 1000 ? `${s}$${+(a / 1000).toFixed(1)}T` : `${s}$${Math.round(a)}B`; };
  const UNITS = {
    usd:  {conv: (v, y) => v, fmt: v => fmtB(v), ax: axB},
    real: {conv: (v, y) => v * CPI_BASE / LV.cpi[y], fmt: v => fmtB(v), ax: axB},
    gdp:  {conv: (v, y) => v / gdp(y) * 100, fmt: v => v.toFixed(Math.abs(v) < 1 ? 2 : 1) + "% of GDP", ax: v => (+v.toFixed(1)) + "%"},
    share:{conv: (v, y, tot) => v / tot * 100, fmt: v => v.toFixed(Math.abs(v) < 1 ? 2 : 1) + "%", ax: v => (+v.toFixed(1)) + "%"},
    pp:   {conv: (v, y) => v * 1e9 / LV.pop[y], fmt: v => (v < 0 ? "−$" : "$") + Math.round(Math.abs(v)).toLocaleString() + " a person", ax: v => (v < 0 ? "−$" : "$") + d3.format("~s")(Math.abs(v)).replace("k", "K")}
  };
  const yrLabel = y => `FY${y}${projected(y) ? " (projected)" : ""}`;
  const fillYears = (sel, from, to, val) => { const ys = ALL.filter(y => y >= from && y <= to);
    sel.innerHTML = ys.map(y => `<option value="${y}"${y === val ? " selected" : ""}>${y}${projected(y) ? " (proj.)" : ""}</option>`).join(""); };
  const segSet = (id, attr, v) => document.querySelectorAll(`#${id} button`).forEach(b => b.setAttribute("aria-pressed", String(b.dataset[attr] === v)));
  const segOn = (id, attr, fn) => $("#" + id).addEventListener("click", e => { const b = e.target.closest(`[data-${attr}]`); if (b){ segSet(id, attr, b.dataset[attr]); fn(b.dataset[attr]); } });
  const tiles = rows => rows.map(([l, v, s, btn, g]) => `<div class="tile${g ? " " + g.cls : ""}"><span class="lab">${l}${btn || ""}</span><span class="val">${v}</span><span class="sub">${s}</span>${g ? `<span class="gline">${g.html}</span>` : ""}</div>`).join("");

  /* ---------- shared chart pieces ---------- */
  function frame(el, opt){
    const Wd = Math.max(300, el.clientWidth || 600), Hh = opt.h || (Wd < 500 ? 220 : 280), M = {l: opt.ml || 52, r: 10, t: 10, b: 22};
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${Wd} ${Hh}`);
    return {svg, Wd, Hh, M};
  }
  function yAxis(f, y, fmtv, n){
    y.ticks(n || 5).forEach(t => { f.svg.append("line").attr("x1", f.M.l).attr("x2", f.Wd - f.M.r).attr("y1", y(t)).attr("y2", y(t)).attr("stroke", css("--line")).attr("stroke-width", t === 0 ? 1.4 : 1);
      f.svg.append("text").attr("x", f.M.l - 6).attr("y", y(t) + 3.5).attr("text-anchor", "end").attr("class", "ax").text(fmtv(t)); });
  }
  function xYears(f, xc, ys){
    const every = Math.ceil(ys.length / (f.Wd < 500 ? 5 : 10));
    ys.forEach((yv, i) => { if (i % every === 0 || i === ys.length - 1) f.svg.append("text").attr("x", xc(yv)).attr("y", f.Hh - 6).attr("text-anchor", "middle").attr("class", "ax").text(yv); });
  }
  function projBand(f, xc, ys, half){ // shade the projected years; half = half the gap between two years
    const p = ys.filter(projected); if (!p.length) return;
    const x0 = p[0] === ys[0] ? f.M.l : xc(p[0]) - half;
    f.svg.append("rect").attr("x", x0).attr("y", f.M.t).attr("width", f.Wd - f.M.r - x0).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", css("--ink")).attr("opacity", .045);
    f.svg.append("text").attr("x", x0 + 5).attr("y", f.M.t + 11).attr("class", "ax").text("CBO projection");
  }
  function hover(f, xc, ys, html){
    f.svg.append("rect").attr("x", f.M.l).attr("y", f.M.t).attr("width", f.Wd - f.M.l - f.M.r).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", "transparent")
      .on("mousemove", ev => { const px = d3.pointer(ev)[0]; const yv = ys.reduce((a, b) => Math.abs(xc(b) - px) < Math.abs(xc(a) - px) ? b : a); showTip(ev, html(yv)); })
      .on("mouseleave", hideTip);
  }

  /* One chart over years, drawn as stacked area, stacked bars or lines.
     o: {ys, keys, V(k, y), mode, ax, tip(y), highlight} */
  function yearChart(el, o){
    const f = frame(el, {}), ys = o.ys, keys = o.keys, bars = o.mode === "bars";
    const band = d3.scaleBand().domain(ys).range([f.M.l, f.Wd - f.M.r]).padding(.18);
    const pt = d3.scalePoint().domain(ys).range([f.M.l + 6, f.Wd - f.M.r - 6]);
    const xc = bars ? (yv => band(yv) + band.bandwidth() / 2) : pt, half = bars ? band.step() / 2 : (ys.length > 1 ? (pt(ys[1]) - pt(ys[0])) / 2 : 0);
    const op = k => o.highlight && o.highlight !== k ? .78 : 1;
    let y;
    if (o.mode === "lines"){
      const lo = Math.min(0, d3.min(keys, k => d3.min(ys, yv => o.V(k, yv)))), hi = d3.max(keys, k => d3.max(ys, yv => o.V(k, yv)));
      y = d3.scaleLinear().domain([lo, hi]).nice().range([f.Hh - f.M.b, f.M.t]);
      yAxis(f, y, o.ax); projBand(f, xc, ys, half);
      const hist = ys.filter(yv => !projected(yv)), proj = ys.filter(yv => yv >= LAST);
      keys.forEach(k => {
        const ln = d3.line().x(yv => xc(yv)).y(yv => y(o.V(k, yv))).curve(d3.curveMonotoneX), w = o.highlight === k ? 3 : 2;
        if (hist.length > 1) f.svg.append("path").attr("d", ln(hist)).attr("fill", "none").attr("stroke", col(k)).attr("stroke-width", w);
        if (proj.length > 1) f.svg.append("path").attr("d", ln(proj)).attr("fill", "none").attr("stroke", col(k)).attr("stroke-width", w).attr("stroke-dasharray", "5 4");
      });
    } else {
      const rows = ys.map(yv => Object.assign({y: yv}, Object.fromEntries(keys.map(k => [k, o.V(k, yv)]))));
      const st = d3.stack().keys(keys).offset(d3.stackOffsetDiverging)(rows);
      const lo = Math.min(0, d3.min(st, s => d3.min(s, d => d[0]))), hi = d3.max(st, s => d3.max(s, d => d[1]));
      y = d3.scaleLinear().domain([lo, hi]).nice().range([f.Hh - f.M.b, f.M.t]);
      yAxis(f, y, o.ax); projBand(f, xc, ys, half);
      if (bars) f.svg.append("g").selectAll("g").data(st).join("g").attr("fill", s => col(s.key)).attr("opacity", s => op(s.key))
        .selectAll("rect").data(s => s).join("rect").attr("x", d => band(d.data.y)).attr("width", band.bandwidth()).attr("y", d => y(d[1])).attr("height", d => Math.max(0, y(d[0]) - y(d[1])))
        .attr("fill-opacity", d => projected(d.data.y) ? .65 : 1);
      else f.svg.append("g").selectAll("path").data(st).join("path").attr("fill", s => col(s.key)).attr("opacity", s => op(s.key) * .92)
        .attr("d", d3.area().x(d => xc(d.data.y)).y0(d => y(d[0])).y1(d => y(d[1])).curve(d3.curveMonotoneX));
    }
    xYears(f, xc, ys);
    hover(f, xc, ys, o.tip);
  }

  /* Parts of a whole: a donut with a legend beside it. items: [{key, label, v, txt}] (zero and negative parts are left out). */
  function donut(el, items, center){
    const pos = items.filter(i => i.v > 0), total = sum(pos.map(i => i.v));
    const Wd = Math.max(300, el.clientWidth || 600), size = Math.min(300, Wd);
    const wrap = d3.select(el).html("").append("div").attr("class", "bdonut");
    const svg = wrap.append("svg").attr("viewBox", `0 0 ${size} ${size}`).style("max-width", size + "px");
    const R = size / 2 - 4, arc = d3.arc().innerRadius(R * .6).outerRadius(R).padAngle(.004), g = svg.append("g").attr("transform", `translate(${size / 2},${size / 2})`);
    g.selectAll("path").data(d3.pie().value(d => d.v).sort(null)(pos)).join("path").attr("d", arc).attr("fill", d => col(d.data.key))
      .on("mousemove", (ev, d) => showTip(ev, `<b>${esc(d.data.label)}</b><br>${d.data.txt}<span class="tsub">${(d.data.v / total * 100).toFixed(1)}% of the total shown</span>`)).on("mouseleave", hideTip);
    g.append("text").attr("text-anchor", "middle").attr("y", -2).attr("class", "dtot").text(center[0]);
    g.append("text").attr("text-anchor", "middle").attr("y", 16).attr("class", "ax").text(center[1]);
    wrap.append("div").attr("class", "bdleg").html(pos.map(i => `<span><i class="sw" style="background:${col(i.key)}"></i><b>${(i.v / total * 100).toFixed(1)}%</b> ${esc(short(i.label))}</span>`).join(""));
  }

  /* Parts of a whole: boxes sized by value (treemap). */
  function treemap(el, items){
    const pos = items.filter(i => i.v > 0), total = sum(pos.map(i => i.v));
    const Wd = Math.max(300, el.clientWidth || 600), Hh = Wd < 500 ? 380 : 400;
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${Wd} ${Hh}`);
    const root = d3.hierarchy({children: pos}).sum(d => d.v || 0).sort((a, b) => b.value - a.value);
    d3.treemap().size([Wd, Hh]).paddingInner(2).round(true)(root);
    const cell = svg.selectAll("g").data(root.leaves()).join("g").attr("transform", d => `translate(${d.x0},${d.y0})`);
    cell.append("rect").attr("width", d => d.x1 - d.x0).attr("height", d => d.y1 - d.y0).attr("rx", 3).attr("fill", d => col(d.data.key))
      .on("mousemove", (ev, d) => showTip(ev, `<b>${esc(d.data.label)}</b><br>${d.data.txt}<span class="tsub">${(d.data.v / total * 100).toFixed(1)}% of the total shown</span>`)).on("mouseleave", hideTip);
    cell.filter(d => d.x1 - d.x0 > 64 && d.y1 - d.y0 > 30).each(function(d){
      const w = d.x1 - d.x0, g = d3.select(this), name = short(d.data.label), maxc = Math.floor(w / 6.6);
      g.append("text").attr("x", 6).attr("y", 16).attr("class", "tml").text(name.length > maxc ? name.slice(0, maxc - 1) + "…" : name);
      g.append("text").attr("x", 6).attr("y", 31).attr("class", "tml v").text(`${(d.data.v / total * 100).toFixed(1)}%`);
    });
  }

  const redraws = [];

  /* ---------- tiles ---------- */
  if ($("#bTiles")){
    const def26 = totRev(LAST) - totOut(LAST), pub26 = P.debt[pi(LAST)], tot26 = LV.debt_total[LAST];
    $("#bTiles").innerHTML = tiles([
      ["Spent in FY" + LAST, fmtB(totOut(LAST)), `${(totOut(LAST) / gdp(LAST) * 100).toFixed(1)}% of GDP`],
      ["Taken in", fmtB(totRev(LAST)), `${(totRev(LAST) / gdp(LAST) * 100).toFixed(1)}% of GDP`],
      [def26 < 0 ? "Deficit" : "Surplus", fmtB(Math.abs(def26)), `${(Math.abs(def26) / totOut(LAST) * 100).toFixed(0)}¢ of every dollar spent was borrowed`],
      ["Debt held by the public", fmtB(pub26), `${(pub26 / gdp(LAST) * 100).toFixed(0)}% of GDP, end of FY${LAST}`],
      ["Total debt", fmtB(tot26), "Includes what it owes its own trust funds"],
      ["Room under the debt limit", fmtB(DL.room_mil / 1000, 0), `of a ${fmtB(DL.limit_mil / 1000, 1)} limit, ${dlDate}`],
    ]);
  }

  /* ---------- where the money goes ---------- */
  if ($("#wBars")){
    const GROUPS = B.groups;
    const W = {unit: "usd", chart: "bars", groups: new Set(Object.keys(GROUPS))};
    fillYears($("#wFrom"), FIRST, END, LAST); fillYears($("#wTo"), FIRST, END, LAST);
    $("#wGroups").innerHTML = Object.entries(GROUPS).map(([g, l]) => `<button type="button" class="fchip" data-g="${g}" aria-pressed="true"><i style="background:${col(g)}"></i>${esc(l)}</button>`).join("");
    $("#wGroups").addEventListener("click", e => { const b = e.target.closest("[data-g]"); if (!b) return; const g = b.dataset.g;
      W.groups.has(g) ? W.groups.delete(g) : W.groups.add(g); b.setAttribute("aria-pressed", String(W.groups.has(g))); drawWhere(); });
    const wRange = () => { let a = +$("#wFrom").value, b = +$("#wTo").value; if (a > b) [a, b] = [b, a]; return [a, b]; };
    $("#wFrom").addEventListener("change", () => drawWhere()); $("#wTo").addEventListener("change", () => drawWhere());
    $("#wChart").addEventListener("change", e => { W.chart = e.target.value; drawWhere(); });
    segOn("wUnit", "u", u => { W.unit = u; drawWhere(); });

    function drawWhere(){
      const [a, b] = wRange(), u = W.unit, ys = ALL.filter(y => y >= a && y <= b && has(u, y)), el = $("#wBars");
      if (!ys.length){ el.innerHTML = `<p class="note">2025 dollars and per person figures run through ${d3.max(Object.keys(LV.pop).map(Number))}. Pick an earlier year.</p>`; $("#wNote").textContent = ""; drawShare(a, b); return; }
      const val = k => {
        if (u === "gdp") return sum(ys.map(y => out(k, y))) / sum(ys.map(gdp)) * 100;
        if (u === "share") return sum(ys.map(y => out(k, y))) / sum(ys.map(totOut)) * 100;
        return sum(ys.map(y => UNITS[u].conv(out(k, y), y)));
      };
      const rows = F.filter(f => W.groups.has(f.group)).map(f => ({f, v: val(f.key), a: out(f.key, ys[0]), b: out(f.key, ys[ys.length - 1])})).sort((p, q) => q.v - p.v);
      const span = ys.length > 1 ? `, FY${ys[0]}–${ys[ys.length - 1]}` : ` in ${yrLabel(ys[0])}`;
      const txt = r => UNITS[u].fmt(r.v) + span;
      if (!rows.length){ el.innerHTML = `<p class="note">Pick at least one group above.</p>`; $("#wNote").textContent = ""; drawShare(a, b); return; }
      if (W.chart === "tree" || W.chart === "donut"){
        const items = rows.map(r => ({key: r.f.key, label: r.f.label, v: r.v, txt: txt(r)}));
        if (W.chart === "tree") treemap(el, items);
        else { const pos = rows.filter(r => r.v > 0), rng = ys.length > 1 ? `FY${ys[0]}–${ys[ys.length - 1]}` : `FY${ys[0]}`;
          donut(el, items, u === "usd" || u === "real" || u === "pp" ? [UNITS[u].ax(sum(pos.map(r => r.v))), rng] : [axB(sum(pos.map(r => sum(ys.map(y => out(r.f.key, y)))))), rng]); }
      } else {
        const narrow = el.clientWidth < 560, lw = narrow ? 130 : 230, bh = 22, Wd = Math.max(300, el.clientWidth || 600), Hh = rows.length * bh + 8;
        const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${Wd} ${Hh}`);
        const lo = Math.min(0, d3.min(rows, r => r.v) || 0), hi = Math.max(0, d3.max(rows, r => r.v) || 1);
        const x = d3.scaleLinear().domain([lo, hi]).range([lw, Wd - 78]);
        rows.forEach((r, i) => {
          const yy = i * bh + 4, g = svg.append("g");
          g.append("text").attr("x", lw - 8).attr("y", yy + 14).attr("text-anchor", "end").attr("class", "lbl").style("font-weight", 500).text(narrow ? short(r.f.label).slice(0, 22) : short(r.f.label));
          g.append("rect").attr("x", Math.min(x(0), x(r.v))).attr("y", yy + 3).attr("width", Math.max(1, Math.abs(x(r.v) - x(0)))).attr("height", bh - 7).attr("rx", 2).attr("fill", col(r.f.key));
          g.append("text").attr("x", Math.max(x(0), x(r.v)) + 5).attr("y", yy + 14).attr("class", "ax").text(UNITS[u].fmt(r.v).replace(" a person", "").replace(" of GDP", ""));
          g.append("rect").attr("x", 0).attr("y", yy).attr("width", Wd).attr("height", bh).attr("fill", "transparent")
            .on("mousemove", ev => showTip(ev, `<b>${esc(r.f.label)}</b><br>${txt(r)}`
              + (ys.length > 1 ? `<span class="tsub">FY${ys[0]}: ${fmtB(r.a)} → FY${ys[ys.length - 1]}: ${fmtB(r.b)} (${r.a > 0 ? ((r.b / r.a - 1) * 100 >= 0 ? "+" : "") + ((r.b / r.a - 1) * 100).toFixed(0) + "%" : "—"})</span>` : "")
              + `<span class="tsub">OMB budget function ${r.f.omb}</span>`)).on("mouseleave", hideTip);
        });
      }
      const spanTxt = ys.length > 1 ? `Fiscal ${ys[0]}–${ys[ys.length - 1]}, added up` : `Fiscal ${ys[0]}`;
      const shown = sum(rows.map(r => sum(ys.map(y => out(r.f.key, y))))), all = sum(ys.map(totOut));
      $("#wNote").textContent = `${spanTxt}. Shown: ${fmtB(shown)} of ${fmtB(all)} total spending.`
        + (ys.some(projected) ? " Years after " + LAST + " are CBO projections." : "")
        + ((u === "real" || u === "pp") && b > ys[ys.length - 1] ? ` 2025 dollars and per person stop at ${ys[ys.length - 1]}.` : "")
        + (W.groups.has("other") ? (W.chart === "bars" ? " Offsetting receipts (money agencies collect and subtract from spending, like royalties from drilling on federal land) count as negative spending."
          : " Offsetting receipts count as negative spending, so they can't be drawn as a slice and are left out of this picture.") : "");
      drawShare(a, b);
    }
    /* Out of every $100: one square per percent of spending, biggest category first, for the years picked above (added up). */
    function drawShare(a, b){
      const el = $("#wShare"), ys = ALL.filter(y => y >= a && y <= b);
      const rows = F.map(f => ({f, v: sum(ys.map(y => out(f.key, y)))})).filter(r => r.v > 0).sort((p, q) => q.v - p.v), tot = sum(rows.map(r => r.v));
      // Hand out the 100 squares by largest remainder, so they add to exactly 100.
      rows.forEach(r => { r.p = r.v / tot * 100; r.n = Math.floor(r.p); });
      let left = 100 - sum(rows.map(r => r.n));
      [...rows].sort((p, q) => (q.p - q.n) - (p.p - p.n)).forEach(r => { if (left > 0){ r.n++; left--; } });
      const cells = rows.flatMap(r => Array(r.n).fill(r)), cs = 24, gap = 3, size = 10 * cs + 9 * gap;
      const wrap = d3.select(el).html("").append("div").attr("class", "bdonut bwaffle");
      const svg = wrap.append("svg").attr("viewBox", `0 0 ${size} ${size}`).style("max-width", "280px").attr("role", "img")
        .attr("aria-label", "Out of every $100: " + rows.slice(0, 6).map(r => `${short(r.f.label)} ${r.p.toFixed(0)} dollars`).join(", "));
      cells.forEach((r, i) => svg.append("rect").attr("x", (i % 10) * (cs + gap)).attr("y", Math.floor(i / 10) * (cs + gap)).attr("width", cs).attr("height", cs).attr("rx", 3)
        .attr("fill", col(r.f.key)).attr("data-k", r.f.key)
        .on("mousemove", ev => showTip(ev, `<b>${esc(r.f.label)}</b><br>$${r.p.toFixed(2)} of every $100<span class="tsub">${fmtB(r.v)}${ys.length > 1 ? ` over FY${ys[0]}–${ys[ys.length - 1]}` : ` in FY${ys[0]}`}</span>`)).on("mouseleave", hideTip));
      const amt = p => "$" + (p < 1 ? p.toFixed(2) : p.toFixed(p < 10 ? 1 : 0));
      wrap.append("div").attr("class", "bdleg").html(rows.map(r => `<span data-k="${r.f.key}"><i class="sw" style="background:${col(r.f.key)}"></i><b>${amt(r.p)}</b> ${esc(short(r.f.label))}</span>`).join(""));
      // Point at a name to light up its squares.
      wrap.selectAll(".bdleg span").on("mouseenter", function(){ const k = this.dataset.k; svg.selectAll("rect").attr("opacity", function(){ return this.dataset.k === k ? 1 : .25; }); })
        .on("mouseleave", () => svg.selectAll("rect").attr("opacity", 1));
      const top3 = rows.slice(0, 3).reduce((t, r) => t + r.p, 0), small = rows.filter(r => r.n === 0);
      $("#sharCap").textContent = `Each square is $1 of every $100 spent${ys.length > 1 ? `, FY${ys[0]}–${ys[ys.length - 1]} added up` : ` in FY${ys[0]}`}. Follows the years picked above.`;
      $("#wShareNote").textContent = `The three biggest, ${rows.slice(0, 3).map(r => short(r.f.label)).join(", ").replace(/, ([^,]*)$/, " and $1")}, take $${top3.toFixed(0)} of every $100.`
        + (small.length ? ` ${small.map(r => short(r.f.label)).join(", ").replace(/, ([^,]*)$/, " and $1")} ${small.length > 1 ? "each get" : "gets"} under 50 cents, too little for a square.` : "")
        + " Shares are of spending before offsetting receipts are subtracted." + (ys.some(projected) ? " Years after " + LAST + " are CBO projections." : "");
    }
    redraws.push(drawWhere);
  }

  /* ---------- spending over time ---------- */
  if ($("#tChart")){
    const GROUPS = B.groups;
    const T = {from: FIRST, to: END, unit: "usd", mode: "area", sel: new Set(FK.filter(k => k !== "offsetting"))};
    fillYears($("#tFrom"), FIRST, END, T.from); fillYears($("#tTo"), FIRST, END, T.to);
    $("#tFrom").addEventListener("change", () => { T.from = +$("#tFrom").value; drawTrend(); });
    $("#tTo").addEventListener("change", () => { T.to = +$("#tTo").value; drawTrend(); });
    $("#tChart2").addEventListener("change", e => { T.mode = e.target.value; drawTrend(); });
    segOn("tUnit", "u", u => { T.unit = u; drawTrend(); });
    const QUICK = [["all", "Everything"], ...Object.entries(GROUPS), ["none", "Clear"]];
    $("#tQuick").innerHTML = QUICK.map(([k, l]) => `<button type="button" class="pbtn sm" data-q="${k}">${esc(l)}</button>`).join("");
    $("#tQuick").addEventListener("click", e => { const b = e.target.closest("[data-q]"); if (!b) return; const q = b.dataset.q;
      T.sel = new Set(q === "all" ? FK.filter(k => k !== "offsetting") : q === "none" ? [] : FK.filter(k => FL[k].group === q)); chips(); drawTrend(); });
    function chips(){ $("#tChips").innerHTML = F.map(f => `<button type="button" class="fchip" data-k="${f.key}" aria-pressed="${T.sel.has(f.key)}"><i style="background:${col(f.key)}"></i>${esc(short(f.label))}</button>`).join(""); }
    $("#tChips").addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; const k = b.dataset.k;
      T.sel.has(k) ? T.sel.delete(k) : T.sel.add(k); b.setAttribute("aria-pressed", String(T.sel.has(k))); drawTrend(); });
    chips();

    function drawTrend(){
      const a = Math.min(T.from, T.to), b = Math.max(T.from, T.to), u = T.unit, el = $("#tChart");
      const ys = ALL.filter(y => y >= a && y <= b && has(u, y)), keys = FK.filter(k => T.sel.has(k));
      if (!keys.length){ el.innerHTML = `<p class="note">Pick at least one category above.</p>`; $("#tNote").textContent = ""; return; }
      if (ys.length < 2){ el.innerHTML = `<p class="note">Pick a range of at least two years${u === "real" || u === "pp" ? " (2025 dollars and per person run through 2025)" : ""}.</p>`; $("#tNote").textContent = ""; return; }
      const V = (k, y) => UNITS[u].conv(out(k, y), y, totOut(y));
      yearChart(el, {ys, keys, V, mode: T.mode, ax: UNITS[u].ax, tip: yv => { const rows = keys.map(k => [k, V(k, yv)]).sort((p, q) => q[1] - p[1]);
        return `<b>${yrLabel(yv)}</b>` + rows.slice(0, 12).map(([k, v]) => `<br><i class="sw" style="background:${col(k)}"></i>${esc(short(FL[k].label))}: ${UNITS[u].fmt(v)}`).join("")
          + (rows.length > 12 ? `<br>…and ${rows.length - 12} more` : "") + (keys.length > 1 && u !== "share" ? `<span class="tsub">Selected total: ${UNITS[u].fmt(sum(rows.map(r => r[1])))}</span>` : "")
          + (u === "share" ? `<span class="tsub">Share of all spending that year</span>` : ""); }});
      const cut = (u === "real" || u === "pp") && b > ys[ys.length - 1];
      $("#tNote").textContent = (cut ? `2025 dollars and per person run through ${ys[ys.length - 1]}; inflation and population for ${LAST} aren't final yet. ` : "")
        + (u === "gdp" ? `GDP for ${LAST} on is CBO's estimate. ` : "")
        + (T.mode === "lines" ? "Lines show each category on its own, so you can compare sizes. Dashed parts are projections. " : "")
        + `Spending jumped in 2020–21 with COVID-19 relief, mostly in income security, health and "commerce" (small business loans).`;
    }
    redraws.push(drawTrend);
  }

  /* ---------- where the money comes from ---------- */
  if ($("#rChart")){
    const RS = {unit: "usd", proj: true, mode: "bars", year: LAST};
    fillYears($("#rYear"), FIRST, END, LAST);
    segOn("rUnit", "u", u => { RS.unit = u; drawRev(); });
    $("#rProj").addEventListener("change", e => { RS.proj = e.target.checked; drawRev(); });
    $("#rChart2").addEventListener("change", e => { RS.mode = e.target.value; $("#rYearWrap").hidden = RS.mode !== "donut"; $("#rProjWrap").hidden = RS.mode === "donut"; drawRev(); });
    $("#rYear").addEventListener("change", e => { RS.year = +e.target.value; drawRev(); });
    function drawRev(){
      const u = RS.unit, ys = RS.proj ? ALL : HY, el = $("#rChart");
      const V = (k, y) => UNITS[u].conv(rev(k, y), y, totRev(y));
      if (RS.mode === "donut"){
        const y = RS.year;
        donut(el, RV.map(r => ({key: r.key, label: r.label, v: V(r.key, y), txt: `${UNITS[u].fmt(V(r.key, y))} in ${yrLabel(y)}`})),
          [u === "usd" ? axB(totRev(y)) : u === "gdp" ? UNITS.gdp.ax(UNITS.gdp.conv(totRev(y), y)) + " of GDP" : "100%", yrLabel(y)]);
        $("#rLeg").innerHTML = "";
      } else {
        yearChart(el, {ys, keys: RK, V, mode: RS.mode, ax: UNITS[u].ax, highlight: "customs",
          tip: yv => `<b>${yrLabel(yv)}</b>` + RK.map(k => `<br><i class="sw" style="background:${col(k)}"></i>${k === "customs" ? "<b>" : ""}${esc(short(RL[k].label))}: ${UNITS[u].fmt(V(k, yv))}${k === "customs" ? "</b>" : ""}`).join("")
            + (u !== "share" ? `<span class="tsub">Total: ${UNITS[u].fmt(UNITS[u].conv(totRev(yv), yv))}</span>` : "")});
        $("#rLeg").innerHTML = RV.map(r => `<span><i class="sw" style="background:${col(r.key)}"></i>${esc(r.label)}</span>`).join("");
      }
      const c = y => rev("customs", y);
      $("#rNote").textContent = `Tariffs brought in ${fmtB(c(2024))} in fiscal 2024, ${fmtB(c(2025))} in 2025 after the tariff increases began, and ${fmtB(c(LAST))} in ${LAST}, `
        + `${(c(LAST) / totRev(LAST) * 100).toFixed(1)}% of all federal revenue. Tariffs are paid by the importing business, which often passes the cost on in prices.`
        + ((RS.mode !== "donut" && RS.proj) || (RS.mode === "donut" && RS.year > LAST) ? " CBO's projection assumes the tariffs in effect when it wrote the outlook stay in place." : "");
    }
    redraws.push(drawRev);
  }
  if ($("#lottery")){
    const LO = B.lottery;
    $("#lottery").innerHTML = `<h3>What about the lottery?</h3>
      <p>Lotteries are run by states, not Washington, so lottery money isn't in the federal budget. In fiscal ${LO.year}, state lotteries in ${LO.states} states sold <b>${fmtB(LO.sales)}</b> in tickets,
      paid <b>${fmtB(LO.prizes)}</b> in prizes and kept <b>${fmtB(LO.net)}</b> for state budgets, up from ${fmtB(LO.net_2008)} in 2008. The federal government's only share is income tax on winnings,
      which is already counted in individual income taxes above. There's no national lottery; you can try one in <a href="your-budget.html">Your Budget</a>.</p>
      <p class="note">Source: <a href="${esc(LO.url)}" rel="noopener">U.S. Census Bureau, state lottery sales and prizes</a>. When states are added here, each state's own lottery will show up in its revenue.</p>`;
  }

  /* ---------- the debt limit ---------- */
  if ($("#lChart")){
    const DLs = LV.debt_limit, KINDS = {raise: "Raised", temporary: "Temporary raise", extend: "Extended", suspend: "Suspended", cut: "Lowered", exempt: "Exemption", origin: "Created"};
    const limPts = DLs.filter(d => d.limit != null && d.date < "2001-01-01").map(d => [date(d.date), d.limit])
      .concat(LV.debt_limit_monthly.map(([d, v]) => [date(d), v > 0 ? v : null]));
    const debtPts = Object.entries(LV.debt_total).map(([y, v]) => [date(+y < 1977 ? `${y}-06-30` : `${y}-09-30`), v]);
    const suspSpans = DLs.filter(d => d.kind === "suspend").map(d => { const s = date(d.date), nx = LV.debt_limit_monthly.find(([m, v]) => date(m) > s && v > 0); return [s, nx ? date(nx[0]) : date(DL.date)]; });
    // The limit in force just before change i. After a suspension it's the level the limit was reset to (from Treasury's monthly series).
    const prevLimit = i => { for (let j = i - 1; j >= 0; j--){ const p = DLs[j];
        if (p.kind === "suspend"){ const r = LV.debt_limit_monthly.find(([m, v]) => v > 0 && date(m) > date(p.date) && date(m) <= date(DLs[i].date)); return r ? r[1] : null; }
        if (p.limit != null) return p.limit; } return null; };
    // Every change in dollars: each law that set a new limit, plus each reset when a suspension ended.
    const steps = DLs.map((d, i) => { const pv = prevLimit(i); return {t: date(d.date), inc: d.limit != null && pv != null ? d.limit - pv : null, d, reset: false}; }).filter(s => s.inc != null && s.inc !== 0);
    LV.debt_limit_monthly.forEach(([m, v], i, A) => { if (i && A[i - 1][1] === 0 && v > 0){ const before = A.slice(0, i).reverse().find(p => p[1] > 0); if (before) steps.push({t: date(m), inc: v - before[1], reset: true}); } });
    steps.sort((a, b) => a.t - b.t);
    const L = {scale: "lin", from: 1980, mode: "line"};
    $("#lFrom").innerHTML = [1917, 1940, 1960, 1980, 2000, 2010].map(y => `<option value="${y}"${y === L.from ? " selected" : ""}>${y}</option>`).join("");
    $("#lFrom").addEventListener("change", e => { L.from = +e.target.value; drawLimit(); });
    $("#lChart2").addEventListener("change", e => { L.mode = e.target.value; $("#lScale").hidden = L.mode === "changes"; drawLimit(); });
    segOn("lScale", "s", s => { L.scale = s; drawLimit(); });
    const since60 = DLs.filter(d => d.date >= "1960"), lastRaise = DLs.filter(d => d.limit != null).slice(-1)[0];
    const biggest = steps.filter(s => !s.reset).reduce((m, s) => s.inc > (m.inc || 0) ? s : m, {});
    $("#lTiles").innerHTML = tiles([
      ["Current limit", fmtB(lastRaise.limit, 1), `Set ${fmtD(lastRaise.date)}`],
      ["Room left", fmtB(DL.room_mil / 1000, 0), `As of ${dlDate}`],
      ["Changes since 1960", since60.length, `${since60.filter(d => d.kind === "suspend").length} suspensions since 2013`],
      ["Biggest increase", fmtB(biggest.inc, 1), esc(String(biggest.d.date).slice(0, 4))],
    ]);

    function drawLimit(){
      const el = $("#lChart"), f = frame(el, {ml: 56}), t0 = date(`${L.from}-01-01`), t1 = date("2027-01-01");
      const x = d3.scaleTime().domain([t0, t1]).range([f.M.l, f.Wd - f.M.r]);
      x.ticks(f.Wd < 500 ? 5 : 9).forEach(t => f.svg.append("text").attr("x", x(t)).attr("y", f.Hh - 6).attr("text-anchor", "middle").attr("class", "ax").text(t.getFullYear()));
      if (L.mode === "changes"){
        const ss = steps.filter(s => s.t >= t0), y = d3.scaleLinear().domain([Math.min(0, d3.min(ss, s => s.inc) || 0), d3.max(ss, s => s.inc) || 1]).nice().range([f.Hh - f.M.b, f.M.t]);
        yAxis(f, y, axB);
        const bw = Math.max(2, Math.min(9, (f.Wd - f.M.l - f.M.r) / Math.max(1, ss.length) * .6));
        f.svg.append("g").selectAll("rect").data(ss).join("rect").attr("x", s => x(s.t) - bw / 2).attr("width", bw).attr("y", s => y(Math.max(0, s.inc))).attr("height", s => Math.max(1, Math.abs(y(s.inc) - y(0))))
          .attr("fill", s => s.reset ? css("--int") : s.inc < 0 ? css("--disputed") : col("customs"))
          .on("mousemove", (ev, s) => showTip(ev, `<b>${s.t.toLocaleDateString("en-US", {month: "short", year: "numeric"})}</b><br>${s.inc > 0 ? "+" : ""}${fmtB(s.inc)}`
            + `<span class="tsub">${s.reset ? "The limit reset to the debt reached while it was suspended." : esc(s.d.why)}</span>`)).on("mouseleave", hideTip);
        $("#lLeg").innerHTML = `<span><i class="sw" style="background:${col("customs")}"></i>Raised by a law</span><span><i class="sw" style="background:${css("--int")}"></i>Reset after a suspension</span><span><i class="sw" style="background:${css("--disputed")}"></i>Lowered</span>`;
        $("#lChartNote").textContent = "Each bar is one change to the limit, in dollars. A suspension has no dollar amount of its own, so the purple bars show how much higher the limit was when each suspension ended.";
        return;
      }
      const lp = limPts.filter(p => p[0] >= t0), prior = limPts.filter(p => p[0] < t0 && p[1] != null).slice(-1);
      if (prior.length) lp.unshift([t0, prior[0][1]]);
      lp.push([date(DL.date), DL.limit_mil / 1000]);
      const dp = debtPts.filter(p => p[0] >= t0);
      const vals = lp.map(p => p[1]).concat(dp.map(p => p[1])).filter(v => v != null && v > 0);
      const y = (L.scale === "log" ? d3.scaleLog().domain([d3.min(vals) * .8, d3.max(vals) * 1.15]) : d3.scaleLinear().domain([0, d3.max(vals) * 1.05]).nice()).range([f.Hh - f.M.b, f.M.t]);
      yAxis(f, y, axB, L.scale === "log" ? 6 : 5);
      suspSpans.filter(([s, e]) => e > t0).forEach(([s, e]) => f.svg.append("rect").attr("x", x(Math.max(s, t0))).attr("width", Math.max(2, x(e) - x(Math.max(s, t0)))).attr("y", f.M.t).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", css("--int")).attr("opacity", .18));
      if (L.mode === "area"){
        const base = y.range()[0];
        f.svg.append("path").attr("d", d3.area().defined(p => p[1] != null).x(p => x(p[0])).y0(base).y1(p => y(p[1])).curve(d3.curveStepAfter)(lp)).attr("fill", col("customs")).attr("opacity", .28);
        f.svg.append("path").attr("d", d3.area().x(p => x(p[0])).y0(base).y1(p => y(p[1])).curve(d3.curveMonotoneX)(dp)).attr("fill", css("--ink-2")).attr("opacity", .3);
      }
      f.svg.append("path").attr("d", d3.line().defined(p => p[1] != null).x(p => x(p[0])).y(p => y(p[1])).curve(d3.curveStepAfter)(lp)).attr("fill", "none").attr("stroke", col("customs")).attr("stroke-width", 2);
      f.svg.append("path").attr("d", d3.line().x(p => x(p[0])).y(p => y(p[1])).curve(d3.curveMonotoneX)(dp)).attr("fill", "none").attr("stroke", css("--ink-2")).attr("stroke-width", 1.6).attr("stroke-dasharray", L.mode === "area" ? null : "4 3");
      if (L.mode === "line") f.svg.append("g").selectAll("circle").data(DLs.filter(d => d.limit != null && date(d.date) >= t0)).join("circle").attr("cx", d => x(date(d.date))).attr("cy", d => y(d.limit)).attr("r", 2.4).attr("fill", col("customs"));
      f.svg.append("rect").attr("x", f.M.l).attr("y", f.M.t).attr("width", f.Wd - f.M.l - f.M.r).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", "transparent")
        .on("mousemove", ev => { const t = x.invert(d3.pointer(ev)[0]), ch = DLs.filter(d => date(d.date) <= t).slice(-1)[0], susp = suspSpans.find(([s, e]) => t >= s && t < e);
          const lim = limPts.filter(p => p[0] <= t).slice(-1)[0], debt = debtPts.filter(p => p[0] <= t).slice(-1)[0];
          showTip(ev, `<b>${t.getFullYear()}</b><br>Limit: ${susp ? "suspended" : lim && lim[1] != null ? fmtB(lim[1]) : "—"}<br>Total debt (fiscal ${debt ? debt[0].getFullYear() : "—"}): ${debt ? fmtB(debt[1]) : "—"}`
            + (ch ? `<span class="tsub">Last change, ${fmtD(ch.date)}: ${esc(ch.why)}</span>` : "")); }).on("mouseleave", hideTip);
      $("#lLeg").innerHTML = `<span><i class="sw" style="background:${col("customs")}"></i>Debt limit</span><span><i class="sw" style="background:${css("--ink-2")}"></i>Total debt, end of each fiscal year</span><span><i class="sw" style="background:${css("--int")};opacity:.5"></i>Suspended</span>`;
      $("#lChartNote").textContent = "Shaded spans: the limit was suspended, so there was no dollar cap. When a suspension ends, the limit resets to the debt reached by then.";
    }
    redraws.push(drawLimit);

    /* the list, grouped by decade; the newest decade starts open */
    const decOf = d => d.date.slice(0, 3) + "0";
    const LS = {kinds: new Set(Object.keys(KINDS)), q: "", open: new Set([decOf(DLs[DLs.length - 1])])};
    $("#lKinds").innerHTML = Object.entries(KINDS).map(([k, l]) => `<button type="button" class="fchip" data-k="${k}" aria-pressed="true">${l} <span class="m">${DLs.filter(d => d.kind === k).length}</span></button>`).join("");
    $("#lKinds").addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; const k = b.dataset.k; LS.kinds.has(k) ? LS.kinds.delete(k) : LS.kinds.add(k); b.setAttribute("aria-pressed", String(LS.kinds.has(k))); drawList(); });
    $("#lFind").addEventListener("input", e => { LS.q = e.target.value.trim().toLowerCase(); drawList(); });
    $("#lList").addEventListener("toggle", e => { const d = e.target; if (!d.dataset || !d.dataset.dec || LS.q) return; d.open ? LS.open.add(d.dataset.dec) : LS.open.delete(d.dataset.dec); }, true);
    $("#lOpenAll").addEventListener("click", () => { document.querySelectorAll("#lList details").forEach(d => { d.open = true; LS.open.add(d.dataset.dec); }); });
    $("#lCloseAll").addEventListener("click", () => { document.querySelectorAll("#lList details").forEach(d => { d.open = false; }); LS.open.clear(); });
    function drawList(){
      const rows = DLs.map((d, i) => ({d, prev: prevLimit(i)})).filter(({d}) => LS.kinds.has(d.kind) && (!LS.q || (d.why + " " + d.law + " " + d.date).toLowerCase().includes(LS.q))).reverse();
      const decs = d3.groups(rows, r => decOf(r.d));
      $("#lList").innerHTML = decs.map(([dec, rs]) => {
        const lims = rs.map(r => r.d.limit).filter(v => v != null), raises = rs.filter(r => r.d.limit != null && r.prev != null && r.d.limit > r.prev).length;
        const sub = `${rs.length} change${rs.length === 1 ? "" : "s"}` + (raises ? ` · ${raises} increase${raises === 1 ? "" : "s"}` : "") + (rs.some(r => r.d.kind === "suspend") ? " · suspended" : "")
          + (lims.length ? ` · up to ${fmtB(d3.max(lims), d3.max(lims) >= 1000 ? 1 : 0)}` : "");
        return `<details class="ldec" data-dec="${dec}"${LS.q || LS.open.has(dec) ? " open" : ""}><summary><b>${dec}s</b><span>${sub}</span></summary><div class="list">` + rs.map(({d, prev}) => {
          const amt = d.limit == null ? (d.kind === "suspend" ? "No dollar limit" : "") : fmtB(d.limit, d.limit >= 1000 ? 2 : 0);
          const delta = d.limit != null && prev != null && d.limit !== prev ? `<span class="m">${d.limit > prev ? "+" : "−"}${fmtB(Math.abs(d.limit - prev))}</span>` : "";
          return `<div class="lrow"><span class="ld">${fmtD(d.date)}</span><span class="lk k-${d.kind}">${KINDS[d.kind] || d.kind}</span><span class="la">${amt}${delta}</span><div class="lw">${esc(d.why)}<span class="m">${esc(d.law)}</span></div></div>`;
        }).join("") + `</div></details>`;
      }).join("") || `<p class="note">Nothing matches.</p>`;
      $("#lCount").textContent = `${rows.length} of ${DLs.length} changes in ${decs.length} decade${decs.length === 1 ? "" : "s"}. Tap a decade to open or close it. Before 1990 Congress often set "temporary" limits on top of a permanent one; each temporary step is listed.`;
    }
    drawList();
  }

  /* ---------- your budget ---------- */
  if ($("#sandbox")){
    const SF = F.filter(f => f.key !== "interest" && f.key !== "offsetting"), Y0 = LAST, SY = PY; // plan years
    const base = (k, y) => P.outlays[k][pi(y)], baseR = (k, y) => P.revenue[k][pi(y)];
    const baseDef = y => sum(RK.map(k => baseR(k, y))) - sum(FK.map(k => base(k, y)));
    const lotteryAmt = y => P.lottery.net * P.gdp[pi(y)] / P.lottery.gdp_base;
    const TO = B.taxopts || [];
    const blank = () => ({spend: Object.fromEntries(SF.map(f => [f.key, {on: true, pct: 0}])), rev: Object.fromEntries(RK.map(k => [k, 0])), rich: Object.fromEntries(TO.map(o => [o.key, 0])), lottery: false, lotSize: 100, custom: [], tax: 0});
    // A tax-rate lever's revenue in year y for v points: CBO's 10-year estimate per point, spread in line with the tax it changes.
    const baseSum = k => sum(SY.map(y => baseR(k, y)));
    const richAmt = (o, v, y) => v * o.ten_year / o.scored * baseR(o.base, y) / baseSum(o.base);
    const fromParty = p => { const s = blank(), pt = B.parties[p]; Object.entries(pt.spend).forEach(([k, v]) => { if (s.spend[k]) s.spend[k].pct = v; }); Object.entries(pt.rev).forEach(([k, v]) => s.rev[k] = v); return s; };
    const KEY = "yn-budget-plan-v1";
    let S, preset = "base", chartMode = "lines";
    try { const saved = JSON.parse(localStorage.getItem(KEY) || "null"); if (saved && saved.plan && saved.plan.spend){ S = Object.assign(blank(), saved.plan); S.rich = Object.assign(blank().rich, saved.plan.rich || {}); SF.forEach(f => { if (!S.spend[f.key]) S.spend[f.key] = {on: true, pct: 0}; }); preset = saved.preset || "edited"; } } catch (e) {}
    if (!S) S = blank();
    const save = () => { try { localStorage.setItem(KEY, JSON.stringify({plan: S, preset})); } catch (e) {} };

    function run(plan, extra){
      const g0 = P.gdp[pi(Y0)];
      let gap = 0; const r = {years: [Y0], debt: [P.debt[pi(Y0)]], ratio: [P.debt[pi(Y0)] / g0 * 100], def: [baseDef(Y0)], interest: [base("interest", Y0)],
        cuts: [], more: [], taxUp: [], taxDown: [], saved: [], taxcut: [], pool: [], custom: []};
      SY.forEach(y => {
        // Each change against current law, in billions: + saves money, − costs money.
        let cuts = 0, more = 0, taxUp = 0, taxDown = 0;
        SF.forEach(f => { const s = plan.spend[f.key], b = base(f.key, y);
          if (!s.on) cuts += b; else { const d = b * s.pct / 100; d < 0 ? cuts -= d : more += d; } });
        const custom = sum(plan.custom.filter(c => c.on).map(c => c.amt * P.gdp[pi(y)] / g0)); more += custom;
        RK.forEach(k => { const d = baseR(k, y) * plan.rev[k] / 100; d > 0 ? taxUp += d : taxDown -= d; });
        TO.forEach(o => { const d = richAmt(o, plan.rich[o.key] || 0, y); d > 0 ? taxUp += d : taxDown -= d; });
        if (plan.lottery) taxUp += lotteryAmt(y) * (plan.lotSize || 100) / 100;
        const net = cuts - more + taxUp - taxDown, taxcut = Math.max(0, net) * plan.tax / 100, saved = net - taxcut + (extra || 0) * P.gdp[pi(y)] / P.gdp[pi(SY[0])];
        const xi = Math.max(-base("interest", y), P.rate[pi(y)] / 100 * gap);
        gap += -saved + xi;
        const debt = P.debt[pi(y)] + gap;
        r.years.push(y); r.debt.push(debt); r.ratio.push(debt / P.gdp[pi(y)] * 100); r.def.push(baseDef(y) + saved - xi); r.interest.push(base("interest", y) + xi);
        r.cuts.push(cuts); r.more.push(more); r.taxUp.push(taxUp); r.taxDown.push(taxDown + taxcut); r.saved.push(saved); r.taxcut.push(taxcut);
        r.pool.push(sum(SF.filter(f => !plan.spend[f.key].on).map(f => base(f.key, y)))); r.custom.push(custom);
      });
      return r;
    }
    const BASE = run(blank()), PARTY = {R: run(fromParty("R")), D: run(fromParty("D"))};
    let CUR = BASE;

    const pctTxt = v => (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v) + "%";
    // The "i" button on each slider and the note it opens.
    const ib = (id, name) => `<button type="button" class="sinfo" data-info="${id}" aria-expanded="false" aria-controls="si-${id}" aria-label="What ${esc(name)} means">i</button>`;
    // A reset button per slider: puts just that one back to current law. Shown only once the slider has moved.
    const rb = (kind, key, name) => `<button type="button" class="sreset" data-reset="${kind}:${key}" aria-label="Put ${esc(name)} back to current law" title="Back to current law" hidden>↺ Reset</button>`;
    const ipanel = (id, html) => `<div class="sinfotxt" id="si-${id}" hidden>${html}</div>`;
    const totOut = sum(FK.map(k => base(k, SY[0]))), totRev = sum(RK.map(k => baseR(k, SY[0])));
    const shr = (v, t) => { const p = v / t * 100; return p < 1 ? "under 1%" : Math.round(p) + "%"; };
    // "Set by law": CBO's baseline counts Social Security, Medicare, Medicaid and the other mandatory programs as spending that
    // runs automatically under existing law; everything in the discretionary lines is set each year in spending bills. Each
    // category follows the CBO line it's projected with (its "cbo" field), which is where most of its money sits.
    const byLaw = f => !["defense", "nondefense"].includes(f.cbo);
    const lawTag = f => byLaw(f) ? `<span class="lawtag by" title="Mostly set by existing law: it runs automatically unless Congress changes the law">§ By law</span>`
      : `<span class="lawtag yr" title="Mostly set each year by Congress in spending bills">↻ Yearly</span>`;
    const lawTagTax = `<span class="lawtag by" title="Set by existing law: the tax code and tariff schedules stay in place unless changed">§ By law</span>`;
    // The current-law line on a slider: the value 0, placed where the thumb's centre sits.
    const rng = (min, max, attrs) => { const p = (0 - min) / (max - min);
      return `<div class="srange"><input type="range" min="${min}" max="${max}" ${attrs}><i class="lawmark" style="left:calc(8px + ${p.toFixed(4)} * (100% - 16px))" title="Current law"></i></div>`; };
    function spendInfo(f){
      const b = base(f.key, SY[0]), pays = (B.pays || {})[f.key], cut = (B.cut || {})[f.key];
      return (pays ? `<p><b>What it pays for:</b> ${esc(pays)}.</p>` : "")
        + `<p><b>Under current law:</b> ${fmtB(b)} in FY${SY[0]}, ${shr(b, totOut)} of all federal spending.</p>`
        + `<p><b>Set by:</b> ${byLaw(f) ? "mostly existing law. The money goes out automatically to everyone who qualifies, so cutting it means Congress passing a new law." : "mostly Congress each year, in spending bills. Cutting it means approving less in next year's bills."}</p>`
        + (cut ? `<p><b>If you cut it:</b> ${esc(cut)} Unchecking it ends all federal money for it.</p>` : "")
        + `<p><b>If you raise it:</b> more money for the same things.</p>`;
    }
    function revInfo(r){
      const b = baseR(r.key, SY[0]), [what, up, down] = (B.rev_info || {})[r.key] || ["", "", ""];
      return (what ? `<p><b>What it is:</b> ${esc(what)}</p>` : "") + `<p><b>Under current law:</b> ${fmtB(b)} in FY${SY[0]}, ${shr(b, totRev)} of all federal revenue.</p>`
        + (up ? `<p><b>If you raise it:</b> ${esc(up)}</p>` : "") + (down ? `<p><b>If you lower it:</b> ${esc(down)}</p>` : "")
        + `<p class="m">This slider changes the dollars, not a tax rate: +10% means 10% more money from this source.</p>`;
    }
    function buildControls(){
      $("#sSpend").innerHTML = SF.map(f => { const s = S.spend[f.key]; return `<div class="srow${s.on ? "" : " off"}" data-k="${f.key}">
        <div class="shead"><label class="sname"><input type="checkbox" ${s.on ? "checked" : ""} data-on="${f.key}"><i class="sw" style="background:${col(f.key)}"></i><span>${esc(short(f.label))}</span></label>${lawTag(f)}${rb("s", f.key, short(f.label))}${ib(f.key, short(f.label))}</div>
        ${rng(-100, 100, `step="1" value="${s.pct}" data-pct="${f.key}" aria-label="${esc(short(f.label))}: percent change" ${s.on ? "" : "disabled"}`)}
        <span class="sval" id="sv-${f.key}"></span>${ipanel(f.key, spendInfo(f))}</div>`; }).join("");
      $("#sRev").innerHTML = RV.map(r => `<div class="srow" data-r="${r.key}"><div class="shead"><label class="sname"><i class="sw" style="background:${col(r.key)}"></i><span>${esc(short(r.label))}</span></label>${lawTagTax}${rb("r", r.key, short(r.label))}${ib("r-" + r.key, short(r.label))}</div>
        ${rng(-100, r.key === "customs" ? 200 : 100, `step="1" value="${S.rev[r.key]}" data-rev="${r.key}" aria-label="${esc(short(r.label))}: percent change"`)}
        <span class="sval" id="rv-${r.key}"></span>${ipanel("r-" + r.key, revInfo(r))}</div>`).join("");
      $("#sRich").innerHTML = TO.map(o => `<div class="srow rich" data-o="${o.key}"><div class="shead"><label class="sname" for="ro-${o.key}"><span>${esc(o.label)}</span></label>${lawTagTax}${rb("o", o.key, o.label)}${ib("o-" + o.key, o.label)}</div>
        ${rng(o.min, o.max, `id="ro-${o.key}" step="1" value="${S.rich[o.key] || 0}" data-rich="${o.key}" aria-label="${esc(o.label)}: change in percentage points"`)}
        <span class="sval" id="ov-${o.key}"></span><p class="cap">${esc(o.about)} <a href="${esc(o.url)}" rel="noopener">CBO estimate</a>: ${fmtB(o.ten_year / o.scored)} over ten years for each point.</p>${ipanel("o-" + o.key, `<p><b>Who pays:</b> ${esc(o.who)}.</p><p><b>What a change does:</b> ${esc(o.up || "")}</p>`)}</div>`).join("");
      if (TO.some(o => S.rich[o.key])) $("#sRichBox").open = true;
      $("#sLottery").checked = !!S.lottery;
      $("#sLotSize").value = S.lotSize || 100;
      $("#sLotAmt").textContent = `100% is a lottery that keeps as much after prizes as all ${B.lottery.states} state lotteries kept together in ${B.lottery.year} (${fmtB(B.lottery.net)}), growing with the economy. Slide to make it smaller or bigger.`;
      drawCustom();
    }
    function drawCustom(){
      $("#sCustom").innerHTML = S.custom.map((c, i) => `<div class="srow custom"><label class="sname"><input type="checkbox" ${c.on ? "checked" : ""} data-con="${i}"><span>${esc(c.name)}</span></label>
        <span class="sval">${fmtB(c.amt)}/yr</span><button type="button" class="pbtn sm" data-del="${i}" aria-label="Remove ${esc(c.name)}">Remove</button></div>`).join("")
        || `<p class="note">None yet.</p>`;
    }
    const pts = v => (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v) + (Math.abs(v) === 1 ? " point" : " points");
    const chg = d => Math.abs(d) < 0.05 ? `<span class="m">no change</span>` : d > 0 ? `<span class="sv-save">saves ${axB(d)}</span>` : `<span class="sv-cost">costs ${axB(-d)}</span>`;
    function labels(){
      const y1 = SY[0];
      SF.forEach(f => { const s = S.spend[f.key], b = base(f.key, y1);
        $("#sv-" + f.key).innerHTML = s.on ? `<b>${pctTxt(s.pct)}</b>${s.pct ? chg(-b * s.pct / 100) : `<span class="m">${axB(b)}</span>`}` : `<b>Off</b>${chg(b)}`;
        const row = document.querySelector(`.srow[data-k="${f.key}"]`); row.classList.toggle("off", !s.on); row.querySelector("input[type=range]").disabled = !s.on;
        row.querySelector(".sreset").hidden = s.on && !s.pct; });
      RK.forEach(k => { const b = baseR(k, y1); document.querySelector(`.srow[data-r="${k}"] .sreset`).hidden = !S.rev[k]; $("#rv-" + k).innerHTML = `<b>${pctTxt(S.rev[k])}</b>${S.rev[k] ? chg(b * S.rev[k] / 100) : `<span class="m">${axB(b)}</span>`}`; });
      let richTot = 0;
      TO.forEach(o => { const v = S.rich[o.key] || 0, d = richAmt(o, v, y1); richTot += d; document.querySelector(`.srow[data-o="${o.key}"] .sreset`).hidden = !v; $("#ov-" + o.key).innerHTML = `<b>${pts(v)}</b>${chg(d)}`; });
      $("#sLotRow").hidden = !S.lottery;
      $("#sLotVal").innerHTML = `<b>${S.lotSize || 100}%</b>${chg(lotteryAmt(y1) * (S.lotSize || 100) / 100)}`;
      $("#sRichSum").textContent = Math.abs(richTot) < 0.05 ? "" : richTot > 0 ? `brings in ${axB(richTot)} in FY${y1}` : `costs ${axB(-richTot)} in FY${y1}`;
    }
    function markEdited(){ preset = "edited"; segSet("sPreset", "p", "__"); $("#sParty").hidden = true; }

    $("#sSpend").addEventListener("input", e => { const t = e.target;
      if (t.dataset.pct){ S.spend[t.dataset.pct].pct = +t.value; } else if (t.dataset.on){ S.spend[t.dataset.on].on = t.checked; } else return;
      markEdited(); update(); });
    $("#sRich").addEventListener("input", e => { const t = e.target; if (!t.dataset.rich) return; S.rich[t.dataset.rich] = +t.value; markEdited(); update(); });
    $("#sRev").addEventListener("input", e => { const t = e.target; if (!t.dataset.rev) return; S.rev[t.dataset.rev] = +t.value; markEdited(); update(); });
    $("#sLottery").addEventListener("change", e => { S.lottery = e.target.checked; markEdited(); update(); });
    $("#sLotSize").addEventListener("input", e => { S.lotSize = +e.target.value; markEdited(); update(); });
    $("#sCustom").addEventListener("click", e => { const d = e.target.closest("[data-del]"); if (d){ S.custom.splice(+d.dataset.del, 1); drawCustom(); markEdited(); update(); } });
    $("#sCustom").addEventListener("change", e => { const t = e.target; if (t.dataset.con == null) return; S.custom[+t.dataset.con].on = t.checked; markEdited(); update(); });
    $("#sAddForm").addEventListener("submit", e => { e.preventDefault(); const n = $("#sAddName").value.trim(), a = +$("#sAddAmt").value;
      if (!n || !(a > 0)) return; S.custom.push({name: n.slice(0, 60), amt: Math.min(a, 3000), on: true}); $("#sAddName").value = ""; $("#sAddAmt").value = ""; drawCustom(); markEdited(); update(); });
    $("#sPool").innerHTML = `<h3>Your savings</h3><p id="sSavHead"></p>
      <label class="stax" id="sSplit"><span id="sSplitTxt"></span>
      <input type="range" id="sTax" min="0" max="100" step="5" value="${S.tax}" aria-label="Share of your savings returned as a tax cut for everyone"></label>
      <p class="note">Savings pay down the debt automatically. Slide right to send part back as a tax cut for everyone instead.</p>`;
    const LAWKEY = "yn-budget-law", setLaw = on => { $("#sandbox").classList.toggle("law-on", on); $("#sLaw").checked = on; $("#sLawLeg").hidden = !on; try { localStorage.setItem(LAWKEY, on ? "1" : "0"); } catch (e) {} };
    let lawOn = false; try { lawOn = localStorage.getItem(LAWKEY) === "1"; } catch (e) {}
    setLaw(lawOn);
    $("#sLaw").addEventListener("change", e => setLaw(e.target.checked));
    $("#sandbox").addEventListener("click", e => { const b = e.target.closest(".sreset"); if (!b) return; e.preventDefault();
      const [kind, key] = b.dataset.reset.split(":"), row = b.closest(".srow"), range = row.querySelector("input[type=range]");
      if (kind === "s"){ S.spend[key] = {on: true, pct: 0}; row.querySelector("input[type=checkbox]").checked = true; }
      else if (kind === "r") S.rev[key] = 0; else if (kind === "o") S.rich[key] = 0; else return;
      range.value = 0; markEdited(); update(); });
    $("#sandbox").addEventListener("click", e => { const b = e.target.closest(".sinfo"); if (!b) return; e.preventDefault();
      const p = document.getElementById("si-" + b.dataset.info), open = p.hidden; p.hidden = !open; b.setAttribute("aria-expanded", String(open));
      if (open && b.closest(".tile") && p.scrollIntoView) p.scrollIntoView({block: "nearest", behavior: "smooth"}); });
    $("#sTax").addEventListener("input", e => { S.tax = +e.target.value; markEdited(); update(); });
    $("#sGoalOn").addEventListener("change", e => { GOAL.on = e.target.checked;
      // A first goal to start from: debt no bigger a share of the economy than it is today.
      if (GOAL.on && !Object.keys(GM).some(k => GOAL[k] != null && GOAL[k] !== "")) GOAL.ratio = Math.round(BASE.ratio[0]);
      gsave(); goalUI(); update(); });
    $("#sGoals").addEventListener("input", e => {
      const i = e.target.closest("[data-goal]"), r = e.target.closest("[data-goalr]");
      if (i){ const k = i.dataset.goal; GOAL[k] = i.value === "" || !isFinite(+i.value) ? null : +i.value;
        const rr = $(`[data-goalr="${k}"]`); if (GOAL[k] != null) rr.value = GOAL[k]; rr.closest(".sgoal").classList.toggle("gunset", GOAL[k] == null); }
      else if (r){ const k = r.dataset.goalr; GOAL[k] = +r.value; $(`[data-goal="${k}"]`).value = r.value; r.closest(".sgoal").classList.remove("gunset"); }
      else return;
      gsave(); update(); });
    $("#sGoals").addEventListener("click", e => { const b = e.target.closest("[data-gq]"); if (!b) return;
      const q = b.dataset.gq;
      if (q === "clear") Object.keys(GM).forEach(k => GOAL[k] = null);
      else if (q === "stop") GOAL.ratio = Math.round(BASE.ratio[0]);
      else if (q === "half") GOAL.def = Math.round(GM.def.v(BASE) / 2 * 10) / 10;
      else if (q === "bal") GOAL.def = 0;
      gsave(); goalUI(); update(); });
    $("#sReset").addEventListener("click", () => { S = blank(); preset = "base"; segSet("sPreset", "p", "base"); $("#sParty").hidden = true; buildControls(); update(); });
    segOn("sPreset", "p", p => { preset = p; S = p === "base" ? blank() : fromParty(p); buildControls(); party(); update(); });
    $("#sCompare").addEventListener("change", () => update());
    $("#sChart").addEventListener("change", e => { chartMode = e.target.value; charts(); });

    function party(){
      const el = $("#sParty");
      if (preset !== "R" && preset !== "D"){ el.hidden = true; return; }
      const pt = B.parties[preset], url = B.party_url[preset];
      el.hidden = false; el.className = "card bparty p-" + preset;
      el.innerHTML = `<h3>${esc(pt.name)}</h3><p>${esc(pt.summary)}</p><ul>${pt.why.map(([lever, why]) => `<li><b>${esc(lever)}</b>: ${esc(why)}</li>`).join("")}</ul>
        <p class="note">Quotes from the <a href="${esc(url)}" rel="noopener">2024 ${esc(pt.short)} platform</a>. The percentage sizes are this site's illustration of each platform's direction, not an official party budget. Change anything to make it your own.</p>`;
    }

    function sandboxChart(el, leg, key, opt){
      const series = [{n: "Current law (CBO)", r: BASE, c: css("--muted"), dash: "5 4"}];
      if ($("#sCompare").checked){ series.push({n: "Typical Republican", r: PARTY.R, c: css("--rep")}, {n: "Typical Democratic", r: PARTY.D, c: css("--dem")}); }
      series.push({n: "Your plan", r: CUR, c: css("--accent"), w: 3});
      const f = frame(el, {h: opt.h || 200, ml: 50}), ys = BASE.years, bars = chartMode === "bars";
      const all = series.flatMap(s => s.r[key]);
      const y = d3.scaleLinear().domain([Math.min(opt.zero || bars ? 0 : Infinity, d3.min(all)), Math.max(opt.zero ? 0 : -Infinity, d3.max(all))]).nice().range([f.Hh - f.M.b, f.M.t]);
      yAxis(f, y, opt.ax, 4);
      let xc;
      if (bars){
        const band = d3.scaleBand().domain(ys).range([f.M.l, f.Wd - f.M.r]).padding(.2), inner = d3.scaleBand().domain(series.map(s => s.n)).range([0, band.bandwidth()]).padding(.08);
        xc = yv => band(yv) + band.bandwidth() / 2;
        series.forEach(s => f.svg.append("g").selectAll("rect").data(ys).join("rect").attr("x", yv => band(yv) + inner(s.n)).attr("width", inner.bandwidth())
          .attr("y", (yv, i) => y(Math.max(0, s.r[key][i]))).attr("height", (yv, i) => Math.max(1, Math.abs(y(s.r[key][i]) - y(0)))).attr("fill", s.c).attr("opacity", s.dash ? .55 : 1));
      } else {
        const pt = d3.scalePoint().domain(ys).range([f.M.l + 6, f.Wd - f.M.r - 6]); xc = pt;
        series.forEach(s => f.svg.append("path").attr("d", d3.line().x((_, i) => pt(ys[i])).y(v => y(v)).curve(d3.curveMonotoneX)(s.r[key]))
          .attr("fill", "none").attr("stroke", s.c).attr("stroke-width", s.w || 2).attr("stroke-dasharray", s.dash || null));
      }
      xYears(f, xc, ys);
      hover(f, xc, ys, yv => `<b>FY${yv}</b>` + series.map(s => `<br><i class="sw" style="background:${s.c}"></i>${s.n}: ${opt.fmt(s.r[key][ys.indexOf(yv)])}`).join(""));
      $(leg).innerHTML = series.map(s => `<span><i class="sw" style="background:${s.c}"></i>${s.n}</span>`).join("");
    }
    function charts(){
      sandboxChart($("#sDebt"), "#sLeg1", "debt", {ax: axB, fmt: v => fmtB(v)});
      sandboxChart($("#sRatio"), "#sLeg2", "ratio", {ax: v => v + "%", fmt: v => v.toFixed(1) + "% of GDP"});
      sandboxChart($("#sDef"), "#sLeg3", "def", {ax: axB, fmt: v => (v < 0 ? "Deficit " : "Surplus ") + fmtB(Math.abs(v)), zero: true});
    }

    function update(){
      CUR = run(S); labels(); save();
      const n = CUR.years.length - 1, y1 = SY[0], yN = SY[SY.length - 1];
      // Your savings: drawn once (so the slider isn't replaced while it's being dragged), then its numbers are filled in.
      const net1 = CUR.saved[0] + CUR.taxcut[0], netT = sum(CUR.saved) + sum(CUR.taxcut);
      $("#sSavHead").innerHTML = net1 >= 0.05 ? `Your changes save <b class="sv-save">${fmtB(net1)}</b> in FY${y1} and ${fmtB(netT)} over ten years.`
        : net1 <= -0.05 ? `Your changes cost <b class="sv-cost">${fmtB(-net1)}</b> more than they save in FY${y1}. That's borrowed, so it adds to the debt.`
        : `No changes yet. Anything you save will show up here.`;
      $("#sSplit").hidden = !(net1 >= 0.05);
      $("#sSplitTxt").innerHTML = `<b>${100 - S.tax}%</b> pays down debt${S.tax < 100 ? ` (${fmtB(CUR.saved[0])})` : ""} · <b>${S.tax}%</b> back as a tax cut for everyone${S.tax > 0 ? ` (${fmtB(CUR.taxcut[0])})` : ""}`;
      if (+$("#sTax").value !== S.tax) $("#sTax").value = S.tax;
      // The ledger: what each kind of change does, in dollars.
      const T = k => sum(CUR[k]), line = (lab, a1, aT, sign) => `<div class="lgrow"><span>${lab}</span><b class="${a1 < 0.05 ? "m" : sign > 0 ? "sv-save" : "sv-cost"}">${a1 < 0.05 ? "—" : (sign > 0 ? "+" : "−") + axB(a1)}</b><span class="m">${aT < 0.05 ? "—" : (sign > 0 ? "+" : "−") + axB(aT)}</span></div>`;
      const s1 = CUR.saved[0], sT = sum(CUR.saved);
      const ledger = `<div class="sledger"><div class="lgnet ${s1 >= 0.05 ? "save" : s1 <= -0.05 ? "cost" : ""}">
          <span class="lab">FY${y1}, against current law</span><span class="val">${s1 >= 0.05 ? "Saving " + fmtB(s1) : s1 <= -0.05 ? "In the red " + fmtB(-s1) : "No change yet"}</span>
          <span class="sub">${Math.abs(sT) < 0.05 ? "Move a slider to start" : (sT > 0 ? "Saving " : "In the red ") + fmtB(Math.abs(sT)) + ` over FY${y1}–${yN}` + (sT > 0 ? ", all paying down debt" : ", all borrowed")}</span></div>
        <div class="lgrows"><div class="lgrow hd"><span></span><span>FY${y1}</span><span>10 years</span></div>
          ${line("Spending cuts", CUR.cuts[0], T("cuts"), 1)}${line("New spending", CUR.more[0], T("more"), -1)}
          ${line("Tax increases", CUR.taxUp[0], T("taxUp"), 1)}${line("Tax cuts", CUR.taxDown[0], T("taxDown"), -1)}
          <a class="cqlink" href="#sConseq">See what your plan would do ↓</a></div></div>`;
      const r0 = CUR.ratio[0], rN = CUR.ratio[n], bN = BASE.ratio[n], tenDef = sum(CUR.def.slice(1)), baseTen = sum(BASE.def.slice(1));
      const G = goalCheck(n);
      const bal = CUR.years.find((y, i) => i > 0 && CUR.def[i] >= 0);
      // A party preset gets a plain description, not a grade: its sizes are this site's illustration, not the party's own budget.
      const verdict = preset === "R" || preset === "D" ? ["mid", `With these illustrative sizes, debt reaches ${rN.toFixed(0)}% of GDP in ${yN}, compared with ${bN.toFixed(0)}% under current law and ${r0.toFixed(0)}% today. Change any lever to make it your own plan.`]
        : rN < r0 - .05 ? ["good", `Under control: by ${yN} debt is ${r0 - rN < 1 ? "a little" : (r0 - rN).toFixed(0) + " points"} smaller as a share of the economy than today.`]
        : rN < bN - .05 ? ["mid", `Better than current law, but debt still grows faster than the economy: ${rN.toFixed(0)}% of GDP in ${yN}, up from ${r0.toFixed(0)}% today.`]
        : rN > bN + .05 ? ["bad", `Worse than current law: debt reaches ${rN.toFixed(0)}% of GDP in ${yN}, versus ${bN.toFixed(0)}% under current law.`]
        : ["mid", `This is current law: debt grows from ${r0.toFixed(0)}% of GDP today to ${bN.toFixed(0)}% in ${yN}. Try to bend that line down.`];
      $("#sScore").innerHTML = ledger + `<p class="verdict v-${verdict[0]}">${verdict[1]}${bal ? ` First balanced budget: FY${bal}.` : ""}</p><div class="tiles">` + tiles([
        [`Debt in ${yN}`, fmtB(CUR.debt[n]), diff(CUR.debt[n] - BASE.debt[n], true), "", G.debt],
        [`Debt-to-GDP in ${yN}`, rN.toFixed(0) + "%", `Today ${r0.toFixed(0)}% · current law ${bN.toFixed(0)}%`, tib("ratio", "debt-to-GDP"), G.ratio],
        [`Deficits, FY${y1}–${yN}`, fmtB(-tenDef), diff(baseTen - tenDef, true), "", G.def],
        [`Interest in ${yN}`, fmtB(CUR.interest[n]), diff(CUR.interest[n] - BASE.interest[n], true), tib("int", "interest on the debt"), G.int],
      ]) + `</div>`;
      // The notes behind those two "i" buttons sit outside the score (so they aren't re-read aloud on every move) and follow your plan.
      $("#si-ratio").innerHTML = ratioInfo(n); $("#si-ratio2").innerHTML = ratioInfo(n); $("#si-int").innerHTML = intInfo(n);
      charts(); conseq();
    }
    /* Budget goals: the most you'd accept for each box. Each box says whether its goal is met and, if not, how much more you'd
       need to save each year (from FY2027, growing with the economy, all paying down debt) on top of your plan. */
    const GKEY = "yn-budget-goals-v1";
    let GOAL = {on: false, debt: null, ratio: null, def: null, int: null};
    try { Object.assign(GOAL, JSON.parse(localStorage.getItem(GKEY) || "{}")); } catch (e) {}
    const gsave = () => { try { localStorage.setItem(GKEY, JSON.stringify(GOAL)); } catch (e) {} };
    // Each goal's value from a run, in the units typed (trillions, percent), and how to say it.
    const GM = {
      debt: {v: r => r.debt[r.debt.length - 1] / 1000, say: g => `$${g} trillion`, name: "debt"},
      ratio: {v: r => r.ratio[r.ratio.length - 1], say: g => `${g}% of GDP`, name: "debt-to-GDP"},
      def: {v: r => -sum(r.def.slice(1)) / 1000, say: g => g < 0 ? `a $${-g} trillion surplus` : g === 0 ? "no deficits overall" : `$${g} trillion`, name: "ten-year deficits"},
      int: {v: r => r.interest[r.interest.length - 1] / 1000, say: g => `$${g} trillion`, name: "interest"},
    };
    const gset = k => GOAL.on && GOAL[k] != null && GOAL[k] !== "" && isFinite(GOAL[k]);
    // Extra yearly savings that just meets goal k: + more savings needed, − room to spare. Lower is better for every goal.
    function gneed(k){
      const f = x => GM[k].v(run(S, x)) - GOAL[k];
      let lo = -8000, hi = 8000; if (f(hi) > 0) return Infinity; if (f(lo) <= 0) return -Infinity;
      for (let i = 0; i < 40; i++){ const m = (lo + hi) / 2; f(m) > 0 ? lo = m : hi = m; }
      return hi;
    }
    let GSTAT = {};
    function goalCheck(n){
      GSTAT = {}; const out = {}, spend = sum(FK.map(k => base(k, SY[0])));
      Object.keys(GM).forEach(k => { if (!gset(k)) return;
        const met = GM[k].v(CUR) <= +GOAL[k] + 1e-9, need = gneed(k), pctS = Math.abs(need) / spend * 100;
        GSTAT[k] = {met, need};
        const amt = isFinite(need) ? `${fmtB(Math.abs(need))} a year` : "";
        out[k] = met ? {cls: "g-met", html: `✓ Goal met: ${GM[k].say(GOAL[k])}${amt && need < -0.5 ? `, with ${amt} to spare` : ""}`}
          : {cls: "g-miss", html: `Goal ${GM[k].say(GOAL[k])}: ${need === Infinity ? "out of reach even with huge savings" : `save about ${fmtB(Math.abs(need))} more a year (${pctS < 1 ? "under 1" : pctS.toFixed(0)}% of spending)`}`};
      });
      // The sliders and the bar at the bottom of the screen follow along while you scroll.
      const ks = Object.keys(GSTAT), nmet = ks.filter(k => GSTAT[k].met).length, sb = $("#sandbox");
      sb.classList.toggle("goal-met", ks.length > 0 && nmet === ks.length); sb.classList.toggle("goal-miss", nmet < ks.length);
      const bar = $("#sGoalBar"); bar.hidden = !ks.length;
      if (ks.length){
        const miss = ks.filter(k => !GSTAT[k].met).sort((a, b) => GSTAT[b].need - GSTAT[a].need), top = miss[0];
        bar.className = "sgoalbar " + (miss.length ? "g-miss" : "g-met");
        bar.innerHTML = `<b>${miss.length ? `${nmet} of ${ks.length} goals met` : ks.length === 1 ? "✓ Goal met" : `✓ All ${ks.length} goals met`}</b>`
          + `<span>${miss.length ? (GSTAT[top].need === Infinity ? `Your ${GM[top].name} goal is out of reach` : `Save about ${fmtB(GSTAT[top].need)} more a year to meet ${miss.length > 1 ? "them all" : "your " + GM[top].name + " goal"}`) : "Keep sliding to see how much room you have."}</span>`
          + `<span class="gdots">${ks.map(k => `<i class="${GSTAT[k].met ? "on" : ""}" title="${GM[k].name}"></i>`).join("")}</span>`;
      }
      return out;
    }
    function goalUI(){
      $("#sGoalOn").checked = GOAL.on; $("#sGoals").hidden = !GOAL.on; $("#sandbox").classList.toggle("goals-on", GOAL.on);
      document.querySelectorAll("[data-goal]").forEach(i => { const k = i.dataset.goal; i.value = GOAL[k] == null ? "" : GOAL[k];
        i.placeholder = "law " + (k === "ratio" ? GM[k].v(BASE).toFixed(0) : GM[k].v(BASE).toFixed(1)); });
      // Each goal's slider sits at the goal, or at current law while no goal is set; its small line marks current law.
      document.querySelectorAll("[data-goalr]").forEach(r => { const k = r.dataset.goalr, law = GM[k].v(BASE), mn = +r.min, mx = +r.max, set = GOAL[k] != null && GOAL[k] !== "";
        r.value = set ? GOAL[k] : law; r.closest(".sgoal").classList.toggle("gunset", !set);
        const m = r.parentNode.querySelector(".glaw"), p = Math.min(1, Math.max(0, (law - mn) / (mx - mn)));
        m.style.left = `calc(8px + ${p.toFixed(4)} * (100% - 16px))`; });
    }
    // An "i" button on a result tile; it keeps its open state when the tiles are redrawn.
    const tib = (id, name) => { const open = !$("#si-" + id).hidden;
      return `<button type="button" class="sinfo" data-info="${id}" aria-expanded="${open}" aria-controls="si-${id}" aria-label="What ${name} means">i</button>`; };
    const src = (href, txt) => `<a href="${href}" rel="noopener">${txt}</a>`;
    function intInfo(n){
      const yN = CUR.years[n], i0 = base("interest", Y0), iN = BASE.interest[n], d0 = base("defense", Y0), dN = base("defense", yN);
      const dPI = P.debt[pi(Y0)], r0 = P.rate[pi(Y0)], rN = P.rate[pi(yN)], dI = CUR.interest[n] - iN;
      return `<p><b>What it is:</b> what the government pays the people, funds and countries that hold its debt. Under current law that's ${fmtB(i0)} in FY${Y0} and ${fmtB(iN)} in FY${yN}, more than the military gets (${fmtB(d0)} and ${fmtB(dN)}).</p>`
        + `<p><b>Why it keeps rising:</b> two things push it up at once. The debt grows, because every year's deficit is borrowed and the new debt costs interest from then on, including money borrowed just to pay interest. And the rate goes up as old debt is replaced: about a third of Treasury's debt comes due within a year, and on average it comes due in about six years, so debt borrowed when rates were very low in 2020 and 2021 keeps being refinanced at today's higher rates. The average rate was 3.4% at the end of fiscal 2025, up from about 2% in 2014, and CBO expects ${rN.toFixed(1)}% by ${yN}.</p>`
        + `<p><b>How fast:</b> under CBO's projections interest roughly doubles in ten years, growing faster than the economy and faster than any other big part of the budget. Rates are the big risk: if they run 1.5 points above CBO's forecast, interest costs about $4.9 trillion more over ten years.</p>`
        + `<p><b>Why balancing the budget doesn't bring it down quickly:</b> a balanced budget stops new borrowing, but the ${fmtB(dPI, 1)} already owed at the end of FY${Y0} stays, and so does the interest on it. That debt also keeps rolling over into higher rates, so the bill can keep climbing for a few years with no new borrowing at all. Interest only falls when debt is actually paid off with surpluses, or when rates come down, and paying it off is slow: at about ${r0.toFixed(1)}%, every $100 billion repaid saves about $${(r0).toFixed(1)} billion a year. Interest is also part of the budget itself, so balancing means the rest of the budget has to run a surplus big enough to cover the whole interest bill.</p>`
        + `<p><b>Your plan:</b> ${fmtB(CUR.interest[n])} in FY${yN}${Math.abs(dI) < 0.5 ? ", the same as current law" : `, ${fmtB(Math.abs(dI))} ${dI < 0 ? "less" : "more"} than current law`}.</p>`
        + `<p class="m">Sources: CBO's February 2026 baseline and ${src("https://www.cbo.gov/publication/62809", "higher interest rate scenarios")} (October 2026); ${src("https://www.gao.gov/assets/gao-26-107529.pdf", "GAO-26-107529")} (March 2026) for the average rate and how soon debt comes due.</p>`;
    }
    function ratioInfo(n){
      const yN = CUR.years[n], r0 = CUR.ratio[0], bN = BASE.ratio[n], rN = CUR.ratio[n];
      const rec = BASE.years.find((y, i) => i > 0 && BASE.ratio[i] > 106);
      return `<p><b>What it measures:</b> the debt the public holds, divided by everything the economy produces in a year (GDP). It's ${r0.toFixed(0)}% now and ${bN.toFixed(0)}% in ${yN} under current law. The record is 106%, set in 1946 after World War II${rec ? `; current law passes it in FY${rec}` : ""}.</p>`
        + `<p><b>Is 200% the danger line?</b> There's no set level where a country defaults. One study, by the Penn Wharton Budget Model in 2023, estimated that investors might stop lending to the U.S. somewhere around 175% to 200% of GDP, even if they expected Congress to fix things eventually. CBO doesn't name any tipping point. Japan's debt is over 200% of GDP and it hasn't defaulted: it borrows in its own currency, its loans are long, and its households save a lot.</p>`
        + `<p><b>What high debt actually risks:</b> the U.S. borrows in dollars, so it doesn't run out of money the way a country borrowing in someone else's currency can. The risks build more slowly: interest takes a bigger share of the budget, investors can demand higher rates (which raises interest again), there's less room to borrow in a recession or war, and there's pressure to let inflation shrink the debt. The nearest risk of the U.S. actually missing a payment is the ${`<a href="budget.html#limit">debt limit</a>`}, a deadline Congress sets, not the ratio.</p>`
        + `<p><b>What economists watch:</b> whether the ratio keeps rising. If the debt grows more slowly than the economy, the ratio falls even with some borrowing.</p>`
        + `<p><b>Your plan:</b> ${rN.toFixed(0)}% in ${yN}.</p>`
        + `<p class="m">Sources: CBO's February 2026 baseline and its ${src("https://www.cbo.gov/publication/59233", "long-term outlook under other scenarios")}; ${src("https://budgetmodel.wharton.upenn.edu/p/2023-10-06-when-does-federal-debt-reach-unsustainable-levels/", "Penn Wharton Budget Model")} (2023); ${src("https://www.imf.org/en/publications/fandd/issues/2026/09/japans-debt-beyond-the-headlines-anand", "IMF on Japan's debt")} (2026).</p>`;
    }
    function diff(d, lowerBetter){
      if (Math.abs(d) < 0.5) return "Same as current law";
      const better = lowerBetter ? d < 0 : d > 0, graded = preset !== "R" && preset !== "D";
      return `<span class="${graded ? (better ? "up" : "dn") : ""}">${fmtB(Math.abs(d))} ${d < 0 ? "less" : "more"}</span> than current law`;
    }


    /* What your plan would do: every change against current law in plain words, and the same list as a download. */
    const PAYS = B.pays || {}, WHO = B.rev_who || {};
    const tenOf = fn => sum(SY.map(fn));
    const strip = h => h.replace(/<[^>]+>/g, "").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
    function effects(plan, R){
      const y1 = SY[0], yN = SY[SY.length - 1], g0 = P.gdp[pi(Y0)], pay = [], get = [], debt = [];
      // amt: + saves money (less spending or more taxes), − costs money.
      SF.forEach(f => { const s = plan.spend[f.key], nm = esc(short(f.label)), what = PAYS[f.key] ? esc(PAYS[f.key]) : "";
        if (!s.on){ const a1 = base(f.key, y1), aT = tenOf(y => base(f.key, y));
          get.push({amt1: a1, amtT: aT, item: short(f.label), set: "Off", txt: `<b>${nm}</b> would get nothing: ${fmtB(a1)} less in FY${y1} and ${fmtB(aT)} less over ten years${what ? `, ending federal money for ${what}` : ""}.`});
        } else if (s.pct){ const d1 = base(f.key, y1) * s.pct / 100, dT = tenOf(y => base(f.key, y) * s.pct / 100), w = s.pct < 0 ? "less" : "more";
          get.push({amt1: -d1, amtT: -dT, item: short(f.label), set: pctTxt(s.pct), txt: `<b>${nm}</b> would get ${fmtB(Math.abs(d1))} ${w} in FY${y1} (${pctTxt(s.pct)}) and ${fmtB(Math.abs(dT))} ${w} over ten years${what ? `: ${w} money for ${what}` : ""}.`});
        } });
      plan.custom.filter(c => c.on).forEach(c => { const a1 = c.amt * P.gdp[pi(y1)] / g0, aT = tenOf(y => c.amt * P.gdp[pi(y)] / g0);
        get.push({amt1: -a1, amtT: -aT, item: c.name + " (your item)", set: fmtB(c.amt) + "/yr", txt: `<b>${esc(c.name)}</b> (your new item) would get ${fmtB(a1)} in FY${y1} and ${fmtB(aT)} over ten years.`}); });
      RK.forEach(k => { const v = plan.rev[k]; if (!v) return; const d1 = baseR(k, y1) * v / 100, dT = tenOf(y => baseR(k, y) * v / 100), w = v > 0 ? "more" : "less";
        const [who, what, note] = WHO[k] || [short(RL[k].label), "", ""], verb = k === "misc" ? "bring in" : "pay";
        pay.push({amt1: d1, amtT: dT, item: short(RL[k].label), set: pctTxt(v), txt: `<b>${esc(who)}</b> would ${verb} ${fmtB(Math.abs(d1))} ${w}${what ? " " + esc(what) : ""} in FY${y1} (${pctTxt(v)}) and ${fmtB(Math.abs(dT))} ${w} over ten years.${note ? " " + esc(note) : ""}`}); });
      TO.forEach(o => { const v = plan.rich[o.key] || 0; if (!v) return; const d1 = richAmt(o, v, y1), dT = tenOf(y => richAmt(o, v, y)), w = v > 0 ? "more" : "less";
        const rate = o.key === "top_rate" ? `the top two brackets would go from 35% and 37% to ${35 + v}% and ${37 + v}%` : o.now ? `the ${o.rate_name} would go from ${o.now}% to ${o.now + v}%` : `a ${v}% ${o.rate_name} on income above the line`;
        pay.push({amt1: d1, amtT: dT, item: o.label, set: pts(v), txt: `<b>${esc(o.who)}</b> would pay ${fmtB(Math.abs(d1))} ${w} in FY${y1} and ${fmtB(Math.abs(dT))} ${w} over ten years: ${esc(rate)}.`}); });
      if (plan.lottery){ const k = (plan.lotSize || 100) / 100, a1 = lotteryAmt(y1) * k, aT = tenOf(y => lotteryAmt(y) * k);
        pay.push({amt1: a1, amtT: aT, item: "National lottery", set: (plan.lotSize || 100) + "% of all state lotteries", txt: `<b>Lottery players</b> would hand a new national lottery ${fmtB(a1)} after prizes in FY${y1} and ${fmtB(aT)} over ten years, money that may come partly out of state lotteries.`}); }
      if (plan.tax > 0 && sum(R.taxcut) >= 0.05) pay.push({amt1: -R.taxcut[0], amtT: -sum(R.taxcut), item: "Tax cut from your savings", set: plan.tax + "% of savings",
        txt: `<b>Every taxpayer</b> would share a tax cut of ${fmtB(R.taxcut[0])} in FY${y1} and ${fmtB(sum(R.taxcut))} over ten years, paid for by ${plan.tax}% of your savings.`});
      const n = R.years.length - 1, more = (a, b) => Math.abs(a - b) < 0.5 ? "the same as current law" : `${fmtB(Math.abs(a - b))} ${a < b ? "less" : "more"} than current law`;
      const tenDef = sum(R.def.slice(1)), baseTen = sum(BASE.def.slice(1)), bal = R.years.find((y, i) => i > 0 && R.def[i] >= 0);
      debt.push({txt: `<b>Debt</b> would be ${fmtB(R.debt[n])} in ${yN}, ${more(R.debt[n], BASE.debt[n])}.`},
        {txt: `<b>Debt compared with the economy</b> would be ${R.ratio[n].toFixed(0)}% of GDP in ${yN}, against ${BASE.ratio[n].toFixed(0)}% under current law and ${R.ratio[0].toFixed(0)}% today.`},
        {txt: `<b>Borrowing</b> over FY${y1}–${yN} would total ${fmtB(Math.max(0, -tenDef))}${tenDef > 0 ? ` (a ${fmtB(tenDef)} surplus overall)` : ""}, compared with ${fmtB(-baseTen)} under current law.${bal ? ` The first balanced budget would be FY${bal}.` : ""}`},
        {txt: `<b>Interest on the debt</b> would be ${fmtB(R.interest[n])} in ${yN}, ${more(R.interest[n], BASE.interest[n])}.`});
      const by = (a, b) => Math.abs(b.amtT) - Math.abs(a.amtT);
      return {pay: pay.sort(by), get: get.sort(by), debt, y1, yN};
    }
    function conseq(){
      const E = effects(S, CUR), any = E.pay.length || E.get.length;
      const li = it => `<li class="${it.amt1 == null ? "" : it.amtT >= 0 ? "cq-save" : "cq-cost"}">${it.txt}</li>`;
      $("#sCqBody").innerHTML = !any ? `<p class="note">No changes yet. Move a slider and this will list what your plan would do, and to whom.</p>`
        : (E.pay.length ? `<h4>Who would pay more or less</h4><ul class="cqlist">${E.pay.map(li).join("")}</ul>` : "")
        + (E.get.length ? `<h4>What would get more or less</h4><ul class="cqlist">${E.get.map(li).join("")}</ul>` : "")
        + `<h4>What it would do to the debt</h4><ul class="cqlist">${E.debt.map(li).join("")}</ul>`;
    }
    const PRESET = {base: "Current law", R: "Typical Republican", D: "Typical Democratic", edited: "Your own changes"};
    function download(name, text, type){
      const url = URL.createObjectURL(new Blob([text], {type})), a = document.createElement("a");
      a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000);
    }
    const num = v => (Math.round(v * 10) / 10).toFixed(1);
    function summaryText(){
      const E = effects(S, CUR), L = [], today = new Date().toLocaleDateString("en-US", {year: "numeric", month: "long", day: "numeric"});
      const s1 = CUR.saved[0], sT = sum(CUR.saved);
      L.push("YOUR BUDGET (Yeas and Nays)", `Made ${today}. Fiscal ${E.y1} to ${E.yN}, compared with CBO's current-law outlook (February 2026).`, `Starting point: ${PRESET[preset] || PRESET.edited}.`, "",
        "BOTTOM LINE", `FY${E.y1}: ${s1 >= 0.05 ? "saving " + fmtB(s1) : s1 <= -0.05 ? "in the red " + fmtB(-s1) : "no change"} against current law.`,
        `FY${E.y1}-${E.yN}: ${Math.abs(sT) < 0.05 ? "no change" : (sT > 0 ? "saving " : "in the red ") + fmtB(Math.abs(sT))}.`);
      if (sum(CUR.taxcut) >= 0.05) L.push(`Savings: ${100 - S.tax}% pays down debt, ${S.tax}% goes back as a tax cut for everyone.`);
      else if (sT > 0) L.push("Savings: all of it pays down the debt.");
      L.push("", "WHAT IT WOULD DO TO THE DEBT", ...E.debt.map(i => "- " + strip(i.txt)));
      if (E.pay.length) L.push("", "WHO WOULD PAY MORE OR LESS", ...E.pay.map(i => "- " + strip(i.txt)));
      if (E.get.length) L.push("", "WHAT WOULD GET MORE OR LESS", ...E.get.map(i => "- " + strip(i.txt)));
      if (!E.pay.length && !E.get.length) L.push("", "No changes from current law.");
      L.push("", "YEAR BY YEAR (billions of dollars; deficits are negative)",
        ["Year", "Deficit, current law", "Deficit, your plan", "Debt, current law", "Debt, your plan", "Debt % of GDP, current law", "Debt % of GDP, your plan"].join(" | "));
      CUR.years.forEach((y, i) => L.push(["FY" + y, num(BASE.def[i]), num(CUR.def[i]), num(BASE.debt[i]), num(CUR.debt[i]), BASE.ratio[i].toFixed(1) + "%", CUR.ratio[i].toFixed(1) + "%"].join(" | ")));
      L.push("", "This is a simple calculator, not a forecast. It assumes nobody changes what they do in response, and it doesn't model how the economy reacts. Sources: CBO, The Budget and Economic Outlook: 2026 to 2036; CBO, Options for Reducing the Deficit: 2027 to 2036; U.S. Census Bureau state lottery data.",
        location.origin + location.pathname);
      return L.join("\n");
    }
    function sheetText(){
      const E = effects(S, CUR), q = v => { const t = String(v); return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t; }, row = a => a.map(q).join(",");
      const L = [row(["Your Budget (Yeas and Nays)", `Starting point: ${PRESET[preset] || PRESET.edited}`]), "",
        row(["Change", "Your setting", `FY${E.y1} effect ($B; + saves, - costs)`, `FY${E.y1}-${E.yN} effect ($B)`, "What it means"])];
      [...E.pay, ...E.get].forEach(i => L.push(row([i.item, i.set, num(i.amt1), num(i.amtT), strip(i.txt)])));
      L.push("", row(["Year", "Revenue change from your plan ($B)", "Spending change from your plan ($B)", "Deficit, current law ($B)", "Deficit, your plan ($B)", "Debt, current law ($B)", "Debt, your plan ($B)", "Debt % of GDP, current law", "Debt % of GDP, your plan", "Interest, current law ($B)", "Interest, your plan ($B)"]));
      CUR.years.forEach((y, i) => { const j = i - 1;
        L.push(row(["FY" + y, j < 0 ? "" : num(CUR.taxUp[j] - CUR.taxDown[j]), j < 0 ? "" : num(CUR.more[j] - CUR.cuts[j]), num(BASE.def[i]), num(CUR.def[i]), num(BASE.debt[i]), num(CUR.debt[i]), BASE.ratio[i].toFixed(1), CUR.ratio[i].toFixed(1), num(BASE.interest[i]), num(CUR.interest[i])])); });
      return L.join("\n");
    }
    $("#sDlTxt").addEventListener("click", () => download("your-budget-plan.txt", summaryText(), "text/plain;charset=utf-8"));
    $("#sDlCsv").addEventListener("click", () => download("your-budget-plan.csv", "\ufeff" + sheetText(), "text/csv;charset=utf-8"));

    segSet("sPreset", "p", preset === "edited" ? "__" : preset);
    buildControls(); party();
    goalUI();
    redraws.push(update);
  }

  /* ---------- start ---------- */
  redraws.forEach(f => f());
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => redraws.forEach(f => f()), 150); });
  // Redraw a chart whenever its box changes width, not only when the window does: unfolding a phone, a layout switch or a panel opening.
  if ("ResizeObserver" in window){ const seen = new WeakMap();
    const ro = new ResizeObserver(es => { let moved = false;
      es.forEach(en => { const w = Math.round(en.contentRect.width), was = seen.get(en.target); seen.set(en.target, w); if (was !== undefined && Math.abs(was - w) > 1) moved = true; });
      if (moved){ clearTimeout(rt); rt = setTimeout(() => redraws.forEach(f => f()), 150); } });
    document.querySelectorAll(".chart").forEach(el => ro.observe(el)); }
})();
