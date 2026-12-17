/* The Budget: where federal money goes and comes from, the debt limit, and a build-your-own-budget sandbox.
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
  const fillYears = (sel, from, to, val, filter) => { const ys = ALL.filter(y => y >= from && y <= to && (!filter || filter(y)));
    sel.innerHTML = ys.map(y => `<option value="${y}"${y === val ? " selected" : ""}>${y}${projected(y) ? " (proj.)" : ""}</option>`).join(""); };
  const segSet = (id, attr, v) => document.querySelectorAll(`#${id} button`).forEach(b => b.setAttribute("aria-pressed", String(b.dataset[attr] === v)));
  const segOn = (id, attr, fn) => $("#" + id).addEventListener("click", e => { const b = e.target.closest(`[data-${attr}]`); if (b){ segSet(id, attr, b.dataset[attr]); fn(b.dataset[attr]); } });

  /* ---------- tiles ---------- */
  const def26 = totRev(LAST) - totOut(LAST), pub26 = P.debt[pi(LAST)], tot26 = LV.debt_total[LAST], DL = LV.debt_limit_now;
  const dlDate = new Date(DL.date + "T12:00:00").toLocaleDateString("en-US", {month: "long", day: "numeric", year: "numeric"});
  $("#bTiles").innerHTML = [
    ["Spent in FY" + LAST, fmtB(totOut(LAST)), `${(totOut(LAST) / gdp(LAST) * 100).toFixed(1)}% of GDP`],
    ["Taken in", fmtB(totRev(LAST)), `${(totRev(LAST) / gdp(LAST) * 100).toFixed(1)}% of GDP`],
    [def26 < 0 ? "Deficit" : "Surplus", fmtB(Math.abs(def26)), `${(Math.abs(def26) / totOut(LAST) * 100).toFixed(0)}¢ of every dollar spent was borrowed`],
    ["Debt held by the public", fmtB(pub26), `${(pub26 / gdp(LAST) * 100).toFixed(0)}% of GDP, end of FY${LAST}`],
    ["Total debt", fmtB(tot26), "Includes what it owes its own trust funds"],
    ["Room under the debt limit", fmtB(DL.room_mil / 1000, 0), `of a ${fmtB(DL.limit_mil / 1000, 1)} limit, ${dlDate}`],
  ].map(([l, v, s]) => `<div class="tile"><span class="lab">${l}</span><span class="val">${v}</span><span class="sub">${s}</span></div>`).join("");

  /* ---------- shared year-axis chart ---------- */
  function frame(el, opt){
    const Wd = Math.max(300, el.clientWidth || 600), Hh = opt.h || (Wd < 500 ? 220 : 280), M = {l: opt.ml || 52, r: 10, t: 10, b: 22};
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${Wd} ${Hh}`);
    return {svg, Wd, Hh, M};
  }
  function yAxis(f, y, fmtv, n){
    y.ticks(n || 5).forEach(t => { f.svg.append("line").attr("x1", f.M.l).attr("x2", f.Wd - f.M.r).attr("y1", y(t)).attr("y2", y(t)).attr("stroke", css("--line")).attr("stroke-width", t === 0 ? 1.4 : 1);
      f.svg.append("text").attr("x", f.M.l - 6).attr("y", y(t) + 3.5).attr("text-anchor", "end").attr("class", "ax").text(fmtv(t)); });
  }
  function xYears(f, x, ys){
    const every = Math.ceil(ys.length / (f.Wd < 500 ? 5 : 10));
    ys.forEach((yv, i) => { if (i % every === 0 || i === ys.length - 1) f.svg.append("text").attr("x", x(yv)).attr("y", f.Hh - 6).attr("text-anchor", "middle").attr("class", "ax").text(yv); });
  }
  function projBand(f, x, ys){ // shade the projected years
    const p = ys.filter(projected); if (!p.length) return;
    const x0 = ys.includes(LAST) ? (x(LAST) + x(p[0])) / 2 : f.M.l;
    f.svg.append("rect").attr("x", x0).attr("y", f.M.t).attr("width", f.Wd - f.M.r - x0).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", css("--ink")).attr("opacity", .045);
    f.svg.append("text").attr("x", x0 + 5).attr("y", f.M.t + 11).attr("class", "ax").text("CBO projection");
  }
  function hover(f, x, ys, html){
    f.svg.append("rect").attr("x", f.M.l).attr("y", f.M.t).attr("width", f.Wd - f.M.l - f.M.r).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", "transparent")
      .on("mousemove", ev => { const px = d3.pointer(ev)[0]; const yv = ys.reduce((a, b) => Math.abs(x(b) - px) < Math.abs(x(a) - px) ? b : a); showTip(ev, html(yv)); })
      .on("mouseleave", hideTip);
  }

  /* ---------- where the money goes ---------- */
  const GROUPS = B.groups;
  const W = {from: LAST, to: LAST, unit: "usd", groups: new Set(Object.keys(GROUPS))};
  fillYears($("#wFrom"), FIRST, END, W.from); fillYears($("#wTo"), FIRST, END, W.to);
  $("#wGroups").innerHTML = Object.entries(GROUPS).map(([g, l]) => `<button type="button" class="fchip" data-g="${g}" aria-pressed="true"><i style="background:${col(g)}"></i>${esc(l)}</button>`).join("");
  $("#wGroups").addEventListener("click", e => { const b = e.target.closest("[data-g]"); if (!b) return; const g = b.dataset.g;
    W.groups.has(g) ? W.groups.delete(g) : W.groups.add(g); b.setAttribute("aria-pressed", String(W.groups.has(g))); drawWhere(); });
  const wRange = () => { let a = +$("#wFrom").value, b = +$("#wTo").value; if (a > b) [a, b] = [b, a]; return [a, b]; };
  $("#wFrom").addEventListener("change", drawWhere); $("#wTo").addEventListener("change", drawWhere);
  segOn("wUnit", "u", u => { W.unit = u; drawWhere(); });

  function drawWhere(){
    const [a, b] = wRange(), u = W.unit, ys = ALL.filter(y => y >= a && y <= b && has(u, y)), el = $("#wBars");
    if (!ys.length){ el.innerHTML = `<p class="note">2025 dollars and per person figures run through ${d3.max(Object.keys(LV.pop).map(Number))}. Pick an earlier year.</p>`; $("#wNote").textContent = ""; return; }
    const val = k => {
      if (u === "gdp") return sum(ys.map(y => out(k, y))) / sum(ys.map(gdp)) * 100;
      if (u === "share") return sum(ys.map(y => out(k, y))) / sum(ys.map(totOut)) * 100;
      return sum(ys.map(y => UNITS[u].conv(out(k, y), y)));
    };
    const rows = F.filter(f => W.groups.has(f.group)).map(f => ({f, v: val(f.key), a: out(f.key, ys[0]), b: out(f.key, ys[ys.length - 1])})).sort((p, q) => q.v - p.v);
    const narrow = el.clientWidth < 560, lw = narrow ? 130 : 230, bh = 22, Wd = Math.max(300, el.clientWidth || 600), Hh = rows.length * bh + 8;
    const svg = d3.select(el).html("").append("svg").attr("viewBox", `0 0 ${Wd} ${Hh}`);
    const lo = Math.min(0, d3.min(rows, r => r.v) || 0), hi = Math.max(0, d3.max(rows, r => r.v) || 1);
    const x = d3.scaleLinear().domain([lo, hi]).range([lw, Wd - 78]);
    rows.forEach((r, i) => {
      const yy = i * bh + 4, g = svg.append("g").style("cursor", "default");
      g.append("text").attr("x", lw - 8).attr("y", yy + 14).attr("text-anchor", "end").attr("class", "lbl").style("font-weight", 500).text(narrow ? short(r.f.label).slice(0, 22) : short(r.f.label));
      g.append("rect").attr("x", Math.min(x(0), x(r.v))).attr("y", yy + 3).attr("width", Math.max(1, Math.abs(x(r.v) - x(0)))).attr("height", bh - 7).attr("rx", 2).attr("fill", col(r.f.key));
      g.append("text").attr("x", Math.max(x(0), x(r.v)) + 5).attr("y", yy + 14).attr("class", "ax").text(UNITS[u].fmt(r.v).replace(" a person", "").replace(" of GDP", ""));
      g.append("rect").attr("x", 0).attr("y", yy).attr("width", Wd).attr("height", bh).attr("fill", "transparent")
        .on("mousemove", ev => showTip(ev, `<b>${esc(r.f.label)}</b><br>${UNITS[u].fmt(r.v)}${ys.length > 1 ? `, FY${ys[0]}–${ys[ys.length - 1]}` : ` in ${yrLabel(ys[0])}`}`
          + (ys.length > 1 ? `<span class="tsub">FY${ys[0]}: ${fmtB(r.a)} → FY${ys[ys.length - 1]}: ${fmtB(r.b)} (${r.a > 0 ? ((r.b / r.a - 1) * 100 >= 0 ? "+" : "") + ((r.b / r.a - 1) * 100).toFixed(0) + "%" : "—"})</span>` : "")
          + `<span class="tsub">OMB budget function ${r.f.omb}</span>`)).on("mouseleave", hideTip);
    });
    const span = ys.length > 1 ? `fiscal ${ys[0]}–${ys[ys.length - 1]}, added up` : `fiscal ${ys[0]}`;
    const shown = sum(rows.map(r => sum(ys.map(y => out(r.f.key, y))))), all = sum(ys.map(totOut));
    $("#wNote").textContent = `${span[0].toUpperCase() + span.slice(1)}. Shown: ${fmtB(shown)} of ${fmtB(all)} total spending.`
      + (ys.some(projected) ? " Years after " + LAST + " are CBO projections." : "")
      + ((u === "real" || u === "pp") && b > ys[ys.length - 1] ? ` 2025 dollars and per person stop at ${ys[ys.length - 1]}.` : "")
      + (W.groups.has("other") ? " Offsetting receipts (fees the government collects, like Medicare premiums) count as negative spending." : "");
  }

  /* ---------- spending over time ---------- */
  const T = {from: FIRST, to: END, unit: "usd", view: "stack", sel: new Set(FK.filter(k => k !== "offsetting"))};
  fillYears($("#tFrom"), FIRST, END, T.from); fillYears($("#tTo"), FIRST, END, T.to);
  $("#tFrom").addEventListener("change", () => { T.from = +$("#tFrom").value; drawTrend(); });
  $("#tTo").addEventListener("change", () => { T.to = +$("#tTo").value; drawTrend(); });
  segOn("tUnit", "u", u => { T.unit = u; drawTrend(); });
  segOn("tView", "v", v => { T.view = v; drawTrend(); });
  const QUICK = [["all", "Everything"], ...Object.entries(GROUPS), ["none", "Clear"]];
  $("#tQuick").innerHTML = QUICK.map(([k, l]) => `<button type="button" class="pbtn sm" data-q="${k}">${esc(l)}</button>`).join("");
  $("#tQuick").addEventListener("click", e => { const b = e.target.closest("[data-q]"); if (!b) return; const q = b.dataset.q;
    T.sel = new Set(q === "all" ? FK.filter(k => k !== "offsetting") : q === "none" ? [] : FK.filter(k => FL[k].group === q)); chips(); drawTrend(); });
  function chips(){ $("#tChips").innerHTML = F.map(f => `<button type="button" class="fchip" data-k="${f.key}" aria-pressed="${T.sel.has(f.key)}"><i style="background:${col(f.key)}"></i>${esc(short(f.label))}</button>`).join(""); }
  $("#tChips").addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; const k = b.dataset.k;
    T.sel.has(k) ? T.sel.delete(k) : T.sel.add(k); b.setAttribute("aria-pressed", String(T.sel.has(k))); drawTrend(); });
  chips();

  function drawTrend(){
    let a = Math.min(T.from, T.to), b = Math.max(T.from, T.to); const u = T.unit, el = $("#tChart");
    const ys = ALL.filter(y => y >= a && y <= b && has(u, y)), keys = FK.filter(k => T.sel.has(k));
    if (!keys.length){ el.innerHTML = `<p class="note">Pick at least one category above.</p>`; $("#tNote").textContent = ""; return; }
    if (ys.length < 2){ el.innerHTML = `<p class="note">Pick a range of at least two years${u === "real" || u === "pp" ? " (2025 dollars and per person run through 2025)" : ""}.</p>`; $("#tNote").textContent = ""; return; }
    const V = (k, y) => UNITS[u].conv(out(k, y), y, totOut(y));
    const f = frame(el, {}), x = d3.scalePoint().domain(ys).range([f.M.l + 6, f.Wd - f.M.r - 6]);
    let lo, hi;
    if (T.view === "stack"){
      const rows = ys.map(y => Object.assign({y}, Object.fromEntries(keys.map(k => [k, V(k, y)]))));
      const st = d3.stack().keys(keys).offset(d3.stackOffsetDiverging)(rows);
      lo = Math.min(0, d3.min(st, s => d3.min(s, d => d[0]))); hi = d3.max(st, s => d3.max(s, d => d[1]));
      const y = d3.scaleLinear().domain([lo, hi]).nice().range([f.Hh - f.M.b, f.M.t]);
      yAxis(f, y, UNITS[u].ax); projBand(f, x, ys);
      f.svg.append("g").selectAll("path").data(st).join("path").attr("fill", s => col(s.key)).attr("opacity", .92)
        .attr("d", d3.area().x(d => x(d.data.y)).y0(d => y(d[0])).y1(d => y(d[1])).curve(d3.curveMonotoneX));
    } else {
      lo = Math.min(0, d3.min(keys, k => d3.min(ys, yv => V(k, yv)))); hi = d3.max(keys, k => d3.max(ys, yv => V(k, yv)));
      const y = d3.scaleLinear().domain([lo, hi]).nice().range([f.Hh - f.M.b, f.M.t]);
      yAxis(f, y, UNITS[u].ax); projBand(f, x, ys);
      keys.forEach(k => {
        const hist = ys.filter(yv => !projected(yv)), proj = ys.filter(yv => yv >= LAST);
        const ln = d3.line().x(yv => x(yv)).y(yv => y(V(k, yv))).curve(d3.curveMonotoneX);
        if (hist.length > 1) f.svg.append("path").attr("d", ln(hist)).attr("fill", "none").attr("stroke", col(k)).attr("stroke-width", 2);
        if (proj.length > 1) f.svg.append("path").attr("d", ln(proj)).attr("fill", "none").attr("stroke", col(k)).attr("stroke-width", 2).attr("stroke-dasharray", "5 4");
      });
    }
    xYears(f, x, ys);
    hover(f, x, ys, yv => { const rows = keys.map(k => [k, V(k, yv)]).sort((p, q) => q[1] - p[1]);
      return `<b>${yrLabel(yv)}</b>` + rows.slice(0, 12).map(([k, v]) => `<br><i class="sw" style="background:${col(k)}"></i>${esc(short(FL[k].label))}: ${UNITS[u].fmt(v)}`).join("")
        + (rows.length > 12 ? `<br>…and ${rows.length - 12} more` : "") + (keys.length > 1 && u !== "share" ? `<span class="tsub">Selected total: ${UNITS[u].fmt(sum(rows.map(r => r[1])))}</span>` : "")
        + (u === "share" ? `<span class="tsub">Share of all spending that year</span>` : ""); });
    const cut = (u === "real" || u === "pp") && b > ys[ys.length - 1];
    $("#tNote").textContent = (cut ? `2025 dollars and per person run through ${ys[ys.length - 1]}; inflation and population for ${LAST} aren't final yet. ` : "")
      + (u === "gdp" ? `GDP for ${LAST} on is CBO's estimate. ` : "") + `Spending jumped in 2020–21 with COVID-19 relief, mostly in income security, health and "commerce" (small business loans).`;
  }

  /* ---------- where the money comes from ---------- */
  const RS = {unit: "usd", proj: true};
  segOn("rUnit", "u", u => { RS.unit = u; drawRev(); });
  $("#rProj").addEventListener("change", e => { RS.proj = e.target.checked; drawRev(); });
  function drawRev(){
    const u = RS.unit, ys = RS.proj ? ALL : HY, el = $("#rChart"), f = frame(el, {});
    const V = (k, y) => UNITS[u].conv(rev(k, y), y, totRev(y));
    const x = d3.scaleBand().domain(ys).range([f.M.l, f.Wd - f.M.r]).padding(.18);
    const rows = ys.map(y => Object.assign({y}, Object.fromEntries(RK.map(k => [k, V(k, y)]))));
    const st = d3.stack().keys(RK).offset(d3.stackOffsetDiverging)(rows);
    const y = d3.scaleLinear().domain([Math.min(0, d3.min(st, s => d3.min(s, d => d[0]))), d3.max(st, s => d3.max(s, d => d[1]))]).nice().range([f.Hh - f.M.b, f.M.t]);
    yAxis(f, y, UNITS[u].ax);
    if (RS.proj){ const x0 = x(PY[0]) - x.step() * x.padding() / 2; f.svg.append("rect").attr("x", x0).attr("y", f.M.t).attr("width", f.Wd - f.M.r - x0).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", css("--ink")).attr("opacity", .045);
      f.svg.append("text").attr("x", x0 + 5).attr("y", f.M.t + 11).attr("class", "ax").text("CBO projection"); }
    f.svg.append("g").selectAll("g").data(st).join("g").attr("fill", s => col(s.key)).attr("opacity", s => s.key === "customs" ? 1 : .78)
      .selectAll("rect").data(s => s).join("rect").attr("x", d => x(d.data.y)).attr("width", x.bandwidth()).attr("y", d => y(d[1])).attr("height", d => Math.max(0, y(d[0]) - y(d[1])))
      .attr("opacity", d => projected(d.data.y) ? .6 : 1);
    const every = Math.ceil(ys.length / (f.Wd < 500 ? 5 : 12));
    ys.forEach((yv, i) => { if (i % every === 0) f.svg.append("text").attr("x", x(yv) + x.bandwidth() / 2).attr("y", f.Hh - 6).attr("text-anchor", "middle").attr("class", "ax").text(yv); });
    const xc = d3.scalePoint().domain(ys).range([x(ys[0]) + x.bandwidth() / 2, x(ys[ys.length - 1]) + x.bandwidth() / 2]);
    hover(f, xc, ys, yv => `<b>${yrLabel(yv)}</b>` + RK.map(k => `<br><i class="sw" style="background:${col(k)}"></i>${k === "customs" ? "<b>" : ""}${esc(short(RL[k].label))}: ${UNITS[u].fmt(V(k, yv))}${k === "customs" ? "</b>" : ""}`).join("")
      + (u !== "share" ? `<span class="tsub">Total: ${UNITS[u].fmt(UNITS[u].conv(totRev(yv), yv))}</span>` : ""));
    $("#rLeg").innerHTML = RV.map(r => `<span><i class="sw" style="background:${col(r.key)}"></i>${esc(r.label)}</span>`).join("");
    const c = y => rev("customs", y);
    $("#rNote").textContent = `Tariffs brought in ${fmtB(c(2024))} in fiscal 2024, ${fmtB(c(2025))} in 2025 after the tariff increases began, and ${fmtB(c(LAST))} in ${LAST}, `
      + `${(c(LAST) / totRev(LAST) * 100).toFixed(1)}% of all federal revenue. Tariffs are paid by the importing business, which often passes the cost on in prices.`
      + (RS.proj ? " CBO's projection assumes the tariffs in effect when it wrote the outlook stay in place." : "");
  }
  const LO = B.lottery;
  $("#lottery").innerHTML = `<h3>What about the lottery?</h3>
    <p>Lotteries are run by states, not Washington, so lottery money isn't in the federal budget. In fiscal ${LO.year}, state lotteries in ${LO.states} states sold <b>${fmtB(LO.sales)}</b> in tickets,
    paid <b>${fmtB(LO.prizes)}</b> in prizes and kept <b>${fmtB(LO.net)}</b> for state budgets, up from ${fmtB(LO.net_2008)} in 2008. The federal government's only share is income tax on winnings,
    which is already counted in individual income taxes above. There's no national lottery; you can try one in <a href="#sandbox">your budget</a>.</p>
    <p class="note">Source: <a href="${esc(LO.url)}" rel="noopener">U.S. Census Bureau, state lottery sales and prizes</a>. When states are added here, each state's own lottery will show up in its revenue.</p>`;

  /* ---------- the debt limit ---------- */
  const DLs = LV.debt_limit, KINDS = {raise: "Raised", temporary: "Temporary raise", extend: "Extended", suspend: "Suspended", cut: "Lowered", exempt: "Exemption", origin: "Created"};
  const date = s => new Date(s + "T12:00:00"), fmtD = s => date(s).toLocaleDateString("en-US", {month: "short", day: "numeric", year: "numeric"});
  const limPts = DLs.filter(d => d.limit != null && d.date < "2001-01-01").map(d => [date(d.date), d.limit])
    .concat(LV.debt_limit_monthly.map(([d, v]) => [date(d), v > 0 ? v : null]));
  const debtPts = Object.entries(LV.debt_total).map(([y, v]) => [date(+y < 1977 ? `${y}-06-30` : `${y}-09-30`), v]);
  const suspSpans = DLs.filter(d => d.kind === "suspend").map(d => { const s = date(d.date), nx = LV.debt_limit_monthly.find(([m, v]) => date(m) > s && v > 0); return [s, nx ? date(nx[0]) : date(DL.date)]; });
  const L = {scale: "lin", from: 1980};
  $("#lFrom").innerHTML = [1917, 1940, 1960, 1980, 2000, 2010].map(y => `<option value="${y}"${y === L.from ? " selected" : ""}>${y}</option>`).join("");
  $("#lFrom").addEventListener("change", e => { L.from = +e.target.value; drawLimit(); });
  segOn("lScale", "s", s => { L.scale = s; drawLimit(); });
  // The limit in force just before change i. After a suspension it's the level the limit was reset to (from Treasury's monthly series).
  const prevLimit = i => { for (let j = i - 1; j >= 0; j--){ const p = DLs[j];
      if (p.kind === "suspend"){ const r = LV.debt_limit_monthly.find(([m, v]) => v > 0 && date(m) > date(p.date) && date(m) <= date(DLs[i].date)); return r ? r[1] : null; }
      if (p.limit != null) return p.limit; } return null; };
  const since60 = DLs.filter(d => d.date >= "1960"), lastRaise = DLs.filter(d => d.limit != null).slice(-1)[0];
  const biggest = DLs.reduce((m, d, i) => { const pv = prevLimit(i); return d.limit != null && pv != null && d.limit - pv > (m.inc || 0) ? {d, inc: d.limit - pv} : m; }, {});
  $("#lTiles").innerHTML = [
    ["Current limit", fmtB(lastRaise.limit, 1), `Set ${fmtD(lastRaise.date)}`],
    ["Room left", fmtB(DL.room_mil / 1000, 0), `As of ${dlDate}`],
    ["Changes since 1960", since60.length, `${since60.filter(d => d.kind === "suspend").length} suspensions since 2013`],
    ["Biggest increase", fmtB(biggest.inc, 1), esc(String(biggest.d.date).slice(0, 4))],
  ].map(([l, v, s]) => `<div class="tile"><span class="lab">${l}</span><span class="val">${v}</span><span class="sub">${s}</span></div>`).join("");

  function drawLimit(){
    const el = $("#lChart"), f = frame(el, {ml: 56}), t0 = date(`${L.from}-01-01`), t1 = date("2027-01-01");
    const lp = limPts.filter(p => p[0] >= t0), prior = limPts.filter(p => p[0] < t0 && p[1] != null).slice(-1);
    if (prior.length) lp.unshift([t0, prior[0][1]]);
    lp.push([date(DL.date), DL.limit_mil / 1000]);
    const dp = debtPts.filter(p => p[0] >= t0);
    const vals = lp.map(p => p[1]).concat(dp.map(p => p[1])).filter(v => v != null && v > 0);
    const x = d3.scaleTime().domain([t0, t1]).range([f.M.l, f.Wd - f.M.r]);
    const y = (L.scale === "log" ? d3.scaleLog().domain([d3.min(vals) * .8, d3.max(vals) * 1.15]) : d3.scaleLinear().domain([0, d3.max(vals) * 1.05]).nice()).range([f.Hh - f.M.b, f.M.t]);
    yAxis(f, y, axB, L.scale === "log" ? 6 : 5);
    suspSpans.filter(([s, e]) => e > t0).forEach(([s, e]) => f.svg.append("rect").attr("x", x(Math.max(s, t0))).attr("width", Math.max(2, x(e) - x(Math.max(s, t0)))).attr("y", f.M.t).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", css("--int")).attr("opacity", .18));
    x.ticks(f.Wd < 500 ? 5 : 9).forEach(t => f.svg.append("text").attr("x", x(t)).attr("y", f.Hh - 6).attr("text-anchor", "middle").attr("class", "ax").text(t.getFullYear()));
    f.svg.append("path").attr("d", d3.line().defined(p => p[1] != null).x(p => x(p[0])).y(p => y(p[1])).curve(d3.curveStepAfter)(lp)).attr("fill", "none").attr("stroke", col("customs")).attr("stroke-width", 2);
    f.svg.append("path").attr("d", d3.line().x(p => x(p[0])).y(p => y(p[1])).curve(d3.curveMonotoneX)(dp)).attr("fill", "none").attr("stroke", css("--ink-2")).attr("stroke-width", 1.6).attr("stroke-dasharray", "4 3");
    f.svg.append("g").selectAll("circle").data(DLs.filter(d => d.limit != null && date(d.date) >= t0)).join("circle").attr("cx", d => x(date(d.date))).attr("cy", d => y(d.limit)).attr("r", 2.4).attr("fill", col("customs"));
    f.svg.append("rect").attr("x", f.M.l).attr("y", f.M.t).attr("width", f.Wd - f.M.l - f.M.r).attr("height", f.Hh - f.M.t - f.M.b).attr("fill", "transparent")
      .on("mousemove", ev => { const t = x.invert(d3.pointer(ev)[0]), ch = DLs.filter(d => date(d.date) <= t).slice(-1)[0], susp = suspSpans.find(([s, e]) => t >= s && t < e);
        const lim = limPts.filter(p => p[0] <= t).slice(-1)[0], debt = debtPts.filter(p => p[0] <= t).slice(-1)[0];
        showTip(ev, `<b>${t.getFullYear()}</b><br>Limit: ${susp ? "suspended" : lim && lim[1] != null ? fmtB(lim[1]) : "—"}<br>Total debt (fiscal ${debt ? debt[0].getFullYear() : "—"}): ${debt ? fmtB(debt[1]) : "—"}`
          + (ch ? `<span class="tsub">Last change, ${fmtD(ch.date)}: ${esc(ch.why)}</span>` : "")); }).on("mouseleave", hideTip);
    $("#lLeg").innerHTML = `<span><i class="sw" style="background:${col("customs")}"></i>Debt limit</span><span><i class="sw" style="background:${css("--ink-2")}"></i>Total debt, end of each fiscal year</span><span><i class="sw" style="background:${css("--int")};opacity:.5"></i>Suspended</span>`;
  }

  const LS = {kinds: new Set(Object.keys(KINDS)), dec: "all", q: ""};
  $("#lKinds").innerHTML = Object.entries(KINDS).map(([k, l]) => `<button type="button" class="fchip" data-k="${k}" aria-pressed="true">${l} <span class="m">${DLs.filter(d => d.kind === k).length}</span></button>`).join("");
  $("#lKinds").addEventListener("click", e => { const b = e.target.closest("[data-k]"); if (!b) return; const k = b.dataset.k; LS.kinds.has(k) ? LS.kinds.delete(k) : LS.kinds.add(k); b.setAttribute("aria-pressed", String(LS.kinds.has(k))); drawList(); });
  const decs = [...new Set(DLs.map(d => d.date.slice(0, 3) + "0"))];
  $("#lDec").innerHTML = `<option value="all">All</option>` + decs.reverse().map(d => `<option value="${d}">${d}s</option>`).join("");
  $("#lDec").addEventListener("change", e => { LS.dec = e.target.value; drawList(); });
  $("#lFind").addEventListener("input", e => { LS.q = e.target.value.trim().toLowerCase(); drawList(); });
  function drawList(){
    const rows = DLs.map((d, i) => ({d, prev: prevLimit(i)})).filter(({d}) => LS.kinds.has(d.kind) && (LS.dec === "all" || d.date.slice(0, 3) + "0" === LS.dec)
      && (!LS.q || (d.why + " " + d.law + " " + d.date).toLowerCase().includes(LS.q))).reverse();
    $("#lList").innerHTML = rows.map(({d, prev}) => {
      const amt = d.limit == null ? (d.kind === "suspend" ? "No dollar limit" : "") : fmtB(d.limit, d.limit >= 1000 ? 2 : 0);
      const delta = d.limit != null && prev != null && d.limit !== prev ? `<span class="m">${d.limit > prev ? "+" : "−"}${fmtB(Math.abs(d.limit - prev))}</span>` : "";
      return `<div class="lrow"><span class="ld">${fmtD(d.date)}</span><span class="lk k-${d.kind}">${KINDS[d.kind] || d.kind}</span><span class="la">${amt}${delta}</span><div class="lw">${esc(d.why)}<span class="m">${esc(d.law)}</span></div></div>`;
    }).join("") || `<p class="note">Nothing matches.</p>`;
    $("#lCount").textContent = `${rows.length} of ${DLs.length} changes. Before 1990 Congress often set "temporary" limits on top of a permanent one; each temporary step is listed.`;
  }

  /* ---------- your budget ---------- */
  const SF = F.filter(f => f.key !== "interest" && f.key !== "offsetting"), Y0 = LAST, SY = PY; // plan years
  const base = (k, y) => P.outlays[k][pi(y)], baseR = (k, y) => P.revenue[k][pi(y)];
  const baseDef = y => sum(RK.map(k => baseR(k, y))) - sum(FK.map(k => base(k, y)));
  const lotteryAmt = y => P.lottery.net * P.gdp[pi(y)] / P.lottery.gdp_base;
  const blank = () => ({spend: Object.fromEntries(SF.map(f => [f.key, {on: true, pct: 0}])), rev: Object.fromEntries(RK.map(k => [k, 0])), lottery: false, custom: [], tax: 0});
  const fromParty = p => { const s = blank(), pt = B.parties[p]; Object.entries(pt.spend).forEach(([k, v]) => { if (s.spend[k]) s.spend[k].pct = v; }); Object.entries(pt.rev).forEach(([k, v]) => s.rev[k] = v); return s; };
  const KEY = "yn-budget-plan-v1";
  let S, preset = "base";
  try { const saved = JSON.parse(localStorage.getItem(KEY) || "null"); if (saved && saved.plan && saved.plan.spend){ S = Object.assign(blank(), saved.plan); SF.forEach(f => { if (!S.spend[f.key]) S.spend[f.key] = {on: true, pct: 0}; }); preset = saved.preset || "edited"; } } catch (e) {}
  if (!S) S = blank();
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify({plan: S, preset})); } catch (e) {} };

  function run(plan){
    const g0 = P.gdp[pi(Y0)];
    let gap = 0; const r = {years: [Y0], debt: [P.debt[pi(Y0)]], ratio: [P.debt[pi(Y0)] / g0 * 100], def: [baseDef(Y0)], interest: [base("interest", Y0)], pool: [], custom: [], taxcut: []};
    SY.forEach(y => {
      const pool = sum(SF.filter(f => !plan.spend[f.key].on).map(f => base(f.key, y)));
      const custom = sum(plan.custom.filter(c => c.on).map(c => c.amt * P.gdp[pi(y)] / g0));
      const left = Math.max(0, pool - custom), taxcut = left * plan.tax / 100;
      const dS = sum(SF.filter(f => plan.spend[f.key].on).map(f => base(f.key, y) * plan.spend[f.key].pct / 100)) - pool + custom;
      const dR = sum(RK.map(k => baseR(k, y) * plan.rev[k] / 100)) - taxcut + (plan.lottery ? lotteryAmt(y) : 0);
      const xi = Math.max(-base("interest", y), P.rate[pi(y)] / 100 * gap);
      gap += dS - dR + xi;
      const debt = P.debt[pi(y)] + gap;
      r.years.push(y); r.debt.push(debt); r.ratio.push(debt / P.gdp[pi(y)] * 100); r.def.push(baseDef(y) - dS + dR - xi); r.interest.push(base("interest", y) + xi);
      r.pool.push(pool); r.custom.push(custom); r.taxcut.push(taxcut);
    });
    return r;
  }
  const BASE = run(blank()), PARTY = {R: run(fromParty("R")), D: run(fromParty("D"))};

  const pctTxt = v => (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v) + "%";
  function buildControls(){
    const y1 = SY[0];
    $("#sSpend").innerHTML = SF.map(f => { const s = S.spend[f.key]; return `<div class="srow${s.on ? "" : " off"}" data-k="${f.key}">
      <label class="sname"><input type="checkbox" ${s.on ? "checked" : ""} data-on="${f.key}"><i class="sw" style="background:${col(f.key)}"></i><span>${esc(short(f.label))}</span></label>
      <input type="range" min="-50" max="50" step="1" value="${s.pct}" data-pct="${f.key}" aria-label="${esc(short(f.label))}: percent change" ${s.on ? "" : "disabled"}>
      <span class="sval" id="sv-${f.key}"></span></div>`; }).join("");
    $("#sRev").innerHTML = RV.map(r => `<div class="srow" data-r="${r.key}"><label class="sname"><i class="sw" style="background:${col(r.key)}"></i><span>${esc(short(r.label))}</span></label>
      <input type="range" min="${r.key === "customs" ? -100 : -50}" max="${r.key === "customs" ? 200 : 50}" step="1" value="${S.rev[r.key]}" data-rev="${r.key}" aria-label="${esc(short(r.label))}: percent change">
      <span class="sval" id="rv-${r.key}"></span></div>`).join("");
    $("#sLottery").checked = !!S.lottery;
    $("#sLotAmt").textContent = `about ${fmtB(lotteryAmt(y1), 0)} a year, if it kept what all state lotteries keep`;
    drawCustom();
  }
  function drawCustom(){
    $("#sCustom").innerHTML = S.custom.map((c, i) => `<div class="srow custom"><label class="sname"><input type="checkbox" ${c.on ? "checked" : ""} data-con="${i}"><span>${esc(c.name)}</span></label>
      <span class="sval">${fmtB(c.amt)}/yr</span><button type="button" class="pbtn sm" data-del="${i}" aria-label="Remove ${esc(c.name)}">Remove</button></div>`).join("")
      || `<p class="note">None yet.</p>`;
  }
  function labels(){
    const y1 = SY[0];
    SF.forEach(f => { const s = S.spend[f.key], v = base(f.key, y1) * (1 + s.pct / 100);
      $("#sv-" + f.key).textContent = s.on ? `${pctTxt(s.pct)} · ${axB(v)}` : `Off · ${axB(base(f.key, y1))} to pool`;
      const row = document.querySelector(`.srow[data-k="${f.key}"]`); row.classList.toggle("off", !s.on); row.querySelector("input[type=range]").disabled = !s.on; });
    RK.forEach(k => $("#rv-" + k).textContent = `${pctTxt(S.rev[k])} · ${axB(baseR(k, y1) * (1 + S.rev[k] / 100))}`);
  }
  function markEdited(){ preset = "edited"; segSet("sPreset", "p", "__"); $("#sParty").hidden = true; }

  $("#sSpend").addEventListener("input", e => { const t = e.target;
    if (t.dataset.pct){ S.spend[t.dataset.pct].pct = +t.value; } else if (t.dataset.on){ S.spend[t.dataset.on].on = t.checked; } else return;
    markEdited(); update(); });
  $("#sRev").addEventListener("input", e => { const t = e.target; if (!t.dataset.rev) return; S.rev[t.dataset.rev] = +t.value; markEdited(); update(); });
  $("#sLottery").addEventListener("change", e => { S.lottery = e.target.checked; markEdited(); update(); });
  $("#sCustom").addEventListener("click", e => { const d = e.target.closest("[data-del]"); if (d){ S.custom.splice(+d.dataset.del, 1); drawCustom(); markEdited(); update(); } });
  $("#sCustom").addEventListener("change", e => { const t = e.target; if (t.dataset.con == null) return; S.custom[+t.dataset.con].on = t.checked; markEdited(); update(); });
  $("#sAddForm").addEventListener("submit", e => { e.preventDefault(); const n = $("#sAddName").value.trim(), a = +$("#sAddAmt").value;
    if (!n || !(a > 0)) return; S.custom.push({name: n.slice(0, 60), amt: Math.min(a, 3000), on: true}); $("#sAddName").value = ""; $("#sAddAmt").value = ""; drawCustom(); markEdited(); update(); });
  $("#sPool").addEventListener("input", e => { if (e.target.id !== "sTax") return; S.tax = +e.target.value; markEdited(); update(); });
  $("#sReset").addEventListener("click", () => { S = blank(); preset = "base"; segSet("sPreset", "p", "base"); $("#sParty").hidden = true; buildControls(); update(); });
  segOn("sPreset", "p", p => { preset = p; S = p === "base" ? blank() : fromParty(p); buildControls(); party(); update(); });
  $("#sCompare").addEventListener("change", update);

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
    const f = frame(el, {h: opt.h || 200, ml: 50}), ys = BASE.years, x = d3.scalePoint().domain(ys).range([f.M.l + 6, f.Wd - f.M.r - 6]);
    const all = series.flatMap(s => s.r[key]);
    const y = d3.scaleLinear().domain([Math.min(opt.zero ? 0 : Infinity, d3.min(all)), Math.max(opt.zero ? 0 : -Infinity, d3.max(all))]).nice().range([f.Hh - f.M.b, f.M.t]);
    yAxis(f, y, opt.ax, 4);
    series.forEach(s => f.svg.append("path").attr("d", d3.line().x((_, i) => x(ys[i])).y(v => y(v)).curve(d3.curveMonotoneX)(s.r[key]))
      .attr("fill", "none").attr("stroke", s.c).attr("stroke-width", s.w || 2).attr("stroke-dasharray", s.dash || null));
    xYears(f, x, ys);
    hover(f, x, ys, yv => `<b>FY${yv}</b>` + series.map(s => `<br><i class="sw" style="background:${s.c}"></i>${s.n}: ${opt.fmt(s.r[key][ys.indexOf(yv)])}`).join(""));
    $(leg).innerHTML = series.map(s => `<span><i class="sw" style="background:${s.c}"></i>${s.n}</span>`).join("");
  }

  let CUR = BASE;
  function update(){
    CUR = run(S); labels(); save();
    const n = CUR.years.length - 1, y1 = SY[0], yN = SY[SY.length - 1];
    // pool
    const pool = CUR.pool[0], cust = CUR.custom[0];
    $("#sPool").innerHTML = pool > 0 || cust > 0 ? `<h3>Your pool</h3>
      <p>Unchecked programs free up <b>${fmtB(pool)}</b> in FY${y1}. Your own items use <b>${fmtB(Math.min(pool, cust))}</b>${cust > pool ? `, and the other ${fmtB(cust - pool)} they cost is borrowed` : ""}.</p>
      ${pool > cust ? `<label class="stax"><span>Of the ${fmtB(pool - cust)} left: <b>${S.tax}%</b> back as tax cuts, <b>${100 - S.tax}%</b> to pay down debt</span>
      <input type="range" id="sTax" min="0" max="100" step="5" value="${S.tax}" aria-label="Share of the pool returned as tax cuts"></label>` : ""}`
      : `<h3>Your pool</h3><p class="note">Uncheck a program to move its money here. Then pay for your own items with it, cut taxes, or pay down debt.</p>`;
    // score
    const r0 = CUR.ratio[0], rN = CUR.ratio[n], bN = BASE.ratio[n], tenDef = sum(CUR.def.slice(1)), baseTen = sum(BASE.def.slice(1));
    const bal = CUR.years.find((y, i) => i > 0 && CUR.def[i] >= 0);
    // A party preset gets a plain description, not a grade: its sizes are this site's illustration, not the party's own budget.
    const verdict = preset === "R" || preset === "D" ? ["mid", `With these illustrative sizes, debt reaches ${rN.toFixed(0)}% of GDP in ${yN}, compared with ${bN.toFixed(0)}% under current law and ${r0.toFixed(0)}% today. Change any lever to make it your own plan.`]
      : rN < r0 - .05 ? ["good", `Under control: by ${yN} debt is ${r0 - rN < 1 ? "a little" : (r0 - rN).toFixed(0) + " points"} smaller as a share of the economy than today.`]
      : rN < bN - .05 ? ["mid", `Better than current law, but debt still grows faster than the economy: ${rN.toFixed(0)}% of GDP in ${yN}, up from ${r0.toFixed(0)}% today.`]
      : rN > bN + .05 ? ["bad", `Worse than current law: debt reaches ${rN.toFixed(0)}% of GDP in ${yN}, versus ${bN.toFixed(0)}% under current law.`]
      : ["mid", `This is current law: debt grows from ${r0.toFixed(0)}% of GDP today to ${bN.toFixed(0)}% in ${yN}. Try to bend that line down.`];
    $("#sScore").innerHTML = `<p class="verdict v-${verdict[0]}">${verdict[1]}${bal ? ` First balanced budget: FY${bal}.` : ""}</p><div class="tiles">` + [
      [`Debt in ${yN}`, fmtB(CUR.debt[n]), diff(CUR.debt[n] - BASE.debt[n], true)],
      [`Debt-to-GDP in ${yN}`, rN.toFixed(0) + "%", `Today ${r0.toFixed(0)}% · current law ${bN.toFixed(0)}%`],
      [`Deficits, FY${y1}–${yN}`, fmtB(-tenDef), diff(baseTen - tenDef, true)],
      [`Interest in ${yN}`, fmtB(CUR.interest[n]), diff(CUR.interest[n] - BASE.interest[n], true)],
    ].map(([l, v, s]) => `<div class="tile"><span class="lab">${l}</span><span class="val">${v}</span><span class="sub">${s}</span></div>`).join("") + `</div>`;
    sandboxChart($("#sDebt"), "#sLeg1", "debt", {ax: axB, fmt: v => fmtB(v)});
    sandboxChart($("#sRatio"), "#sLeg2", "ratio", {ax: v => v + "%", fmt: v => v.toFixed(1) + "% of GDP"});
    sandboxChart($("#sDef"), "#sLeg3", "def", {ax: axB, fmt: v => (v < 0 ? "Deficit " : "Surplus ") + fmtB(Math.abs(v)), zero: true});
  }
  function diff(d, lowerBetter){
    if (Math.abs(d) < 0.5) return "Same as current law";
    const better = lowerBetter ? d < 0 : d > 0, graded = preset !== "R" && preset !== "D";
    return `<span class="${graded ? (better ? "up" : "dn") : ""}">${fmtB(Math.abs(d))} ${d < 0 ? "less" : "more"}</span> than current law`;
  }

  /* ---------- start ---------- */
  segSet("sPreset", "p", preset === "edited" ? "__" : preset);
  buildControls(); party();
  const drawAll = () => { drawWhere(); drawTrend(); drawRev(); drawLimit(); update(); };
  drawList(); drawAll();
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { drawWhere(); drawTrend(); drawRev(); drawLimit(); update(); }, 150); });
})();
