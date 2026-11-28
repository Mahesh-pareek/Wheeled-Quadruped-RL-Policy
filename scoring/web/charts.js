// Minimal canvas charts for DriveLab Score: line charts with limit lines and a synced time cursor, XY paths,
// and torque-speed operating-point maps (heat map + motor curves). No dependencies.

const DPR = () => Math.min(window.devicePixelRatio || 1, 2);
export const COLORS = ["#4cc2ff", "#ffb347", "#4ade80", "#c084fc", "#ff5c6c", "#facc15", "#f472b6", "#94a3b8"];
export const LEG_COLORS = { FL: "#4cc2ff", FR: "#ffb347", RL: "#4ade80", RR: "#c084fc" };

function niceTicks(lo, hi, n = 5) {
  if (!isFinite(lo) || !isFinite(hi) || lo === hi) return [lo];
  const raw = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) || raw;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}

function fmt(v) {
  const a = Math.abs(v);
  return a >= 1000 ? v.toFixed(0) : a >= 10 ? v.toFixed(0) : a >= 1 ? v.toFixed(1) : v.toFixed(2);
}

export class LineChart {
  constructor(canvas, opts = {}) {
    this.c = canvas; this.o = opts; this.series = []; this.hlines = []; this.cursor = null; this.bands = [];
    this.ro = new ResizeObserver(() => this.draw()); this.ro.observe(canvas);
    canvas.addEventListener("mousemove", (e) => { this.hover = this._xAt(e); this.draw(); });
    canvas.addEventListener("mouseleave", () => { this.hover = null; this.draw(); });
    canvas.addEventListener("click", (e) => { const x = this._xAt(e); if (x != null && this.o.onClick) this.o.onClick(x); });
  }
  set(series, hlines = [], bands = []) { this.series = series; this.hlines = hlines; this.bands = bands; this.draw(); }
  setCursor(x) { this.cursor = x; this.draw(); }
  _xAt(e) {
    if (!this.box) return null;
    const r = this.c.getBoundingClientRect(), px = e.clientX - r.left;
    const { l, w, x0, x1 } = this.box;
    if (px < l || px > l + w) return null;
    return x0 + (px - l) / w * (x1 - x0);
  }
  draw() {
    const c = this.c, d = DPR(), W = c.clientWidth, H = c.clientHeight;
    if (!W || !H) return;
    c.width = W * d; c.height = H * d;
    const g = c.getContext("2d"); g.scale(d, d); g.clearRect(0, 0, W, H);
    const l = 46, r = 10, t = 18, b = 24, w = W - l - r, h = H - t - b;
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const s of this.series) for (let i = 0; i < s.x.length; i++) {
      const xv = s.x[i], yv = s.y[i]; if (!Number.isFinite(yv) || !Number.isFinite(xv)) continue;
      if (xv < x0) x0 = xv; if (xv > x1) x1 = xv; if (yv < y0) y0 = yv; if (yv > y1) y1 = yv;
    }
    for (const hl of this.hlines) if (this.o.limitsInRange !== false) { y0 = Math.min(y0, hl.y); y1 = Math.max(y1, hl.y); }
    if (this.o.ymin != null) y0 = this.o.ymin; if (this.o.ymax != null) y1 = this.o.ymax;
    if (this.o.xmin != null) x0 = this.o.xmin; if (this.o.xmax != null) x1 = this.o.xmax;
    if (!isFinite(x0)) { g.fillStyle = "#8b98a8"; g.fillText("no data", l + 8, t + 16); return; }
    if (y0 === y1) { y0 -= 1; y1 += 1; }
    const pad = (y1 - y0) * 0.06; y0 -= pad; y1 += pad;
    if (this.o.equal) { const sx = (x1 - x0) / w, sy = (y1 - y0) / h, s = Math.max(sx, sy); const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2; x0 = cx - s * w / 2; x1 = cx + s * w / 2; y0 = cy - s * h / 2; y1 = cy + s * h / 2; }
    this.box = { l, w, x0, x1 };
    const X = (v) => l + (v - x0) / (x1 - x0) * w, Y = (v) => t + h - (v - y0) / (y1 - y0) * h;
    g.font = "10px ui-monospace,monospace"; g.strokeStyle = "#1f2833"; g.fillStyle = "#6b7888"; g.lineWidth = 1;
    for (const v of niceTicks(y0, y1)) { g.beginPath(); g.moveTo(l, Y(v)); g.lineTo(l + w, Y(v)); g.stroke(); g.fillText(fmt(v), 4, Y(v) + 3); }
    for (const v of niceTicks(x0, x1, 8)) { g.beginPath(); g.moveTo(X(v), t); g.lineTo(X(v), t + h); g.stroke(); g.fillText(fmt(v), X(v) - 8, H - 8); }
    for (const bd of this.bands) { g.fillStyle = bd.color; g.fillRect(X(bd.x0), t, X(bd.x1) - X(bd.x0), h); }
    for (const hl of this.hlines) {
      g.strokeStyle = hl.color || "#ff5c6c"; g.setLineDash(hl.dash || [5, 4]); g.beginPath(); g.moveTo(l, Y(hl.y)); g.lineTo(l + w, Y(hl.y)); g.stroke(); g.setLineDash([]);
      if (hl.label) { g.fillStyle = hl.color || "#ff5c6c"; g.fillText(hl.label, l + w - g.measureText(hl.label).width - 4, Y(hl.y) - 3); }
    }
    for (const s of this.series) {
      g.strokeStyle = s.color; g.lineWidth = s.width || 1.4; g.setLineDash(s.dash || []); g.beginPath();
      let pen = false; const step = Math.max(1, Math.floor(s.x.length / (w * 2)));
      for (let i = 0; i < s.x.length; i += step) {
        if (!Number.isFinite(s.y[i])) { pen = false; continue; }
        const px = X(s.x[i]), py = Y(s.y[i]); if (pen) g.lineTo(px, py); else { g.moveTo(px, py); pen = true; }
      }
      g.stroke(); g.setLineDash([]);
      if (s.markers) for (const m of s.markers) { g.fillStyle = m.color || s.color; g.beginPath(); g.arc(X(m.x), Y(m.y), 4, 0, 7); g.fill(); }
    }
    for (const [cx, col] of [[this.cursor, "#ffffffaa"], [this.hover, "#ffffff55"]]) {
      if (cx == null || cx < x0 || cx > x1) continue;
      g.strokeStyle = col; g.beginPath(); g.moveTo(X(cx), t); g.lineTo(X(cx), t + h); g.stroke();
    }
    const hx = this.hover ?? this.cursor;
    g.fillStyle = "#dfe6ee"; g.font = "11px system-ui";
    let lx = l + 4;
    if (this.o.title) { g.fillStyle = "#8b98a8"; g.fillText(this.o.title, l, 12); lx = l + g.measureText(this.o.title).width + 14; }
    for (const s of this.series) {
      if (!s.label) continue;
      let txt = s.label;
      if (hx != null && !this.o.equal && s.x.length) {
        let lo = 0, hi = s.x.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s.x[m] < hx) lo = m; else hi = m; }
        const v = s.y[hi]; if (Number.isFinite(v)) txt += " " + fmt(v);
      }
      g.fillStyle = s.color; g.fillRect(lx, 7, 10, 3); g.fillStyle = "#c9d3de"; g.fillText(txt, lx + 13, 12); lx += g.measureText(txt).width + 26;
    }
    if (this.o.xlabel) { g.fillStyle = "#6b7888"; g.fillText(this.o.xlabel, l + w - g.measureText(this.o.xlabel).width, t + h - 4); }
  }
}

// ---- actuator map ------------------------------------------------------------------------------------
export const MEASURED = { plateau: 38.71, c0: 53.34, c1: 0.9759, c2: 0.04997 };
export function measuredCap(w, ratio) {
  const x = Math.abs(w) * ratio;
  return ratio * Math.max(0, Math.min(MEASURED.plateau, MEASURED.c0 - MEASURED.c1 * x - MEASURED.c2 * x * x));
}
export function dcLimits(w, sat, vnl, eff) {  // organisers' DC-motor window at joint speed w
  if (!isFinite(sat) || !isFinite(vnl)) return [-eff, eff];
  const vcorner = vnl * (1 + eff / sat), vc = Math.max(-vcorner, Math.min(vcorner, w));
  return [Math.max(sat * (-1 - vc / vnl), -eff), Math.min(sat * (1 - vc / vnl), eff)];
}

export function actuatorMap(canvas, data, opts) {
  // data: {w_max, tau_max, bins, hist[tau][w], scatter[[w,tau]], tau_lim, ratio}; opts: {dc:{sat,vnl,eff}, title, kind, mode}
  const d = DPR(), W = canvas.clientWidth, H = canvas.clientHeight;
  canvas.width = W * d; canvas.height = H * d;
  const g = canvas.getContext("2d"); g.scale(d, d); g.clearRect(0, 0, W, H);
  const l = 44, r = 8, t = 36, b = 26, w = W - l - r, h = H - t - b;
  const wm = data.w_max, tm = data.tau_max, n = data.bins;
  const X = (v) => l + (v + wm) / (2 * wm) * w, Y = (v) => t + h - (v + tm) / (2 * tm) * h;
  // heat map (log scale)
  let mx = 1; for (const rowv of data.hist) for (const v of rowv) if (v > mx) mx = v;
  const cw = w / n, ch = h / n;
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const v = data.hist[j][i]; if (!v) continue;
    const a = Math.log(1 + v) / Math.log(1 + mx);
    g.fillStyle = `hsla(${200 - 160 * a}, 90%, ${30 + 35 * a}%, ${0.35 + 0.65 * a})`;
    g.fillRect(l + i * cw, t + h - (j + 1) * ch, cw + 0.5, ch + 0.5);
  }
  if (opts.mode === "scatter") { g.fillStyle = "#ffffff30"; for (const [sw, st] of data.scatter) g.fillRect(X(sw) - 0.75, Y(st) - 0.75, 1.5, 1.5); }
  // axes
  g.strokeStyle = "#2a3441"; g.lineWidth = 1; g.strokeRect(l, t, w, h);
  g.beginPath(); g.moveTo(X(0), t); g.lineTo(X(0), t + h); g.moveTo(l, Y(0)); g.lineTo(l + w, Y(0)); g.stroke();
  g.font = "10px ui-monospace,monospace"; g.fillStyle = "#6b7888";
  for (const v of niceTicks(-tm, tm, 6)) g.fillText(fmt(v), 4, Y(v) + 3);
  for (const v of niceTicks(-wm, wm, 6)) g.fillText(fmt(v), X(v) - 8, H - 10);
  g.fillText("joint speed [rad/s]", l + w - 110, H - 1); g.save(); g.translate(10, t + 60); g.rotate(-Math.PI / 2); g.restore();
  const path = (fn, col, dash, width = 1.6) => {
    g.strokeStyle = col; g.setLineDash(dash); g.lineWidth = width; g.beginPath(); let pen = false;
    for (let k = 0; k <= 240; k++) { const sw = -wm + 2 * wm * k / 240, v = fn(sw); if (v == null) { pen = false; continue; } const px = X(sw), py = Y(Math.max(-tm, Math.min(tm, v))); if (pen) g.lineTo(px, py); else { g.moveTo(px, py); pen = true; } }
    g.stroke(); g.setLineDash([]);
  };
  if (opts.kind !== "wheel") {
    // measured o40 curve: motoring quadrants (tau and w same sign)
    path((sw) => sw >= 0 ? measuredCap(sw, data.ratio) : null, "#4ade80", []);
    path((sw) => sw <= 0 ? -measuredCap(sw, data.ratio) : null, "#4ade80", []);
    // braking side: assumed +-effort clamp (no measured data)
    path((sw) => sw <= 0 ? data.tau_lim : null, "#facc15", [3, 4], 1.2);
    path((sw) => sw >= 0 ? -data.tau_lim : null, "#facc15", [3, 4], 1.2);
  }
  if (opts.dc) {
    path((sw) => dcLimits(sw, opts.dc.sat, opts.dc.vnl, opts.dc.eff)[1], "#ff5c6c", [6, 3]);
    path((sw) => dcLimits(sw, opts.dc.sat, opts.dc.vnl, opts.dc.eff)[0], "#ff5c6c", [6, 3]);
  }
  g.fillStyle = "#c9d3de"; g.font = "12px system-ui"; g.fillText(opts.title || "", l, 13);
  g.font = "10px system-ui"; let lx = l;
  for (const [txt, col] of (opts.kind !== "wheel" ? [["measured o40 (motoring)", "#4ade80"], ["braking clamp (assumed)", "#facc15"], ["evaluator DC model", "#ff5c6c"]] : [["evaluator DC model", "#ff5c6c"]])) {
    g.fillStyle = col; g.fillRect(lx, 24, 10, 3); g.fillStyle = "#8b98a8"; g.fillText(txt, lx + 13, 28); lx += g.measureText(txt).width + 24;
  }
}

export function scoreColor(s) {
  if (s == null || !isFinite(s)) return "#2a3441";
  const hue = Math.max(0, Math.min(120, s * 1.2));
  return `hsl(${hue},60%,32%)`;
}
