// DriveLab joint monitor: q, omega and torque of every joint with physical and software limits,
// plus torque-speed operating points against the DC-motor envelope. Pure canvas, no libraries.
const $ = (id) => document.getElementById(id);
const LEGS = ["FL", "FR", "RL", "RR"], TYPES = ["hip", "thigh", "calf", "wheel"];
const LEGC = { FL: "#4cc2ff", FR: "#f472b6", RL: "#a3e635", RR: "#facc15" };
const COL = { q: "#4cc2ff", w: "#a3e635", tau: "#ffb347", hard: "#ff5c6c", soft: "#ffb347", pose: "#6b7888",
              target: "#dfe6ee", want: "#f87171", rated: "#f472b6", band: "rgba(76,194,255,0.18)", bandEdge: "rgba(76,194,255,0.55)" };
let info = null, L = null, last = null, windowS = 10, fit = "limits", evs = [];
const buf = [];
const fmt = (x, d = 2) => (x >= 0 ? "+" : "") + x.toFixed(d);

// ------------------------------------------------------------------ layout
function grid(id, types, kind) {
  const g = $(id);
  let h = '<div></div>' + LEGS.map((l) => `<div class="collab">${l}</div>`).join("");
  for (const ty of types) {
    h += `<div class="rowlab">${ty}</div>`;
    for (const l of LEGS) h += `<div class="p" id="${kind}_${l}_${ty}"><div class="hd"><span class="t">${l} ${ty}</span><span class="v"></span></div><canvas></canvas><div class="m"></div></div>`;
  }
  g.innerHTML = h;
}
// time-at-maximum-torque bars: built once, then only widths and numbers change (so tooltips stay put)
const HOLDC = { peak: "#3d8fe0", curve: "#e76624" };
$("gh").innerHTML = '<div></div>' + LEGS.map((l) => `<div class="collab">${l}</div>`).join("") + TYPES.map((ty) =>
  `<div class="rowlab">${ty}</div>` + LEGS.map((l) => `<div class="hc" id="hold_${l}_${ty}"><div class="hd"><span class="t">${l} ${ty}</span><span class="v">-</span></div><div class="bar"><i style="background:${HOLDC.peak}"></i><i style="background:${HOLDC.curve}"></i></div><div class="m"></div></div>`).join("")).join("");

function holdDraw(h) {
  if (!h) return;
  $("holdT").textContent = h.s.toFixed(1);
  LEGS.forEach((leg, li) => TYPES.forEach((ty, k) => {
    const i = 4 * li + k, el = $(`hold_${leg}_${ty}`), p = h.peak[i], c = h.curve[i];
    el.querySelector(".v").textContent = `${(p + c).toFixed(1)} %`;
    el.querySelectorAll(".bar i").forEach((bar, n) => {
      const v = n ? c : p;
      bar.style.display = v > 0 ? "" : "none";
      bar.style.width = `max(2px, ${v}%)`;
    });
    el.querySelector(".m").textContent = `peak ${p.toFixed(1)} · speed limit ${c.toFixed(1)}`;
    el.title = `${leg} ${ty}, peak torque ${L[i].effort.toFixed(0)} N·m, over ${h.s.toFixed(1)} s\n`
      + `at peak torque: ${p.toFixed(2)} % (${(h.s * p / 100).toFixed(2)} s)\n`
      + `at the speed limit, below peak: ${c.toFixed(2)} % (${(h.s * c / 100).toFixed(2)} s)`;
  }));
}

grid("gq", ["hip", "thigh", "calf"], "q");
grid("gw", TYPES, "w");
grid("gt", TYPES, "tau");
$("gts").innerHTML = TYPES.map((t) => `<div class="p" id="ts_${t}"><div class="hd"><span class="t">${t} motor</span></div><div class="v"></div><canvas></canvas><div class="m"></div></div>`).join("");

function size(cv) {
  const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio, 2);
  const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  return [w, h, dpr];
}

// ------------------------------------------------------------------ one time-series panel
function panel(el, o) {
  // o: {series:[{f, c, w, dash}], lines:[{v, c, dash, lab}], band:{lo:f, hi:f}, lim:[lo,hi], val, sub, alarm}
  const cv = el.querySelector("canvas");
  const [W, H, dpr] = size(cv);
  const g = cv.getContext("2d");
  g.clearRect(0, 0, W, H);
  if (!buf.length) return;
  const padL = 40 * dpr, padR = 4 * dpr, padT = 6 * dpr, padB = 5 * dpr;     // title/value above, sub-line below the canvas
  const tEnd = buf[buf.length - 1].t, t0 = tEnd - windowS;
  let i0 = buf.length - 1;
  while (i0 > 0 && buf[i0 - 1].t >= t0) i0--;
  let lo = Infinity, hi = -Infinity;
  const take = (v) => { if (Number.isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } };
  for (const s of o.series) for (let i = i0; i < buf.length; i++) take(s.f(buf[i]));
  if (fit === "limits") { (o.lim || []).forEach(take); o.lines.forEach((l) => take(l.v)); }
  if (!Number.isFinite(lo)) { lo = -1; hi = 1; }
  const span = Math.max(hi - lo, o.minSpan || 0.1);
  const mid = (hi + lo) / 2; lo = mid - span * 0.55; hi = mid + span * 0.55;
  const X = (t) => padL + ((t - t0) / windowS) * (W - padL - padR);
  const Y = (v) => padT + (1 - (v - lo) / (hi - lo)) * (H - padT - padB);
  g.font = `${11.5 * dpr}px ui-monospace,monospace`;
  // grid + ticks
  const step = nice((hi - lo) / 3);
  g.strokeStyle = "#1c2530"; g.fillStyle = "#5f6c7c"; g.lineWidth = 1;
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    g.beginPath(); g.moveTo(padL, Y(v)); g.lineTo(W - padR, Y(v)); g.stroke();
    g.fillText(tick(v, step), 2 * dpr, Y(v) + 3 * dpr);
  }
  // events
  for (const ev of evs) {
    const a = ev.t, b = ev.open ? tEnd : (ev.end ?? ev.t);
    if (b < t0 || a > tEnd) continue;
    g.globalAlpha = 0.22; g.fillStyle = ev.color;
    g.fillRect(X(Math.max(a, t0)), padT, Math.max(2 * dpr, X(b) - X(Math.max(a, t0))), H - padT - padB);
    g.globalAlpha = 1;
  }
  // available-torque band
  if (o.band) {
    g.beginPath();
    for (let i = i0; i < buf.length; i++) { const x = X(buf[i].t), y = Y(o.band.hi(buf[i])); i === i0 ? g.moveTo(x, y) : g.lineTo(x, y); }
    for (let i = buf.length - 1; i >= i0; i--) g.lineTo(X(buf[i].t), Y(o.band.lo(buf[i])));
    g.closePath(); g.fillStyle = COL.band; g.fill();
    g.strokeStyle = COL.bandEdge; g.lineWidth = dpr; g.stroke();
  }
  // limit lines (with an arrow label when off-scale)
  for (const l of o.lines) {
    if (!Number.isFinite(l.v)) continue;
    g.strokeStyle = l.c; g.lineWidth = (l.w || 1.2) * dpr; g.setLineDash(l.dash ? l.dash.map((x) => x * dpr) : []);
    if (l.v >= lo && l.v <= hi) { g.beginPath(); g.moveTo(padL, Y(l.v)); g.lineTo(W - padR, Y(l.v)); g.stroke(); }
    else { g.fillStyle = l.c; g.fillText(`${l.v > hi ? "above " : "below "}${l.v.toFixed(1)}`, W - 80 * dpr, l.v > hi ? padT + 10 * dpr : H - padB - 2 * dpr); }
    g.setLineDash([]);
  }
  // traces
  for (const s of o.series) {
    g.strokeStyle = s.c; g.lineWidth = (s.w || 1.4) * dpr; g.setLineDash(s.dash ? s.dash.map((x) => x * dpr) : []);
    g.beginPath();
    const stride = Math.max(1, Math.floor((buf.length - i0) / (W / dpr / 1.5)));
    let first = true;
    for (let i = i0; i < buf.length; i += stride) {
      const v = s.f(buf[i]); if (!Number.isFinite(v)) { first = true; continue; }
      const x = X(buf[i].t), y = Y(v); first ? g.moveTo(x, y) : g.lineTo(x, y); first = false;
    }
    g.stroke(); g.setLineDash([]);
  }
  // saturation dots
  if (o.sat) {
    g.fillStyle = COL.hard;
    for (let i = i0; i < buf.length; i++) if (o.sat(buf[i])) g.fillRect(X(buf[i].t) - dpr, Y(o.series[0].f(buf[i])) - dpr, 2.5 * dpr, 2.5 * dpr);
  }
  el.querySelector(".v").innerHTML = o.val || "";
  el.querySelector(".m").innerHTML = o.sub || "";
  el.classList.toggle("alarm", !!o.alarm);
  el.classList.toggle("warn", !o.alarm && !!o.warnf);
}
function nice(r) { const e = Math.pow(10, Math.floor(Math.log10(r || 1))); const f = r / e; return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * e; }
function tick(v, s) { return Math.abs(v) < 1e-9 ? "0" : v.toFixed(Math.max(0, -Math.floor(Math.log10(s)))); }

// ------------------------------------------------------------------ the three grids
function drawAll() {
  if (!L || !last) return;
  holdDraw(last.thold);
  LEGS.forEach((leg, li) => TYPES.forEach((ty, k) => {
    const i = 4 * li + k, J = L[i];
    // --- positions
    if (ty !== "wheel") {
      const el = $(`q_${leg}_${ty}`), q = last.q[i];
      const hard = J.q_phys, soft = J.q_soft;
      const margin = hard ? Math.min(q - hard[0], hard[1] - q) : Infinity;
      const outSoft = soft && (q < soft[0] || q > soft[1]);
      panel(el, {
        series: [{ f: (m) => m.tgt[i], c: COL.target, w: 1, dash: [4, 3] }, { f: (m) => m.q[i], c: COL.q, w: 1.6 }].reverse(),
        lines: [...(hard ? [{ v: hard[0], c: COL.hard }, { v: hard[1], c: COL.hard }] : []),
                ...(soft ? [{ v: soft[0], c: COL.soft, dash: [5, 3] }, { v: soft[1], c: COL.soft, dash: [5, 3] }] : []),
                { v: J.q_default, c: COL.pose, dash: [1, 3] }],
        lim: hard || [], minSpan: 0.2,
        val: `${fmt(q, 3)}`, sub: hard ? `to hard stop ${margin.toFixed(3)} rad` : "no hard stop",
        alarm: margin < 0.02, warnf: outSoft,
      });
    }
    // --- velocities
    {
      const el = $(`w_${leg}_${ty}`), w = last.dq[i];
      const lines = [];
      if (J.v_nl) lines.push({ v: J.v_nl, c: COL.hard }, { v: -J.v_nl, c: COL.hard });
      if (J.v_corner) lines.push({ v: J.v_corner, c: COL.hard, dash: [1, 3] }, { v: -J.v_corner, c: COL.hard, dash: [1, 3] });
      if (J.v_rated) lines.push({ v: J.v_rated, c: COL.rated }, { v: -J.v_rated, c: COL.rated });
      if (J.v_soft) J.v_soft.forEach((v) => v !== null && lines.push({ v, c: COL.soft, dash: [5, 3] }));
      const series = [{ f: (m) => m.dq[i], c: COL.w, w: 1.6 }];
      if (J.kind === "velocity") series.push({ f: (m) => m.tgt[i], c: COL.target, w: 1, dash: [4, 3] });
      const frac = J.v_nl ? Math.abs(w) / J.v_nl : 0;
      panel(el, {
        series, lines, lim: J.v_nl ? [-J.v_nl, J.v_nl] : [], minSpan: 2,
        val: `${fmt(w, 1)}`, sub: J.v_nl ? `${(100 * frac).toFixed(0)}% of no-load ${J.v_nl.toFixed(1)}` + (J.v_soft ? ` · clip ±${Math.abs(J.v_soft[1]).toFixed(0)}` : "") : "",
        alarm: frac >= 1, warnf: J.v_rated ? Math.abs(w) >= J.v_rated : frac > 0.85,
      });
    }
    // --- torques with the speed-dependent window
    {
      const el = $(`tau_${leg}_${ty}`), tau = last.tau[i], lo = last.tlo[i], hi = last.thi[i];
      const want = (m) => (m.tdes ? m.tdes[i] : m.tau[i]);
      // saturated = the request was clipped by more than 1 % of peak torque (same rule as the joint log)
      const sat = (m) => Math.abs(want(m) - m.tau[i]) > 0.01 * J.effort;
      // used = requested / what the motor can give in that direction (> 100 % = asked for more than it has)
      const w = want(last), edge = w >= 0 ? hi : lo;
      const used = Math.abs(w) < 1e-6 ? 0 : (w * edge > 1e-9 ? w / edge : Infinity);
      const usedTxt = !Number.isFinite(used) ? "unbounded (no torque available in that direction)" : used > 9.99 ? ">999%" : `${(100 * used).toFixed(0)}%`;
      panel(el, {
        series: [{ f: (m) => m.tau[i], c: COL.tau, w: 1.6 }, { f: want, c: COL.want, w: 1, dash: [3, 3] }],
        band: { lo: (m) => m.tlo[i], hi: (m) => m.thi[i] },
        lines: [{ v: J.effort, c: COL.hard }, { v: -J.effort, c: COL.hard }],
        lim: [-J.effort, J.effort], minSpan: 1, sat,
        val: `${fmt(tau, 1)}<span style="color:${COL.want};font-weight:400"> / ${fmt(w, 1)}</span>`,
        sub: `window ${lo.toFixed(1)} … ${hi.toFixed(1)} · asked ${usedTxt}`,
        alarm: sat(last), warnf: used > 0.85,
      });
    }
  }));
  TYPES.forEach((ty, k) => tsPanel(ty, k));
}

// ------------------------------------------------------------------ torque-speed diagrams
function envelope(J) {
  const vc = J.v_corner || 2 * J.v_nl, pts = [], n = J.curve ? 240 : 60;
  let hiF = (w) => { const v = Math.max(-vc, Math.min(vc, w)); return Math.min(J.sat * (1 - v / J.v_nl), J.effort); };
  let loF = (w) => { const v = Math.max(-vc, Math.min(vc, w)); return Math.max(J.sat * (-1 - v / J.v_nl), -J.effort); };
  let wmax = vc * 1.1;
  if (J.curve) {            // bench law (motor.py): curve on the driving side, flat on the braking side
    const c = J.curve, brake = c.plateau * c.reduction;
    const drive = (w) => { const s = Math.abs(w) * c.reduction; return s >= c.no_load ? 0
      : Math.max(0, Math.min(c.plateau, c.c0 - c.c1 * s - c.c2 * s * s)) * c.reduction; };
    hiF = (w) => (w >= 0 ? drive(w) : brake);
    loF = (w) => (w >= 0 ? -brake : -drive(w));
    wmax = J.v_nl * 1.15;
  }
  for (let s = 0; s <= n; s++) { const w = -wmax + (2 * wmax * s) / n; pts.push([w, hiF(w)]); }
  for (let s = n; s >= 0; s--) { const w = -wmax + (2 * wmax * s) / n; pts.push([w, loF(w)]); }
  return { pts, wmax, hiF };
}
function tsPanel(ty, k) {
  const el = $(`ts_${ty}`), cv = el.querySelector("canvas");
  const J = L[k];
  if (!J.v_nl || !J.sat) { el.querySelector(".v").textContent = "No motor curve"; return; }
  const [W, H, dpr] = size(cv), g = cv.getContext("2d");
  g.clearRect(0, 0, W, H);
  const { pts, wmax, hiF } = envelope(J);
  const tmax = J.effort * 1.15;
  const padL = 42 * dpr, padR = 6 * dpr, padT = 20 * dpr, padB = 19 * dpr;
  const X = (w) => padL + ((w + wmax) / (2 * wmax)) * (W - padL - padR);
  const Y = (t) => padT + (1 - (t + tmax) / (2 * tmax)) * (H - padT - padB);
  g.font = `${11.5 * dpr}px ui-monospace,monospace`; g.fillStyle = "#5f6c7c"; g.strokeStyle = "#1c2530";
  for (const t of [-J.effort, 0, J.effort]) { g.beginPath(); g.moveTo(padL, Y(t)); g.lineTo(W - padR, Y(t)); g.stroke(); g.fillText(t.toFixed(0), 2 * dpr, Y(t) + 3 * dpr); }
  for (const w of [-J.v_nl, 0, J.v_nl]) { g.beginPath(); g.moveTo(X(w), padT); g.lineTo(X(w), H - padB); g.stroke(); g.fillText(w.toFixed(0), X(w) - 8 * dpr, H - 3 * dpr); }
  g.beginPath(); pts.forEach(([w, t], i) => (i ? g.lineTo(X(w), Y(t)) : g.moveTo(X(w), Y(t)))); g.closePath();
  g.fillStyle = "rgba(76,194,255,0.13)"; g.fill(); g.strokeStyle = "#4cc2ff"; g.lineWidth = 1.3 * dpr;
  if (J.curve) {            // dotted = assumed; solid = the measured part (driving, positive speed, up to no-load)
    g.setLineDash([2 * dpr, 3 * dpr]); g.stroke(); g.setLineDash([]);
    g.lineWidth = 2.2 * dpr; g.beginPath();
    for (let s = 0; s <= 120; s++) { const w = (J.v_nl * s) / 120; s ? g.lineTo(X(w), Y(hiF(w))) : g.moveTo(X(w), Y(hiF(w))); }
    g.stroke();
  } else g.stroke();
  if (J.v_rated) { g.strokeStyle = COL.rated; g.setLineDash([3 * dpr, 3 * dpr]); for (const w of [-J.v_rated, J.v_rated]) { g.beginPath(); g.moveTo(X(w), padT); g.lineTo(X(w), H - padB); g.stroke(); } g.setLineDash([]); }
  g.fillStyle = "#8b98a8"; g.fillText("ω [rad/s]", W - 66 * dpr, padT - 5 * dpr); g.fillText("τ [N·m]", padL + 3 * dpr, padT - 4 * dpr);
  // trails (last 2 s) + current points
  const tEnd = buf.length ? buf[buf.length - 1].t : 0;
  let i0 = buf.length - 1;
  while (i0 > 0 && buf[i0 - 1].t >= tEnd - 2) i0--;
  const vals = [];
  LEGS.forEach((leg, li) => {
    const i = 4 * li + k;
    g.strokeStyle = LEGC[leg]; g.globalAlpha = 0.45; g.lineWidth = dpr; g.beginPath();
    const wq = (m) => (m.dqc ? m.dqc[i] : m.dq[i]);        // the speed the torque was clipped at
    for (let s = i0; s < buf.length; s++) { const x = X(wq(buf[s])), y = Y(buf[s].tau[i]); s === i0 ? g.moveTo(x, y) : g.lineTo(x, y); }
    g.stroke(); g.globalAlpha = 1;
    if (last) {
      g.fillStyle = LEGC[leg]; g.beginPath(); g.arc(X(wq(last)), Y(last.tau[i]), 3.5 * dpr, 0, 7); g.fill();
      vals.push(`<span style="color:${LEGC[leg]}">${leg} ${last.tau[i].toFixed(1)}@${wq(last).toFixed(1)}</span>`);
    }
  });
  el.querySelector(".v").innerHTML = vals.join(" ");
  el.querySelector(".m").innerHTML = J.curve
    ? `bench curve · ${J.effort.toFixed(2)} N·m up to ${J.v_corner.toFixed(2)} rad/s · zero from ${J.v_nl.toFixed(2)}`
    : `simulator law · stall ${J.sat.toFixed(0)} N·m · no-load ${J.v_nl.toFixed(2)} rad/s · corner ${J.v_corner.toFixed(1)}`;
}

// ------------------------------------------------------------------ data
function connect() {
  const es = new EventSource("/stream?hz=30");
  es.onopen = () => { $("link").textContent = "Connected"; $("link").className = "pill ok"; };
  es.onerror = () => { $("link").textContent = "Connection lost"; $("link").className = "pill bad"; };
  es.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (last && m.t + 1e-6 < last.t) buf.length = 0;
    last = m;
    if (!m.paused && (!buf.length || m.t > buf[buf.length - 1].t)) {
      buf.push({ t: m.t, q: m.q, dq: m.dq, tau: m.tau, tgt: m.tgt, tlo: m.tlo, thi: m.thi, tdes: m.tdes, dqc: m.dqc });
      if (buf.length > 30 * 50) buf.splice(0, buf.length - 30 * 50);
    }
    $("st").textContent = m.t.toFixed(1);
    $("world").textContent = m.world;
    if (m.ev) {
      const seen = new Map(evs.map((e) => [e.id, e]));
      for (const e of m.ev.open) seen.set(e.id, e);
      if (m.ev.last) seen.set(m.ev.last.id, m.ev.last);
      if (m.ev.n < evs.length) seen.clear();
      evs = [...seen.values()];
      $("evs").innerHTML = m.ev.open.map((e) => `<span style="color:${e.color};font-weight:600">${e.title}</span>`).join(" ");
    }
  };
}
$("win").onchange = (e) => (windowS = +e.target.value);
$("scLim").onclick = () => { fit = "limits"; $("scLim").classList.add("on"); $("scData").classList.remove("on"); };
$("scData").onclick = () => { fit = "data"; $("scData").classList.add("on"); $("scLim").classList.remove("on"); };
let lastDraw = 0;
function loop(now) { requestAnimationFrame(loop); if (now - lastDraw > 66) { lastDraw = now; drawAll(); } }
(async () => {
  info = await (await fetch("/info")).json();
  L = info.limits;
  $("law").textContent = "Motors: " + info.motor_text;
  connect();
  requestAnimationFrame(loop);
})();
