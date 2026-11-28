// DriveLab Score: leaderboard, scenario matrix, run viewer (3D replay + telemetry + motors + joints + safety),
// compare, evaluate, metrics guide.
import { LineChart, actuatorMap, scoreColor, COLORS, LEG_COLORS, measuredCap } from "/static/charts.js";
import { Replay } from "/static/viewer.js";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const main = $("#main");
const api = async (p, opt) => { const r = await fetch(p, opt); if (!r.ok) throw new Error(`${p}: ${r.status}`); return r; };
const J = async (p) => (await api(p)).json();
const toast = (m) => { const t = $("#toast"); t.textContent = m; t.style.display = "block"; setTimeout(() => (t.style.display = "none"), 3500); };
const f = (v, d = 2) => (v == null || !isFinite(v) ? "–" : (+v).toFixed(d));
const LEGS = ["FL", "FR", "RL", "RR"], KINDS = ["hip", "thigh", "calf", "wheel"];
const TAU_LIM = { hip: 40, thigh: 40, calf: 80, wheel: 14 }, V_ZERO = { hip: 24.3, thigh: 24.3, calf: 12.15, wheel: 45 }, V_CORNER = { hip: 9.9, thigh: 9.9, calf: 4.95, wheel: 40 }, RATIO = { hip: 1, thigh: 1, calf: 2, wheel: 1 };

// measures: label, unit, which direction is better (+1 higher, -1 lower), one-line definition
export const MEASURES = {
  t100_s: ["Time to 100 m", "s", -1, "From the command step after a 1 s standing settle"],
  v_max: ["Top speed", "m/s", 1, "Peak forward speed of the base"],
  v_avg: ["Average speed", "m/s", 1, "Distance / time over the dash"],
  drift_per_100m: ["Sideways drift", "m/100 m", -1, "Lateral offset from the straight line, per 100 m"],
  heading_change_deg: ["Heading change", "deg", -1, "Yaw change over the run on a straight command"],
  tilt_max_deg: ["Max tilt", "deg", -1, "Largest body tilt from vertical (fall = 70 deg)"],
  roll_max_deg: ["Max roll", "deg", -1, ""], pitch_max_deg: ["Max pitch", "deg", -1, ""],
  launch_pitch_deg: ["Launch pitch", "deg", -1, "Max |pitch| in the first 3 s (nose dive)"],
  one_wheel_pct: ["≤1 loaded wheel", "% time", -1, "Time with at most one wheel carrying > 20 N (PR #31 R1/R3)"],
  self_contact_ms: ["Self-contact time", "ms", -1, "Robot-robot contact, every 0.5 ms substep"],
  self_events: ["Self-contact events", "", -1, ""],
  min_clearance_mm: ["Min self clearance", "mm", 1, "Smallest gap between two robot parts (every 10th step)"],
  hard_stop_margin_rad: ["Hard-stop margin", "rad", 1, "Closest a leg joint came to its MJCF hard stop (negative = beyond)"],
  stop_hits: ["Hard-stop hits", "", -1, "Times a leg joint reached its hard stop"],
  stop_hit_speed: ["Hard-stop impact speed", "rad/s", -1, "Joint speed when hitting a hard stop"],
  outside_soft_pct: ["Outside soft limit", "% time", -1, "Training soft limit = 0.9 x range"],
  hip_abd_max_rad: ["Max hip abduction", "rad", -1, "Largest sideways leg angle (target ≤ 0.15)"],
  knee_speed_frac_zero: ["Knee speed / zero-torque speed", "×", -1, "Peak knee speed over 12.15 rad/s (motor gives 0 torque beyond)"],
  knee_over_corner_pct: ["Knee above corner speed", "% time", -1, "Knee faster than 4.95 rad/s, where torque starts to fall"],
  leg_over_zero_pct: ["Leg above zero-torque speed", "% time", -1, ""],
  thigh_tau_peak_frac: ["Thigh peak torque", "× 40 N m", -1, ""],
  knee_tau_peak_frac: ["Knee peak torque", "× 80 N m", -1, ""],
  leg_tau_rms_frac: ["Leg RMS torque", "× limit", -1, "Whole-run RMS torque of the most loaded leg joint"],
  leg_rms10s_peak_frac: ["Leg 10 s RMS torque peak", "× limit", -1, "Heat proxy: worst 10 s RMS torque of a leg joint"],
  leg_at_limit_pct: ["Leg at torque limit", "% time", -1, "|tau| ≥ 99% of 40 / 80 N m"],
  over_measured_pct: ["Above measured motor curve", "% time", -1, "Leg delivers more motoring torque than the real o40 motor can at that speed"],
  peak_over_measured: ["Worst excess over measured curve", "×", -1, "Peak |tau| / measured capability at that speed"],
  leg_braking_pct: ["Leg braking time", "% time", -1, "Back-driven (tau·w < 0): region with no measured data"],
  sign_flips_per_s: ["Torque sign flips", "/s", -1, "Chatter: torque reversals per second (gear wear, backlash)"],
  wheel_over_rated_pct: ["Wheel above rated speed", "% time", -1, "Wheel faster than 40 rad/s (no-load 45)"],
  wheel_speed_peak: ["Wheel peak speed", "rad/s", -1, ""],
  peak_power_W: ["Peak motor power", "W", -1, "Sum of positive joint power"],
  peak_brake_power_W: ["Peak braking power", "W", -1, "Power flowing back into the motors"],
  energy_per_100m_J: ["Energy per 100 m", "J", -1, "Positive mechanical work, all joints"],
  stop_time_s: ["Stop time", "s", -1, "From stop command to < 0.2 m/s"], stop_distance_m: ["Stop distance", "m", -1, ""],
  brake_pitch_max_deg: ["Braking pitch", "deg", -1, "Max |pitch| after the stop command (leg fling / nose dive)"],
  yaw_rate_track_err: ["Yaw-rate error", "rad/s", -1, "Mean |w_z - commanded| while turning"],
  turn_roll_max_deg: ["Turn roll", "deg", -1, ""], stand_drift_m: ["Standing drift", "m", -1, ""],
  lateral_track_rmse: ["Sideways-speed error", "m/s RMS", -1, "Body sideways speed vs command, 1 s after each change, near-zero forward command"],
  lateral_speed_ratio: ["Sideways speed achieved", "× command", 1, ""],
  lateral_fwd_leak: ["Forward creep while sideways", "m/s", -1, "Mean |forward speed| during sideways commands"],
  lateral_yaw_drift_deg: ["Heading drift while sideways", "deg", -1, ""],
  yaw_track_rmse: ["Yaw-rate error (spin)", "rad/s RMS", -1, "Yaw rate vs command when spinning in place"],
  spin_rate_ratio: ["Spin rate achieved", "× command", 1, ""],
  spin_pos_drift_m: ["Position drift while spinning", "m", -1, "Largest distance from the start point during spin commands"],
  stand_joint_speed_rms: ["Standing joint jitter", "rad/s", -1, "RMS leg joint speed at zero command"],
};

const state = { view: "board", policies: [], config: null, sel: { pid: null, motor: "dc", scn: null }, compare: [] };
let teardown = [];

async function refresh() { state.policies = await J("/api/policies"); }

function navigate(v) {
  state.view = v;
  const h = v === "run" && state.sel.pid ? `#run/${state.sel.pid}/${state.sel.motor}/${state.sel.scn || ""}` : `#${v}`;
  if (location.hash !== h) history.replaceState(null, "", h); for (const b of $$("#nav button")) b.classList.toggle("on", b.dataset.v === v);
  teardown.forEach((fn) => fn()); teardown = [];
  ({ board, matrix, run: runView, compare, evaluate, guide })[v]();
}
$$("#nav button").forEach((b) => (b.onclick = () => navigate(b.dataset.v)));

function chip(s, passed = true) {
  return `<span class="score" style="background:${scoreColor(s)}">${f(s, 0)}</span>${passed ? "" : ' <span class="pill bad">gate</span>'}`;
}

// ---------------------------------------------------------------- leaderboard
async function board() {
  await refresh();
  const cats = ["speed", "stability", "motors", "safety", "control", "energy"];
  const rows = state.policies.map((p) => {
    const dc = p.score?.dc, me = p.score?.measured;
    const r = (k) => p.runs[k];
    return { p, dc, me, ideal: r("dc/dash_flat_ideal"), real: r("dc/dash_flat_realistic") };
  }).sort((a, b) => (b.dc?.overall ?? -1) - (a.dc?.overall ?? -1));
  main.innerHTML = `<div class="card"><h3>Leaderboard</h3>
    <div class="dim small" style="margin-bottom:8px">Overall = mean of per-run scores (a run that fails a gate counts half). Categories are 0–100. Motor "dc" = organisers' evaluator; "measured" = the same physics with the host's measured o40 leg-motor curve.</div>
    <table><thead><tr><th>#</th><th>Policy</th><th class="num">Overall</th>${cats.map((c) => `<th class="num">${c}</th>`).join("")}
    <th class="num">Gates passed</th><th class="num">100 m ideal</th><th class="num">100 m realistic</th><th class="num">Measured-motor overall</th><th>Notes</th></tr></thead><tbody>
    ${rows.map((r, i) => `<tr class="click" data-pid="${r.p.id}"><td>${i + 1}</td><td><b>${r.p.label}</b><div class="dim small mono">${r.p.sha16}</div></td>
      <td class="num">${chip(r.dc?.overall)}</td>${cats.map((c) => `<td class="num">${chip(r.dc?.categories?.[c])}</td>`).join("")}
      <td class="num">${r.dc ? `${r.dc.passed}/${r.dc.runs}` : "–"}</td><td class="num">${f(r.ideal?.t100_s, 1)}</td><td class="num">${f(r.real?.t100_s, 1)}</td>
      <td class="num">${r.me ? chip(r.me.overall) : '<span class="dim">–</span>'}</td><td class="dim small">${r.p.notes || ""}</td></tr>`).join("")}
    </tbody></table>${rows.length ? "" : '<div class="dim">No results yet. Use <a data-go="evaluate">Evaluate</a>.</div>'}</div>`;
  $$("tr[data-pid]").forEach((tr) => (tr.onclick = () => { state.sel.pid = tr.dataset.pid; navigate("matrix"); }));
  $$("[data-go]").forEach((a) => (a.onclick = () => navigate(a.dataset.go)));
}

// ---------------------------------------------------------------- scenario matrix
async function matrix() {
  await refresh();
  const motor = state.matrixMotor || "dc";
  const scns = [...new Set(state.policies.flatMap((p) => Object.keys(p.runs).filter((k) => k.startsWith(motor + "/")).map((k) => k.split("/")[1])))];
  main.innerHTML = `<div class="card"><h3>Scenario matrix</h3>
    <div class="row" style="margin-bottom:8px"><span class="dim">Motor model</span>
      <button data-m="dc" class="${motor === "dc" ? "on" : ""}">dc (evaluator)</button><button data-m="measured" class="${motor === "measured" ? "on" : ""}">measured o40</button></div>
    <div style="overflow:auto"><table class="matrix"><thead><tr><th>Policy</th>${scns.map((s) => `<th class="small">${s.replace(/_/g, " ")}</th>`).join("")}</tr></thead><tbody>
    ${state.policies.map((p) => `<tr><td style="text-align:left"><b>${p.label}</b></td>${scns.map((s) => {
      const r = p.runs[`${motor}/${s}`]; if (!r) return "<td class='dim'>–</td>";
      const sub = r.end === "fall" ? '<span style="color:var(--bad)">FALL</span>' : r.t100_s ? `${f(r.t100_s, 1)} s` : r.end;
      return `<td class="click" data-run="${p.id}|${motor}|${s}" style="cursor:pointer">${chip(r.overall, r.passed)}<div class="small dim">${sub}</div></td>`;
    }).join("")}</tr>`).join("")}</tbody></table></div></div>`;
  $$("[data-m]").forEach((b) => (b.onclick = () => { state.matrixMotor = b.dataset.m; matrix(); }));
  $$("[data-run]").forEach((td) => (td.onclick = () => { const [pid, m, s] = td.dataset.run.split("|"); Object.assign(state.sel, { pid, motor: m, scn: s }); navigate("run"); }));
}

// ---------------------------------------------------------------- run viewer
async function loadRun(pid, motor, scn) {
  const base = `/api/run/${pid}/${motor}/${scn}`;
  const [meta, metrics, score, ts, act, scene] = await Promise.all(["meta", "metrics", "score", "timeseries", "actuator", "scene"].map((w) => J(`${base}/${w}`)));
  const replay = await (await api(`${base}/replay`)).arrayBuffer();
  return { meta, metrics, score, ts, act, scene, replay };
}

async function runView() {
  await refresh();
  if (!state.policies.length) { main.innerHTML = '<div class="card dim">No results yet.</div>'; return; }
  const s = state.sel;
  if (!s.pid || !state.policies.find((p) => p.id === s.pid)) s.pid = state.policies[0].id;
  const pol = state.policies.find((p) => p.id === s.pid);
  const keys = Object.keys(pol.runs);
  if (!s.scn || !pol.runs[`${s.motor}/${s.scn}`]) { const k = keys.find((x) => x.endsWith("dash_flat_ideal")) || keys[0]; [s.motor, s.scn] = k.split("/"); }
  main.innerHTML = `<div class="row" style="margin-bottom:10px">
      <select id="selP">${state.policies.map((p) => `<option value="${p.id}" ${p.id === s.pid ? "selected" : ""}>${p.label}</option>`).join("")}</select>
      <select id="selR">${keys.map((k) => `<option value="${k}" ${k === `${s.motor}/${s.scn}` ? "selected" : ""}>${k}</option>`).join("")}</select>
      <button id="addCmp">+ add to compare</button><span id="runTitle" class="dim"></span></div>
    <div class="row"><div class="grow" style="flex:1.15;min-width:520px">
      <div id="view3d"><canvas id="c3d"></canvas><div id="hud"></div><div id="evbanner"></div>
        <div id="cams">${["chase", "side", "front", "top", "close", "trackside", "orbit"].map((c) => `<button data-cam="${c}" class="${c === "chase" ? "on" : ""}">${c}</button>`).join("")}</div></div>
      <div id="player"><button id="play">▶</button><select id="spd"><option>0.25</option><option>0.5</option><option selected>1</option><option>2</option><option>4</option></select>
        <input type="range" id="scrub" min="0" max="1" value="0"><span id="tlbl" class="mono small">0.00 s</span></div>
      <div id="timeline"></div><div class="legend"><span><i style="background:#ff5c6c"></i>self-contact</span><span><i style="background:#facc15"></i>max tilt</span><span><i style="background:#c084fc"></i>stop command</span><span><i style="background:#4ade80"></i>finish</span></div>
      <div class="card" style="margin-top:10px"><h3>Score</h3><div id="scorebox"></div></div>
    </div>
    <div class="grow" style="min-width:520px">
      <div class="tabs">${["Telemetry", "Motors", "Joints", "Safety", "Raw"].map((t, i) => `<button data-tab="${t}" class="${i === 0 ? "on" : ""}">${t}</button>`).join("")}</div>
      <div id="tabbox"></div></div></div>`;
  $("#selP").onchange = (e) => { s.pid = e.target.value; s.scn = null; navigate("run"); };
  $("#selR").onchange = (e) => { [s.motor, s.scn] = e.target.value.split("/"); navigate("run"); };
  const R = await loadRun(s.pid, s.motor, s.scn);
  $("#addCmp").onclick = () => { if (state.compare.length >= 4) state.compare.shift(); state.compare.push({ pid: s.pid, motor: s.motor, scn: s.scn, label: `${pol.label} · ${s.motor}/${s.scn}` }); toast(`Added to compare (${state.compare.length}/4)`); };
  $("#runTitle").textContent = `${R.meta.scenario.name} · ${R.meta.world_key} · realism ${R.meta.scenario.realism} · motor ${R.meta.motor} · ${R.meta.end_reason} · ${R.meta.frames} steps`;
  const dt = R.meta.dt, T = R.ts.t, n = R.meta.frames;
  // 3D
  const rep = new Replay($("#c3d"));
  await rep.load(R.meta.world_key, R.scene, R.replay);
  $$("[data-cam]").forEach((b) => (b.onclick = () => { $$("[data-cam]").forEach((x) => x.classList.remove("on")); b.classList.add("on"); rep.setCam(b.dataset.cam); }));
  const scrub = $("#scrub"); scrub.max = n - 1;
  const charts = [];
  let frame = 0, playing = false, lastT = performance.now();
  const sc = R.metrics.monitor.self_collision;
  const marks = [];
  for (const ev of sc.events) marks.push([ev.onset_s, "#ff5c6c", `self-contact ${ev.pair}`]);
  const tiltArr = R.ts.tilt_deg; let im = 0; tiltArr.forEach((v, i) => { if (v > tiltArr[im]) im = i; }); marks.push([T[im], "#facc15", `max tilt ${f(tiltArr[im], 1)}°`]);
  if (R.metrics.scenario.stop_cmd_s != null) marks.push([R.metrics.scenario.stop_cmd_s, "#c084fc", "stop command"]);
  if (R.metrics.end_reason === "finish") marks.push([T[T.length - 1], "#4ade80", "100 m"]);
  $("#timeline").innerHTML = marks.map(([t, c, l]) => `<i title="${l} @ ${f(t)} s" data-t="${t}" style="left:${(100 * t) / Math.max(T[T.length - 1], 1e-3)}%;background:${c};cursor:pointer"></i>`).join("");
  $$("#timeline i").forEach((m) => (m.onclick = () => setFrame(+m.dataset.t / dt)));
  function setFrame(i) {
    frame = Math.max(0, Math.min(n - 1, i)); rep.setFrame(frame); scrub.value = Math.round(frame);
    const k = Math.round(frame), t = T[k] ?? k * dt; $("#tlbl").textContent = `${f(t)} s`;
    const ev = sc.events.find((e) => t >= e.onset_s - 0.02 && t <= (e.end_s ?? e.onset_s) + 0.02);
    $("#evbanner").style.display = ev ? "block" : "none"; if (ev) $("#evbanner").textContent = `SELF-CONTACT ${ev.pair}`;
    $("#hud").innerHTML = `<div class="big">${f(R.ts.v_fwd[k], 2)} <span class="small dim">m/s</span></div>
      cmd ${f(R.ts.cmd_vx[k], 1)} m/s · w ${f(R.ts.cmd_wz[k], 1)}<br>x ${f(R.ts.x[k], 1)} m · y ${f(R.ts.y[k], 2)} m<br>
      roll ${f(R.ts.roll_deg[k], 1)}° · pitch ${f(R.ts.pitch_deg[k], 1)}°<br>tilt ${f(R.ts.tilt_deg[k], 1)}°`;
    charts.forEach((c) => c.setCursor(t));
  }
  scrub.oninput = () => { playing = false; $("#play").textContent = "▶"; setFrame(+scrub.value); };
  $("#play").onclick = () => { playing = !playing; $("#play").textContent = playing ? "❚❚" : "▶"; if (frame >= n - 1) frame = 0; lastT = performance.now(); };
  const tick = (now) => {
    if (!alive) return;
    if (playing) { frame += ((now - lastT) / 1000) * +$("#spd").value / dt; if (frame >= n - 1) { frame = n - 1; playing = false; $("#play").textContent = "▶"; } setFrame(frame); }
    lastT = now; requestAnimationFrame(tick);
  };
  let alive = true; teardown.push(() => (alive = false)); requestAnimationFrame(tick);
  window.onkeydown = (e) => { if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return; if (e.code === "Space") { e.preventDefault(); $("#play").click(); } if (e.code === "ArrowRight") setFrame(frame + 5); if (e.code === "ArrowLeft") setFrame(frame - 5); };
  teardown.push(() => (window.onkeydown = null));
  const onClickT = (t) => setFrame(t / dt);
  scoreBox($("#scorebox"), R.score);
  // tabs
  const tabs = { Telemetry: telemetry, Motors: motors, Joints: joints, Safety: safety, Raw: raw };
  const showTab = (name) => { state.tab = name; $$("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === name)); charts.length = 0; tabs[name]($("#tabbox"), R, charts, onClickT); setFrame(frame); };
  $$("[data-tab]").forEach((b) => (b.onclick = () => showTab(b.dataset.tab)));
  showTab(tabs[state.tab] ? state.tab : "Telemetry");
}

function scoreBox(el, S) {
  const m = S.measures;
  el.innerHTML = `<div class="row"><div style="text-align:center;min-width:120px"><div style="font-size:42px;font-weight:700">${f(S.overall_gated, 0)}</div>
      <div>${S.passed ? '<span class="pill ok">all gates passed</span>' : '<span class="pill bad">gate failed (score halved)</span>'}</div>
      <div class="dim small">raw ${f(S.overall, 1)}</div></div>
    <div class="grow">${S.gates.map((g) => `<div class="gate"><span>${g.ok ? "✅" : "❌"} ${g.name} <span class="dim small">${g.why}</span></span><span class="mono">${typeof g.value === "boolean" ? (g.value ? "yes" : "no") : f(g.value, 2)}</span></div>`).join("")}</div></div>
    <div style="margin-top:10px">${Object.entries(S.categories).map(([c, v]) => `<details><summary style="cursor:pointer;display:flex;gap:10px;align-items:center;padding:3px 0">
      <span style="width:80px">${c}</span><div class="bar grow"><i style="width:${v.score}%;background:${scoreColor(v.score)}"></i></div><span class="mono" style="width:36px;text-align:right">${f(v.score, 0)}</span></summary>
      <table class="small">${v.parts.map((p) => `<tr><td>${MEASURES[p.measure]?.[0] || p.measure}</td><td class="num">${f(p.value, 3)} ${MEASURES[p.measure]?.[1] || ""}</td><td class="num dim">0 at ${p.bad} · 100 at ${p.good}</td><td class="num">${chip(p.score)}</td></tr>`).join("")}</table></details>`).join("")}</div>`;
}

function chartCard(parent, title, cls = "") {
  const d = document.createElement("div"); d.className = "card"; d.innerHTML = `<h3>${title}</h3><canvas class="chart ${cls}"></canvas>`; parent.appendChild(d); return $("canvas", d);
}

function telemetry(el, R, charts, onClick) {
  el.innerHTML = ""; const t = R.ts.t;
  const mk = (title, series, hl = [], o = {}, cls = "") => { const c = new LineChart(chartCard(el, title, cls), { onClick, xlabel: "t [s]", ...o }); c.set(series, hl); charts.push(c); return c; };
  mk("Forward speed vs command [m/s]", [{ x: t, y: R.ts.vx_b, color: COLORS[0], label: "body forward" }, { x: t, y: R.ts.v_fwd, color: COLORS[2], width: 1, label: "along start heading" }, { x: t, y: R.ts.cmd_vx, color: COLORS[1], dash: [5, 4], label: "cmd" }]);
  mk("Attitude [deg]", [{ x: t, y: R.ts.roll_deg, color: COLORS[0], label: "roll" }, { x: t, y: R.ts.pitch_deg, color: COLORS[1], label: "pitch (+ nose down)" }, { x: t, y: R.ts.tilt_deg, color: COLORS[4], label: "tilt" }], [{ y: 70, label: "fall 70°" }, { y: -70 }], { limitsInRange: false });
  mk("Yaw rate vs command [rad/s]", [{ x: t, y: R.ts.wz_b, color: COLORS[0], label: "w_z" }, { x: t, y: R.ts.cmd_wz, color: COLORS[1], dash: [5, 4], label: "cmd" }]);
  const ld = R.ts.load; mk("Wheel loads [N] (20 N = 'loaded')", LEGS.map((l, i) => ({ x: t, y: ld.map((r) => r[i]), color: LEG_COLORS[l], label: l })), [{ y: 20, color: "#facc15", label: "20 N" }]);
  mk("Base height [m] and power [kW]", [{ x: t, y: R.ts.z, color: COLORS[2], label: "z" }, { x: t, y: R.ts.p_mech_W.map((p) => p / 1000), color: COLORS[3], label: "P mech" }]);
  const pc = new LineChart(chartCard(el, "Path, top view [m] (equal axes)", "tall"), { equal: true, xlabel: "x along spawn heading" });
  pc.set([{ x: R.ts.x, y: R.ts.y, color: COLORS[0], label: "path" }]);
}

function motors(el, R, charts, onClick) {
  const lim = Object.fromEntries(R.meta.limits.map((L) => [L.name, L]));
  el.innerHTML = `<div class="card"><h3>Actuator graphs: torque–speed operating points (all four legs, every 0.5 ms)</h3>
    <div class="row small" style="margin-bottom:6px"><button data-am="heat" class="on">heat map</button><button data-am="scatter">+ points</button>
    <span class="dim">Green: measured o40 motoring curve (the real motor). Yellow: braking clamp (assumed, no data). Red: organisers' DC model (what the evaluator allows). Points outside green = torque the real motor cannot give.</span></div>
    <div class="grid2" id="amaps">${KINDS.map((k) => `<canvas class="chart tall" data-k="${k}"></canvas>`).join("")}</div></div>
    <div class="card"><h3>Joint motor table</h3><div style="overflow:auto"><table class="small" id="jt"></table></div></div>
    <div class="card"><h3>Time series</h3><div class="row small" style="margin-bottom:6px">${KINDS.map((k, i) => `<button data-tk="${k}" class="${i === 1 ? "on" : ""}">${k}</button>`).join("")}</div><div id="tsbox"></div></div>`;
  let mode = "heat";
  const drawMaps = () => $$("#amaps canvas").forEach((c) => {
    const k = c.dataset.k, L = lim[`FL_${k}`] || {};
    const j = R.metrics.monitor.joints, peak = Math.max(...LEGS.map((l) => j[`${l}_${k}`].tau_peak)), om = k !== "wheel" ? Math.max(...LEGS.map((l) => j[`${l}_${k}`].over_measured_pct)) : null;
    actuatorMap(c, R.act[k], { kind: k, mode, dc: { sat: L.sat, vnl: L.v_nl, eff: L.effort }, title: `${k} · peak ${f(peak, 1)} / ${TAU_LIM[k]} N m${om != null ? ` · above measured ${f(om, 2)}%` : ""}` });
  });
  requestAnimationFrame(drawMaps);
  const ro = new ResizeObserver(drawMaps); $$("#amaps canvas").forEach((c) => ro.observe(c));
  $$("[data-am]").forEach((b) => (b.onclick = () => { mode = b.dataset.am; $$("[data-am]").forEach((x) => x.classList.toggle("on", x === b)); drawMaps(); }));
  const cols = [["tau_peak", "peak τ [N m]", 1], ["tau_peak_frac", "peak/limit", 2], ["tau_rms", "RMS τ", 1], ["tau_rms10s_peak", "10 s RMS peak", 1], ["at_limit_pct", "at limit %", 2], ["over_measured_pct", "above measured %", 2], ["peak_over_measured", "worst/measured", 2], ["speed_peak", "peak ω [rad/s]", 1], ["speed_peak_frac_corner", "ω/corner", 2], ["speed_peak_frac_zero", "ω/zero-torque", 2], ["over_corner_pct", "above corner %", 1], ["motoring_pct", "motoring %", 0], ["braking_pct", "braking %", 0], ["sign_flips_per_s", "flips/s", 1], ["energy_motor_J", "energy J", 0]];
  const jj = R.metrics.monitor.joints;
  $("#jt").innerHTML = `<thead><tr><th>joint</th>${cols.map((c) => `<th class="num">${c[1]}</th>`).join("")}</tr></thead><tbody>${Object.entries(jj).map(([nm, v]) => `<tr><td>${nm}</td>${cols.map(([k, , d]) => {
    const x = v[k]; const bad = (k === "tau_peak_frac" && x >= 0.99) || (k === "over_measured_pct" && x > 1) || (k === "speed_peak_frac_zero" && x > 0.95);
    return `<td class="num" style="${bad ? "color:var(--bad)" : ""}">${f(x, d)}</td>`;
  }).join("")}</tr>`).join("")}</tbody>`;
  const tsFor = (k) => {
    const box = $("#tsbox"); box.innerHTML = ""; charts.length = 0; const t = R.ts.t, J0 = KINDS.indexOf(k);
    const idx = LEGS.map((_, li) => li * 4 + J0);
    const c1 = new LineChart(chartCard(box, `${k} torque [N m] (dashed: what the measured motor can give at that speed)`), { onClick, xlabel: "t [s]" });
    const s1 = LEGS.map((l, li) => ({ x: t, y: R.ts.tau.map((r) => r[idx[li]]), color: LEG_COLORS[l], label: l }));
    if (k !== "wheel") s1.push({ x: t, y: R.ts.dq.map((r) => measuredCap(r[idx[0]], RATIO[k])), color: "#4ade8088", dash: [3, 3], label: "FL measured cap" });
    c1.set(s1, [{ y: TAU_LIM[k], label: `${TAU_LIM[k]} N m` }, { y: -TAU_LIM[k] }]); charts.push(c1);
    const c2 = new LineChart(chartCard(box, `${k} speed [rad/s]`), { onClick, xlabel: "t [s]" });
    c2.set(LEGS.map((l, li) => ({ x: t, y: R.ts.dq.map((r) => r[idx[li]]), color: LEG_COLORS[l], label: l })), [{ y: V_ZERO[k], label: "zero torque" }, { y: -V_ZERO[k] }, { y: V_CORNER[k], color: "#facc15", label: "corner" }, { y: -V_CORNER[k], color: "#facc15" }]); charts.push(c2);
  };
  $$("[data-tk]").forEach((b) => (b.onclick = () => { $$("[data-tk]").forEach((x) => x.classList.toggle("on", x === b)); tsFor(b.dataset.tk); }));
  tsFor("thigh");
}

function joints(el, R, charts, onClick) {
  const lim = Object.fromEntries(R.meta.limits.map((L) => [L.name, L]));
  el.innerHTML = `<div class="tabs small">${KINDS.slice(0, 3).map((k, i) => `<button data-jk="${k}" class="${i === 2 ? "on" : ""}">${k}</button>`).join("")}</div><div id="jbox"></div>
    <div class="card"><h3>Angle margins</h3><table class="small" id="jm"></table></div>`;
  const jj = R.metrics.monitor.joints;
  $("#jm").innerHTML = `<thead><tr><th>joint</th><th class="num">min</th><th class="num">max</th><th class="num">hard range</th><th class="num">margin to hard stop</th><th class="num">stop hits</th><th class="num">hit speed</th><th class="num">outside soft %</th></tr></thead><tbody>${Object.entries(jj).filter(([, v]) => v.kind !== "wheel").map(([nm, v]) => {
    const L = lim[nm]; return `<tr><td>${nm}</td><td class="num">${f(v.q_min, 3)}</td><td class="num">${f(v.q_max, 3)}</td><td class="num dim">${L.q_phys ? `${f(L.q_phys[0], 2)} … ${f(L.q_phys[1], 2)}` : "–"}</td>
      <td class="num" style="${v.margin_hard_rad < 0 ? "color:var(--bad)" : ""}">${f(v.margin_hard_rad, 3)}</td><td class="num">${v.stop_hits}</td><td class="num">${f(v.stop_hit_speed, 2)}</td><td class="num">${f(v.outside_soft_pct, 2)}</td></tr>`;
  }).join("")}</tbody>`;
  const show = (k) => {
    const box = $("#jbox"); box.innerHTML = ""; charts.length = 0; const t = R.ts.t, J0 = KINDS.indexOf(k), L = lim[`FL_${k}`];
    const c = new LineChart(chartCard(box, `${k} angle [rad] vs hard stops (red) and soft limits (yellow)`, "tall"), { onClick, xlabel: "t [s]" });
    const hl = L.q_phys ? [{ y: L.q_phys[0], label: "hard" }, { y: L.q_phys[1] }, { y: L.q_soft[0], color: "#facc15", label: "soft" }, { y: L.q_soft[1], color: "#facc15" }] : [];
    c.set(LEGS.map((l, li) => ({ x: t, y: R.ts.q.map((r) => r[li * 4 + J0]), color: LEG_COLORS[l], label: l })), hl); charts.push(c);
    const c2 = new LineChart(chartCard(box, `${k} target vs actual (FL) [rad]`), { onClick, xlabel: "t [s]" });
    c2.set([{ x: t, y: R.ts.q.map((r) => r[J0]), color: COLORS[0], label: "q" }, { x: t, y: R.ts.tgt.map((r) => r[J0]), color: COLORS[1], dash: [4, 3], label: "target" }]); charts.push(c2);
  };
  $$("[data-jk]").forEach((b) => (b.onclick = () => { $$("[data-jk]").forEach((x) => x.classList.toggle("on", x === b)); show(b.dataset.jk); }));
  show("calf");
}

function safety(el, R) {
  const sc = R.metrics.monitor.self_collision, m = R.score.measures, sup = R.metrics.monitor.support;
  el.innerHTML = `<div class="card"><h3>Safety summary</h3><div class="kv">
    <span class="k">end</span><span>${R.metrics.end_reason}</span><span class="k">max tilt</span><span>${f(m.tilt_max_deg, 1)}° (fall at 70°)</span>
    <span class="k">self-contact</span><span>${f(sc.contact_time_ms, 1)} ms in ${sc.events.length} events, max depth ${f(sc.max_penetration_mm, 2)} mm, max force ${f(sc.max_force_N, 0)} N</span>
    <span class="k">min self clearance</span><span>${f(sc.min_clearance_mm, 1)} mm (${sc.min_clearance_pair || "–"})</span>
    <span class="k">≤1 loaded wheel</span><span>${f(sup.one_wheel_pct, 1)}% · ≤2: ${f(sup.two_or_less_pct, 1)}% · airborne ${f(sup.airborne_pct, 1)}%</span>
    <span class="k">hard-stop hits</span><span>${m.stop_hits} (worst impact ${f(m.stop_hit_speed, 2)} rad/s, margin ${f(m.hard_stop_margin_rad, 3)} rad)</span>
    <span class="k">hip abduction</span><span>${f(m.hip_abd_max_rad, 3)} rad (target ≤ 0.15)</span>
    <span class="k">peak power</span><span>${f(m.peak_power_W, 0)} W motoring · ${f(m.peak_brake_power_W, 0)} W braking</span></div></div>
    <div class="card"><h3>Self-contact events</h3>${sc.events.length ? `<table class="small"><tr><th>onset [s]</th><th>end [s]</th><th>parts</th></tr>${sc.events.map((e) => `<tr><td class="num">${f(e.onset_s, 3)}</td><td class="num">${f(e.end_s, 3)}</td><td>${e.pair}</td></tr>`).join("")}</table>` : '<span class="dim">none</span>'}
    ${Object.keys(sc.pairs).length ? `<h3 style="margin-top:10px">Pairs (substeps in contact)</h3><table class="small">${Object.entries(sc.pairs).map(([k, v]) => `<tr><td>${k}</td><td class="num">${v}</td></tr>`).join("")}</table>` : ""}</div>`;
}

function raw(el, R) { el.innerHTML = `<div class="card"><h3>metrics.json</h3><pre>${JSON.stringify(R.metrics, null, 1).slice(0, 60000)}</pre></div>`; }

// ---------------------------------------------------------------- compare
async function compare() {
  await refresh();
  const opts = state.policies.flatMap((p) => Object.keys(p.runs).map((k) => ({ v: `${p.id}|${k}`, l: `${p.label} · ${k}` })));
  main.innerHTML = `<div class="card"><h3>Compare up to 4 runs</h3><div class="row">${[0, 1, 2, 3].map((i) => `<select data-ci="${i}"><option value="">–</option>${opts.map((o) => `<option value="${o.v}">${o.l}</option>`).join("")}</select>`).join("")}
    <button id="cmpGo" class="primary">Compare</button></div><div class="dim small" style="margin-top:6px">Tip: compare the same policy with motor "dc" vs "measured" to see how much it relies on torque the real motor does not have.</div></div><div id="cmpBox"></div>`;
  state.compare.forEach((c, i) => { const sel = $(`[data-ci="${i}"]`); sel.value = `${c.pid}|${c.motor}/${c.scn}`; });
  $("#cmpGo").onclick = async () => {
    const picks = $$("[data-ci]").map((s) => s.value).filter(Boolean);
    if (picks.length < 2) return toast("Pick at least two runs");
    const runs = await Promise.all(picks.map(async (v) => { const [pid, k] = v.split("|"); const [motor, scn] = k.split("/"); const R = await loadRun(pid, motor, scn); R.label = opts.find((o) => o.v === v).l; return R; }));
    const box = $("#cmpBox"); const keys = Object.keys(MEASURES).filter((k) => runs.some((r) => r.score.measures[k] != null));
    const row = (k) => {
      const vals = runs.map((r) => r.score.measures[k]); const dir = MEASURES[k][2];
      const nums = vals.filter((v) => typeof v === "number" && isFinite(v)); const best = nums.length ? (dir > 0 ? Math.max(...nums) : Math.min(...nums)) : null;
      return `<tr><td>${MEASURES[k][0]} <span class="dim small">${MEASURES[k][1]}</span></td>${vals.map((v) => `<td class="num" style="${v === best && nums.length > 1 ? "color:var(--ok);font-weight:700" : ""}">${f(v, 3)}</td>`).join("")}</tr>`;
    };
    box.innerHTML = `<div class="card"><h3>Scores and measures (green = best)</h3><div style="overflow:auto"><table class="small"><thead><tr><th>measure</th>${runs.map((r) => `<th class="num">${r.label}</th>`).join("")}</tr></thead><tbody>
      <tr><td><b>overall</b></td>${runs.map((r) => `<td class="num">${chip(r.score.overall_gated, r.score.passed)}</td>`).join("")}</tr>
      ${["speed", "stability", "motors", "safety", "control", "energy"].map((c) => `<tr><td>${c}</td>${runs.map((r) => `<td class="num">${chip(r.score.categories[c]?.score)}</td>`).join("")}</tr>`).join("")}
      ${keys.map(row).join("")}</tbody></table></div></div><div class="grid2" id="cmpCharts"></div>
      <div class="card"><h3>Actuator graphs</h3><div class="row small" style="margin-bottom:6px">${KINDS.map((k, i) => `<button data-ck="${k}" class="${i === 1 ? "on" : ""}">${k}</button>`).join("")}</div><div class="grid4" id="cmpMaps"></div></div>`;
    const cc = $("#cmpCharts");
    const ov = (title, key, o = {}) => { const c = new LineChart(chartCard(cc, title), { xlabel: "t [s]", ...o }); c.set(runs.map((r, i) => ({ x: r.ts.t, y: r.ts[key], color: COLORS[i], label: r.label.split(" · ")[0] + ` (${i + 1})` }))); };
    ov("Forward speed [m/s]", "v_fwd"); ov("Tilt [deg]", "tilt_deg"); ov("Pitch [deg]", "pitch_deg"); ov("Roll [deg]", "roll_deg");
    const pc = new LineChart(chartCard(cc, "Path top view [m]"), { equal: true }); pc.set(runs.map((r, i) => ({ x: r.ts.x, y: r.ts.y, color: COLORS[i], label: `${i + 1}` })));
    const drawK = (k) => {
      const mb = $("#cmpMaps"); mb.innerHTML = runs.map((_, i) => `<canvas class="chart tall" data-i="${i}"></canvas>`).join("");
      requestAnimationFrame(() => $$("#cmpMaps canvas").forEach((c) => { const r = runs[+c.dataset.i], L = r.meta.limits.find((x) => x.name === `FL_${k}`) || {}; actuatorMap(c, r.act[k], { kind: k, mode: "heat", dc: { sat: L.sat, vnl: L.v_nl, eff: L.effort }, title: `${+c.dataset.i + 1}: ${r.label}`.slice(0, 60) }); }));
    };
    $$("[data-ck]").forEach((b) => (b.onclick = () => { $$("[data-ck]").forEach((x) => x.classList.toggle("on", x === b)); drawK(b.dataset.ck); }));
    drawK("thigh");
  };
  if (state.compare.length >= 2) $("#cmpGo").click();
}

// ---------------------------------------------------------------- evaluate
async function evaluate() {
  state.config = state.config || (await J("/api/config"));
  const suites = state.config.suites;
  main.innerHTML = `<div class="card"><h3>Evaluate a policy</h3><div class="row">
      <label class="grow">final.pt path (deploy.yaml must sit next to it)<br><input id="evP" style="width:100%" placeholder="C:\\...\\submission\\final.pt"></label>
      <label>Label<br><input id="evL" placeholder="stride-cpg-v1"></label>
      <label>Suite<br><select id="evS">${Object.entries(suites).map(([k, v]) => `<option value="${k}" ${k === "quick" ? "selected" : ""}>${k} (${v.length})</option>`).join("")}</select></label>
      <label>Motor model<br><select id="evM"><option value="dc">dc (evaluator)</option><option value="measured">measured o40</option><option value="both">both</option></select></label>
      <label class="grow">Notes<br><input id="evN" style="width:100%"></label>
      <div><br><button id="evGo" class="primary">Run</button></div></div>
      <div class="dim small" style="margin-top:6px">Runs one scenario at a time in the background (about 30 s – 1 min each on the laptop). Finished scenarios are skipped, so you can re-run to resume.</div></div>
    <div class="card"><h3>Suites</h3>${Object.entries(suites).map(([k, v]) => `<div class="small"><b>${k}</b>: <span class="dim">${v.join(", ")}</span></div>`).join("")}</div>
    <div class="card"><h3>Jobs</h3><div id="jobs" class="dim">none</div></div>`;
  $("#evGo").onclick = async () => {
    const body = { policy: $("#evP").value, label: $("#evL").value, suite: $("#evS").value, motor: $("#evM").value, notes: $("#evN").value };
    const r = await fetch("/api/evaluate", { method: "POST", body: JSON.stringify(body) }); const j = await r.json();
    toast(j.error || `Queued job ${j.id}`); poll();
  };
  const poll = async () => {
    const jobs = await J("/api/jobs");
    $("#jobs").innerHTML = jobs.length ? jobs.map((j) => { const p = j.progress || {}; const pct = p.total ? (100 * p.done) / p.total : 0;
      return `<div style="margin-bottom:10px"><b>${j.label || j.policy}</b> · ${j.suite} · ${j.motor} · <span class="pill ${j.state === "done" ? "ok" : j.state.startsWith("failed") ? "bad" : "warn"}">${j.state}</span> ${p.current ? `<span class="dim">${p.current}</span>` : ""}
        <div class="bar" style="margin:4px 0"><i style="width:${pct}%;background:var(--accent)"></i></div><span class="small dim">${p.done || 0}/${p.total || "?"} ${p.errors?.length ? `· errors: ${p.errors.join("; ")}` : ""}</span><pre>${j.tail || ""}</pre></div>`; }).join("") : "none";
  };
  poll(); const iv = setInterval(poll, 2000); teardown.push(() => clearInterval(iv));
}

// ---------------------------------------------------------------- guide
async function guide() {
  state.config = state.config || (await J("/api/config"));
  const W = state.config.weights;
  main.innerHTML = `<div class="card"><h3>How runs are scored</h3><div class="dim">Every run is simulated in the organisers' evaluator physics (DriveLab's copy of their loop, 0.5 ms substeps). Measures are computed every substep. A run that fails any gate gets half its score. Each measure maps linearly from "bad" (0) to "good" (100); categories are weighted means; edit <span class="mono">scoring/weights.json</span> and press <button id="rescore">Re-score all</button>.</div></div>
    <div class="card"><h3>Gates</h3><table class="small"><tr><th>gate</th><th>measure</th><th>limit</th><th>why</th></tr>${W.gates.map((g) => `<tr><td>${g.name}</td><td class="mono">${g.measure}</td><td class="num">${g.max ?? g.min ?? "false"}</td><td class="dim">${g.why}</td></tr>`).join("")}</table></div>
    <div class="card"><h3>Categories (weight)</h3>${Object.entries(W.categories).map(([c, items]) => `<h3 style="margin-top:8px">${c} (×${W.category_weights[c]})</h3><table class="small"><tr><th>measure</th><th>unit</th><th class="num">0 at</th><th class="num">100 at</th><th class="num">weight</th><th>scenarios</th><th>definition</th></tr>
      ${items.map((it) => `<tr><td>${MEASURES[it.measure]?.[0] || it.measure}</td><td class="dim">${MEASURES[it.measure]?.[1] || ""}</td><td class="num">${it.bad}</td><td class="num">${it.good}</td><td class="num">${it.weight ?? 1}</td><td class="dim">${(it.kinds || ["all"]).join(", ")}</td><td class="dim">${MEASURES[it.measure]?.[3] || ""}</td></tr>`).join("")}</table>`).join("")}</div>
    <div class="card"><h3>All measures</h3><table class="small">${Object.entries(MEASURES).map(([k, v]) => `<tr><td class="mono">${k}</td><td>${v[0]}</td><td class="dim">${v[1]}</td><td>${v[2] > 0 ? "higher better" : "lower better"}</td><td class="dim">${v[3]}</td></tr>`).join("")}</table></div>
    <div class="card"><h3>Scenarios</h3><table class="small">${Object.entries(state.config.scenarios).map(([k, s]) => `<tr><td class="mono">${k}</td><td>${s.kind}</td><td>${s.world}</td><td>${s.realism}</td><td>${s.payload ? s.payload + " kg" : ""}</td><td class="dim">${JSON.stringify(s.schedule)}</td></tr>`).join("")}</table></div>`;
  $("#rescore").onclick = async () => { await fetch("/api/rescore", { method: "POST", body: "{}" }); toast("Re-scored"); };
}

// deep links: #board, #matrix, #run/<policy id>/<motor>/<scenario>, #compare, #evaluate, #guide
(() => {
  const [v, pid, motor, scn, tab] = location.hash.replace(/^#/, "").split("/");
  if (v === "run" && pid) Object.assign(state.sel, { pid, motor: motor || "dc", scn: scn || null });
  if (tab) state.tab = tab;
  navigate(["board", "matrix", "run", "compare", "evaluate", "guide"].includes(v) ? v : "board");
})();
