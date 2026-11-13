// DriveLab browser client: renders the MuJoCo state with three.js, plots telemetry, sends commands.
// Commands are sent exactly as produced by the input (linear stick mapping, no deadzone, no ramp,
// no filter). Release a stick -> 0 on the next message.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const $ = (id) => document.getElementById(id);
const isPhone = matchMedia("(max-width: 900px)").matches;
const TAU_LIM = [40, 40, 80, 14];               // hip, thigh, calf, wheel peak torque [N·m]
const R2D = 180 / Math.PI;

// ------------------------------------------------------------------ state
let info = null, last = null, sceneVer = -1, loadingScene = false;
let spawn = null, yawUnwrap = 0, prevYaw = null;
const buf = [];                                  // telemetry samples (bounded)
const path = [];                                 // xy path, downsampled
let windowS = 10;

// ------------------------------------------------------------------ three.js: main view
THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
const c3d = $("c3d");
const renderer = new THREE.WebGLRenderer({ canvas: c3d, antialias: !isPhone, powerPreference: "high-performance", preserveDrawingBuffer: true });  // lets the self-collision snapshot read the frame
renderer.setPixelRatio(Math.min(devicePixelRatio, isPhone ? 1.5 : 2));
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0e13);
scene.fog = new THREE.Fog(0x0a0e13, 25, 70);
const camera = new THREE.PerspectiveCamera(55, 1, 0.05, 300);
camera.position.set(-2.5, -1.5, 1.4);
const orbit = new OrbitControls(camera, c3d);
orbit.enableDamping = false;
orbit.enabled = false;
function lights(s) {
  s.add(new THREE.HemisphereLight(0xdfe9ff, 0x2a2f36, 1.6));
  const d = new THREE.DirectionalLight(0xffffff, 1.6);
  d.position.set(3, -4, 8);
  s.add(d);
}
lights(scene);
const world = new THREE.Group();                  // static geoms
const dynGroup = new THREE.Group();               // streamed geoms (robot + loose bodies)
scene.add(world, dynGroup);
let dynMeshes = [];                               // index-aligned with scene.dynamic
let camMode = "chase";
let render3d = true;

// ------------------------------------------------------------------ three.js: mini floating bot
const cmini = $("cmini");
const mRenderer = new THREE.WebGLRenderer({ canvas: cmini, antialias: true, alpha: true });
mRenderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const mScene = new THREE.Scene();
lights(mScene);
const mCam = new THREE.PerspectiveCamera(32, 1, 0.05, 20);
mCam.position.set(-1.35, -1.05, 0.62);
mCam.lookAt(0, 0, -0.06);
const mBot = new THREE.Group();
mScene.add(mBot);
let mMeshes = [];                                 // [{mesh, dynIndex}]
// level reference: horizon ring + cross under the floating bot; it never tilts
const ref = new THREE.Group();
{
  const ringGeo = new THREE.RingGeometry(0.42, 0.43, 96);
  const ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0x3d4b5c, side: THREE.DoubleSide }));
  ring.position.z = -0.40;
  ref.add(ring);
  const lm = new THREE.LineBasicMaterial({ color: 0x2c3846 });
  for (const [a, b] of [[[-0.45, 0], [0.45, 0]], [[0, -0.45], [0, 0.45]]]) {
    const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(a[0], a[1], -0.40), new THREE.Vector3(b[0], b[1], -0.40)]);
    ref.add(new THREE.Line(g, lm));
  }
  const fwd = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0.43, 0, -0.40), 0.06, 0x8b98a8, 0.05, 0.035);
  ref.add(fwd);
}
mScene.add(ref);
const arrowCmd = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 0.12), 0.1, 0xffb347, 0.06, 0.04);
const arrowAct = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 0.12), 0.1, 0x4cc2ff, 0.06, 0.04);
const arrowUp = new THREE.ArrowHelper(new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 0, 0), 0.32, 0xc084fc, 0.05, 0.03);
mScene.add(arrowCmd, arrowAct, arrowUp);

// ------------------------------------------------------------------ materials / geometry
const matCache = new Map();
function material(rgba) {
  const k = rgba.join(",");
  if (!matCache.has(k)) {
    matCache.set(k, new THREE.MeshStandardMaterial({
      color: new THREE.Color(rgba[0], rgba[1], rgba[2]), roughness: 0.75, metalness: 0.08,
      transparent: rgba[3] < 0.99, opacity: rgba[3],
    }));
  }
  return matCache.get(k);
}
function checkerTexture() {
  const cv = document.createElement("canvas");
  cv.width = cv.height = 128;
  const g = cv.getContext("2d");
  g.fillStyle = "#1d2a38"; g.fillRect(0, 0, 128, 128);
  g.fillStyle = "#16212d"; g.fillRect(0, 0, 64, 64); g.fillRect(64, 64, 64, 64);
  g.strokeStyle = "#3a4c60"; g.lineWidth = 2; g.strokeRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(cv);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 4;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const meshCache = new Map(), hfCache = new Map();
async function fetchMesh(id) {
  const k = `${sceneVer}:${id}`;
  if (!meshCache.has(k)) {
    meshCache.set(k, fetch(`/mesh/${id}`).then((r) => r.arrayBuffer()).then((ab) => {
      const [nv, nf] = new Uint32Array(ab, 0, 2);
      const v = new Float32Array(ab, 8, nv * 3);
      const f = new Uint32Array(ab, 8 + nv * 12, nf * 3);
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(v, 3));
      g.setIndex(new THREE.BufferAttribute(f, 1));
      g.computeVertexNormals();
      return g;
    }));
  }
  return meshCache.get(k);
}
async function fetchHfield(id) {
  const k = `${sceneVer}:${id}`;
  if (!hfCache.has(k)) {
    hfCache.set(k, fetch(`/hfield/${id}`).then((r) => r.arrayBuffer()).then((ab) => {
      const [nr, nc] = new Uint32Array(ab, 0, 2);
      const [sx, sy, top] = new Float32Array(ab, 8, 4);
      const z = new Float32Array(ab, 24, nr * nc);
      const pos = new Float32Array(nr * nc * 3);
      for (let r = 0; r < nr; r++) for (let c = 0; c < nc; c++) {
        const i = r * nc + c;
        pos[3 * i] = -sx + (2 * sx * c) / (nc - 1);
        pos[3 * i + 1] = -sy + (2 * sy * r) / (nr - 1);
        pos[3 * i + 2] = z[i] * top;
      }
      const idx = [];
      for (let r = 0; r < nr - 1; r++) for (let c = 0; c < nc - 1; c++) {
        const a = r * nc + c, b = a + 1, d = a + nc, e = d + 1;
        idx.push(a, b, e, a, e, d);
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      g.setIndex(idx);
      g.computeVertexNormals();
      return g;
    }));
  }
  return hfCache.get(k);
}
async function geomObject(gd) {
  const s = gd.size;
  let geo, mat = material(gd.rgba);
  switch (gd.type) {
    case 0: { // plane (size 0 = infinite)
      const hx = s[0] > 0 ? s[0] : 150, hy = s[1] > 0 ? s[1] : 150;
      geo = new THREE.PlaneGeometry(2 * hx, 2 * hy);
      const tex = checkerTexture();
      tex.repeat.set(hx, hy);                          // 1 m checker cells: speed is readable
      mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95, color: 0xffffff });
      break;
    }
    case 1: geo = await fetchHfield(gd.hfield); mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(gd.rgba[0], gd.rgba[1], gd.rgba[2]), roughness: 1, flatShading: false }); break;
    case 2: geo = new THREE.SphereGeometry(s[0], 20, 14); break;
    case 3: geo = new THREE.CapsuleGeometry(s[0], 2 * s[1], 6, 16); geo.rotateX(Math.PI / 2); break;
    case 4: geo = new THREE.SphereGeometry(1, 20, 14); geo.scale(s[0], s[1], s[2]); break;
    case 5: geo = new THREE.CylinderGeometry(s[0], s[0], 2 * s[1], 24); geo.rotateX(Math.PI / 2); break;
    case 6: geo = new THREE.BoxGeometry(2 * s[0], 2 * s[1], 2 * s[2]); break;
    case 7: geo = await fetchMesh(gd.mesh); break;
    default: return null;
  }
  const m = new THREE.Mesh(geo, mat);
  m.matrixAutoUpdate = false;
  return m;
}
function setPose(obj, p, q /* w x y z */) {
  obj.position.set(p[0], p[1], p[2]);
  obj.quaternion.set(q[1], q[2], q[3], q[0]);
  obj.updateMatrix();
}
const _m4 = new THREE.Matrix4();
function setPoseMat(obj, g, o) {                   // g: flat [pos3, mat9 row-major] per geom
  _m4.set(g[o + 3], g[o + 4], g[o + 5], g[o], g[o + 6], g[o + 7], g[o + 8], g[o + 1],
          g[o + 9], g[o + 10], g[o + 11], g[o + 2], 0, 0, 0, 1);
  obj.matrix.copy(_m4);
}

async function loadScene(ver) {
  if (loadingScene) return;
  loadingScene = true;
  try {
    const sc = await (await fetch("/scene")).json();
    sceneVer = sc.scene;
    const keep = [...meshCache.keys()].filter((k) => k.startsWith(`${sceneVer}:`));
    for (const k of [...meshCache.keys()]) if (!keep.includes(k)) meshCache.delete(k);
    hfCache.clear();
    world.clear(); dynGroup.clear(); mBot.clear();
    for (const gd of sc.static) {
      const o = await geomObject(gd);
      if (o) { setPose(o, gd.pos, gd.quat); world.add(o); }
    }
    dynMeshes = []; mMeshes = [];
    for (let i = 0; i < sc.dynamic.length; i++) {
      const gd = sc.dynamic[i];
      const o = await geomObject(gd);
      dynMeshes.push(o);
      if (!o) continue;
      dynGroup.add(o);
      if (gd.robot) {
        const mo = new THREE.Mesh(o.geometry, o.material);
        mo.matrixAutoUpdate = false;
        mBot.add(mo);
        mMeshes.push({ mesh: mo, i });
      }
    }
    resetSession();
  } catch (e) {
    console.error("scene load failed", e);
  } finally {
    loadingScene = false;
  }
}

// ------------------------------------------------------------------ telemetry stream
function connect() {
  const es = new EventSource(`/stream?hz=${isPhone ? 30 : 50}`);
  es.onopen = () => setLink(true);
  es.onerror = () => setLink(false);
  es.onmessage = (ev) => onFrame(JSON.parse(ev.data));
}
function setLink(ok) {
  const el = $("sLink");
  el.textContent = ok ? "live" : "link lost";
  el.className = "pill " + (ok ? "ok" : "bad");
}
function resetSession() {
  buf.length = 0; path.length = 0; spawn = null; prevYaw = null; yawUnwrap = 0;
}
function onFrame(m) {
  if (m.scene !== sceneVer && !loadingScene) loadScene(m.scene);
  if (last && m.t + 1e-6 < last.t) resetSession();
  last = m;
  if (!spawn) spawn = { x: m.pos[0], y: m.pos[1] };
  if (prevYaw !== null) {
    let d = m.rpy[2] - prevYaw;
    if (d > 180) d -= 360; else if (d < -180) d += 360;
    yawUnwrap += d;
  } else yawUnwrap = m.rpy[2];
  prevYaw = m.rpy[2];
  m.yawU = yawUnwrap;
  m.dx = m.pos[0] - spawn.x; m.dy = m.pos[1] - spawn.y;
  if (!m.paused && (!buf.length || m.t > buf[buf.length - 1].t)) {
    buf.push(m);
    if (buf.length > 60 * 50) buf.splice(0, buf.length - 60 * 50);
    if (!path.length || Math.hypot(m.dx - path[path.length - 1][0], m.dy - path[path.length - 1][1]) > 0.05) {
      path.push([m.dx, m.dy]);
      if (path.length > 20000) path.splice(0, 5000);
    }
  }
  // dynamic geoms
  const g = m.geo;
  for (let i = 0; i < dynMeshes.length; i++) if (dynMeshes[i]) setPoseMat(dynMeshes[i], g, 12 * i);
  hud(m);
  onEvents(m);
}

// ------------------------------------------------------------------ events: self-collision, tilt, pitch
let evSeen = 0, evEvents = [], evOpen = [], holdSC = 0, holdTilt = 0, tiltState = null;
let captureId = null, toastTimer = null, audio = null;
function onEvents(m) {
  const E = m.ev;
  if (!E) return;
  const now = performance.now();
  if (E.n < evSeen) { evSeen = 0; evEvents = []; renderEvList(); }        // new session (reset / world)
  evOpen = E.open;
  tiltState = E.tilt;
  if (E.open.some((e) => e.kind === "self_collision")) holdSC = now + 1500;   // glow stays >= 1.5 s
  if (E.open.some((e) => e.kind !== "self_collision")) holdTilt = now + 1500;
  document.body.classList.toggle("selfcol", now < holdSC);
  document.body.classList.toggle("tiltev", now < holdTilt);
  const pill = $("sSc");
  const nsc = evEvents.filter((e) => e.kind === "self_collision").length;
  pill.textContent = `events ${E.n}` + (E.n ? ` (self-col ${nsc}, tilt ${evEvents.length - nsc})` : "");
  pill.className = "pill " + (E.open.length ? "bad" : E.n ? "warn" : "ok");
  syncEvControls(E);
  if (E.n > evSeen) {
    evSeen = E.n;
    const ev = E.open.length ? E.open[E.open.length - 1] : E.last;
    showToast(ev);
    captureId = ev.id;                                                     // grab this view on the next frame
    beep(ev.kind);
    refreshEvents();
  } else if (evEvents.filter((e) => e.open).length !== E.open.length) {
    refreshEvents();                                                       // an event closed: duration known
  }
}
function syncEvControls(E) {
  const c = E.cfg, a = document.activeElement;
  $("evPause").checked = E.pause_on;
  $("evSC").checked = !!c.selfcol_on; $("evRoll").checked = !!c.roll_on; $("evPitch").checked = !!c.pitch_on;
  if (a !== $("evRollThr")) $("evRollThr").value = c.roll_thr;
  if (a !== $("evPitchThr")) $("evPitchThr").value = c.pitch_thr;
  const t = E.tilt;
  $("evHome").textContent = t.home ? `standing roll ${fmt(t.home[0], 1)}° pitch ${fmt(t.home[1], 1)}°` : "measuring standing pose…";
}
async function refreshEvents() {
  try {
    const r = await (await fetch("/events")).json();
    evEvents = r.events;
    $("evInfo").textContent = r.render ? "" : "server images off: " + (r.render_error || "").slice(0, 60);
    renderEvList();
  } catch (e) { /* next frame retries */ }
}
const evUrl = (ev, f) => `/ev/${ev.name}/${f}`;
const evDetail = (ev) => ev.kind === "self_collision" ? Object.keys(ev.detail.pairs || {}).join("<br>") : ev.label;
function renderEvList() {
  let h = "<tr><th>#</th><th>event</th><th>t [s]</th><th>dur</th><th>what</th><th>cmd</th><th></th></tr>";
  for (const ev of [...evEvents].reverse()) {
    h += `<tr class="${ev.open ? "open" : ""}"><td>${ev.id}</td><td><span class="evtag" style="background:${ev.color}">${ev.title}</span></td>`
      + `<td>${ev.t.toFixed(3)}</td><td>${ev.open ? "…" : ev.dur_ms + " ms"}</td><td>${evDetail(ev)}</td>`
      + `<td>${ev.cmd.map((x) => x.toFixed(2)).join(" ")}</td>`
      + `<td><a href="${evUrl(ev, "report.html")}" target="_blank">report</a></td></tr>`;
  }
  $("evlist").innerHTML = h;
}
function showToast(ev) {
  const t = $("sctoast");
  t.style.borderColor = ev.color;
  t.innerHTML = `<div class="h" style="color:${ev.color}">⚠ ${ev.title} #${ev.id} · t = ${ev.t.toFixed(4)} s</div>`
    + `<div>${ev.kind === "self_collision" ? Object.keys(ev.detail.pairs).join(" · ") : ev.label}</div>`
    + `<div>cmd <span class="c">vx ${fmt(ev.cmd[0], 3)} vy ${fmt(ev.cmd[1], 3)} wz ${fmt(ev.cmd[2], 3)}</span></div>`
    + `<div>v ${ev.v.map((x) => fmt(x, 2)).join(" ")} m/s · w ${ev.w.map((x) => fmt(x, 2)).join(" ")} rad/s</div>`
    + `<div>roll ${fmt(ev.rpy[0], 1)}° pitch ${fmt(ev.rpy[1], 1)}° yaw ${fmt(ev.rpy[2], 1)}° · tilt ${ev.tilt.toFixed(1)}°</div>`
    + `<div style="margin-top:3px"><a href="${evUrl(ev, "report.html")}" target="_blank">open full report (photos + all states)</a> · tap to close</div>`;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 8000);
}
$("sctoast").addEventListener("click", (e) => { if (e.target.tagName !== "A") $("sctoast").classList.remove("show"); });
$("evPause").onchange = (e) => control({ op: "ev_pause", on: e.target.checked });
$("evSC").onchange = (e) => control({ op: "ev_cfg", selfcol_on: e.target.checked });
$("evRoll").onchange = (e) => control({ op: "ev_cfg", roll_on: e.target.checked });
$("evPitch").onchange = (e) => control({ op: "ev_cfg", pitch_on: e.target.checked });
$("evRollThr").onchange = (e) => control({ op: "ev_cfg", roll_thr: parseFloat(e.target.value) || 18 });
$("evPitchThr").onchange = (e) => control({ op: "ev_cfg", pitch_thr: parseFloat(e.target.value) || 18 });
$("evRehome").onclick = () => control({ op: "rehome" });
function unlockAudio() { if (!audio) { try { audio = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { audio = null; } } }
addEventListener("pointerdown", unlockAudio, { once: true });
addEventListener("keydown", unlockAudio, { once: true });
function beep(kind) {
  if (!$("scBeep").checked || !audio) return;
  const o = audio.createOscillator(), g = audio.createGain();
  o.frequency.value = kind === "self_collision" ? 1100 : 660; o.type = "square"; g.gain.value = 0.05;
  o.connect(g).connect(audio.destination); o.start(); o.stop(audio.currentTime + 0.12);
}
function captureView() {
  if (captureId === null) return;
  const id = captureId; captureId = null;
  try {
    const url = c3d.toDataURL("image/png");
    fetch(url).then((r) => r.blob()).then((b) => fetch(`/snapshot?id=${id}`, { method: "POST", body: b }))
      .then(() => setTimeout(refreshEvents, 300)).catch(() => {});
  } catch (e) { /* canvas unavailable */ }
}
function rpRefs() {                       // tilt-event thresholds around the standing attitude
  if (!tiltState || !tiltState.home) return [];
  const [hr, hp] = tiltState.home, out = [];
  if (tiltState.on.roll) out.push({ v: hr + tiltState.thr.roll, c: "#ffb347" }, { v: hr - tiltState.thr.roll, c: "#ffb347" });
  if (tiltState.on.pitch) out.push({ v: hp + tiltState.thr.pitch, c: "#c084fc" }, { v: hp - tiltState.thr.pitch, c: "#c084fc" });
  return out;
}

const _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _R = new THREE.Matrix4();
function baseFrame(m) {
  // body rotation from rpy (ZYX): R = Rz(yaw) Ry(pitch) Rx(roll)
  const e = new THREE.Euler(m.rpy[0] / R2D, m.rpy[1] / R2D, m.rpy[2] / R2D, "ZYX");
  return new THREE.Quaternion().setFromEuler(e);
}

function hud(m) {
  $("sT").textContent = m.t.toFixed(1);
  $("sRtf").textContent = m.rtf.toFixed(2);
  $("sFrom").textContent = m.from;
  $("hV").textContent = m.v[0].toFixed(2);
  $("hCmd").textContent = m.cmd.map((x) => x.toFixed(2)).join(" ");
  $("hTilt").textContent = m.tilt.toFixed(1);
  $("hZ").textContent = m.pos[2].toFixed(3);
  $("hDist").textContent = m.dx.toFixed(1);
  $("hDrift").textContent = m.dy.toFixed(2);
  const md = m.media, hm = $("hMedia");
  if (md && md.medium) {
    const isWater = /water|stream/.test(md.medium);
    hm.style.display = "";
    hm.innerHTML = isWater
      ? `<span style="color:#7cc4ff">${md.medium}</span><br>wheels in ${md.water_mm.map((x) => x.toFixed(0)).join("/")} mm · buoy ${md.buoy_N} N · drag ${md.drag_N} N`
      : `<span style="color:#e8cf95">${md.medium}</span><br>sink ${md.sink_mm.map((x) => x.toFixed(0)).join("/")} mm · resist ${md.Rc_N.reduce((a, b) => a + b, 0).toFixed(0)} N`
        + (md.plough_parts ? ` · <b style="color:var(--bad)">${md.plough_parts} body part(s) in the ground</b>` : "");
    if (isWater && md.flow_mps) hm.innerHTML += `<br>current ${md.flow_mps} m/s · push ${md.current_N} N`;
  } else hm.style.display = "none";
  $("p_media").style.display = md ? "" : "none";
  const ob = m.obj, ho = $("hObj");
  if (ob) { ho.style.display = ""; ho.innerHTML = `objects knocked <b style="color:${ob.knocked ? "var(--cmd)" : "inherit"}">${ob.knocked}</b>/${ob.n} · moving ${ob.moving} · furthest ${ob.max_disp_m} m`; }
  else ho.style.display = "none";
  const b = $("banner");
  if (m.fall) { b.className = "fall"; b.textContent = `FALL · tilt ${m.tilt.toFixed(0)}° — press Reset`; }
  else if (m.deadman) { b.className = "link"; b.textContent = "no command for 0.5 s → zeroed"; }
  else b.className = "";
  $("btnPause").classList.toggle("on", m.paused);
  $("btnPause").textContent = m.paused ? "Resume" : "Pause";
  if ($("world").value !== m.world && document.activeElement !== $("world")) $("world").value = m.world;
  ["FL", "FR", "RL", "RR"].forEach((n, i) => { const el = $("w" + n); el.className = m.wheels[i] ? "down" : "up"; });
  $("contactsTxt").innerHTML = `illegal <span style="color:${m.illegal ? "var(--bad)" : "var(--ok)"}">${m.illegal}</span> · self <span style="color:${m.self ? "var(--bad)" : "var(--ok)"}">${m.self}</span>`;
  $("mAtt").innerHTML = `roll  <b>${fmt(m.rpy[0], 1)}°</b><br>pitch <b>${fmt(m.rpy[1], 1)}°</b><br>yaw   <b>${fmt(m.rpy[2], 1)}°</b><br>tilt  <b style="color:${m.tilt > 45 ? "var(--bad)" : "inherit"}">${m.tilt.toFixed(1)}°</b>`;
}
const fmt = (x, d) => (x >= 0 ? "+" : "") + x.toFixed(d);

// ------------------------------------------------------------------ joint table (10 Hz)
const jtab = $("jtab");
function buildJointTable() {
  let h = "<tr><th>joint</th><th>q</th><th>dq</th><th>τ</th><th>|τ|/peak</th></tr>";
  info.joints.forEach((n, i) => { h += `<tr><td>${n}</td><td id="jq${i}"></td><td id="jd${i}"></td><td id="jt${i}"></td><td><div class="bar"><i id="jb${i}"></i></div></td></tr>`; });
  jtab.innerHTML = h;
}
setInterval(() => {
  if (!last || !info || jtab.offsetParent === null) return;
  for (let i = 0; i < 16; i++) {
    $("jq" + i).textContent = last.q[i].toFixed(3);
    $("jd" + i).textContent = last.dq[i].toFixed(1);
    $("jt" + i).textContent = last.tau[i].toFixed(1);
    const r = Math.min(1, Math.abs(last.tau[i]) / TAU_LIM[i % 4]);
    const b = $("jb" + i);
    b.style.width = (100 * r).toFixed(0) + "%";
    b.style.background = r > 0.95 ? "var(--bad)" : r > 0.7 ? "var(--warn)" : "var(--accent)";
  }
}, 100);

// ------------------------------------------------------------------ plots
const C = { cmd: "#ffb347", act: "#4cc2ff", a: "#4cc2ff", b: "#f472b6", c: "#a3e635", d: "#c084fc", e: "#facc15" };
// ---- all 16 motor torques on one graph: colour = joint type, line style = leg
const TAU_TYPES = ["hip", "thigh", "calf", "wheel"], TAU_LEGS = ["FL", "FR", "RL", "RR"];
const TAU_COL = { hip: "#4cc2ff", thigh: "#a3e635", calf: "#f472b6", wheel: "#ffb347" };
const TAU_DASH = { FL: [], FR: [6, 3], RL: [2, 3], RR: [8, 3, 2, 3] };
const TAU_VNL = [19.0315, 19.0315, 9.51575, 45.0];         // no-load speed per type (deploy.yaml)
const tauShow = new Set([...TAU_TYPES, ...TAU_LEGS]);
let tauMode = "nm";                                          // nm | peak | avail
function tauValue(m, i) {
  const k = i % 4, tau = m.tau[i], sat = TAU_LIM[k];
  if (tauMode === "nm") return tau;
  if (tauMode === "peak") return 100 * tau / sat;
  // % of what the DC motor can give right now at this joint speed (organisers' torque-speed law)
  const vnl = TAU_VNL[k], v = Math.max(-2 * vnl, Math.min(2 * vnl, m.dq[i]));
  const hi = Math.min(sat * (1 - v / vnl), sat), lo = Math.max(sat * (-1 - v / vnl), -sat);
  const r = tau >= 0 ? (hi > 1e-3 ? tau / hi : (tau > 1e-3 ? 1.5 : 0)) : (lo < -1e-3 ? -tau / lo : (tau < -1e-3 ? -1.5 : 0));
  return Math.max(-150, Math.min(150, 100 * r));
}
function TAU_SERIES() {
  const out = [];
  TAU_LEGS.forEach((leg, l) => TAU_TYPES.forEach((ty, k) => out.push({
    f: (m) => tauValue(m, 4 * l + k), c: TAU_COL[ty], dashArr: TAU_DASH[leg], n: `${leg}_${ty}`,
    off: () => !tauShow.has(ty) || !tauShow.has(leg), lw: ty === "calf" ? 1.7 : 1.3 })));
  return out;
}
function tauRefs() {
  if (tauMode !== "nm") return [{ v: 100, c: "#ff5c6c" }, { v: -100, c: "#ff5c6c" }];
  return TAU_TYPES.filter((t) => tauShow.has(t)).flatMap((t, _, __, k = TAU_TYPES.indexOf(t)) =>
    [{ v: TAU_LIM[k], c: TAU_COL[t] }, { v: -TAU_LIM[k], c: TAU_COL[t] }]);
}

const plots = [
  { id: "p_vx", t: "vx [m/s]", s: [{ f: (m) => m.cmd[0], c: C.cmd, dash: true, n: "cmd" }, { f: (m) => m.v[0], c: C.act, n: "vx" }] },
  { id: "p_vy", t: "vy [m/s]", s: [{ f: (m) => m.cmd[1], c: C.cmd, dash: true, n: "cmd" }, { f: (m) => m.v[1], c: C.act, n: "vy" }], min: 0.3 },
  { id: "p_wz", t: "yaw rate wz [rad/s]", s: [{ f: (m) => m.cmd[2], c: C.cmd, dash: true, n: "cmd" }, { f: (m) => m.w[2], c: C.act, n: "wz" }], min: 0.3 },
  { id: "p_vz", t: "vz [m/s]", s: [{ f: (m) => m.v[2], c: C.c, n: "vz" }], min: 0.2 },
  { id: "p_rp", t: "roll/pitch [°]", s: [{ f: (m) => m.rpy[0], c: C.a, n: "r" }, { f: (m) => m.rpy[1], c: C.b, n: "p" },
    { f: (m) => m.pose[1] * R2D, c: C.b, dash: true, n: "p*" }, { f: (m) => m.pose[2] * R2D, c: C.a, dash: true, n: "r*" }],
    min: 4, refs: rpRefs, refsExpand: true },
  { id: "p_yaw", t: "yaw [deg] (unwrapped)", s: [{ f: (m) => m.yawU, c: C.d, n: "yaw" }], min: 4 },
  { id: "p_rates", t: "roll/pitch rate [rad/s]", s: [{ f: (m) => m.w[0], c: C.a, n: "wx" }, { f: (m) => m.w[1], c: C.b, n: "wy" }], min: 0.5 },
  { id: "p_h", t: "height z [m] · tilt/100", s: [{ f: (m) => m.pos[2], c: C.c, n: "z" }, { f: (m) => m.tilt / 100, c: C.e, n: "tilt/100" }], min: 0.1 },
  { id: "p_drift", t: "path from spawn [m]", xy: true },
  { id: "p_media", t: "sink | water [mm]", s: ["FL", "FR", "RL", "RR"].map((n, i) => ({
    f: (m) => (m.media ? (m.media.sink_mm[i] || m.media.water_mm[i]) : 0), c: [C.a, C.b, C.c, C.e][i], n })), min: 10 },
  { id: "p_tau", t: "motor torques", s: TAU_SERIES(), nokeys: true, min: 5, refs: tauRefs },
];
for (const p of plots) {
  const el = $(p.id);
  el.innerHTML = `<canvas></canvas><div class="t" style="color:#c9d4df">${p.t}</div><div class="k"></div>`;
  p.cv = el.querySelector("canvas"); p.k = el.querySelector(".k"); p.el = el;
}
function sizeCanvas(cv) {
  const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio, 2);
  const w = Math.max(1, Math.round(r.width * dpr)), h = Math.max(1, Math.round(r.height * dpr));
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  return [w, h, dpr];
}
function drawPlot(p) {
  if (p.el.offsetParent === null) return;
  const [W, H, dpr] = sizeCanvas(p.cv);
  const g = p.cv.getContext("2d");
  g.clearRect(0, 0, W, H);
  if (!buf.length) return;
  const padL = 34 * dpr, padR = 6 * dpr, padT = 18 * dpr, padB = 4 * dpr;
  if (p.xy) return drawXY(p, g, W, H, dpr, padL, padR, padT, padB);
  const tEnd = buf[buf.length - 1].t, t0 = tEnd - windowS;
  let i0 = buf.length - 1;
  while (i0 > 0 && buf[i0 - 1].t >= t0) i0--;
  let lo = Infinity, hi = -Infinity;
  const series = p.s.filter((s) => !(s.off && s.off()));
  for (const s of series) for (let i = i0; i < buf.length; i++) { const v = s.f(buf[i]); if (v < lo) lo = v; if (v > hi) hi = v; }
  if (!series.length) { lo = -1; hi = 1; }
  if (p.refsExpand && p.refs) for (const r of p.refs()) { lo = Math.min(lo, r.v); hi = Math.max(hi, r.v); }
  const span = Math.max(hi - lo, p.min || 0.5);
  const mid = (hi + lo) / 2; lo = mid - span * 0.55; hi = mid + span * 0.55;
  const X = (t) => padL + ((t - t0) / windowS) * (W - padL - padR);
  const Y = (v) => padT + (1 - (v - lo) / (hi - lo)) * (H - padT - padB);
  // grid
  g.strokeStyle = "#1f2935"; g.lineWidth = 1; g.fillStyle = "#6b7888"; g.font = `${10 * dpr}px ui-monospace,monospace`;
  const step = niceStep((hi - lo) / 4);
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    const y = Y(v); g.beginPath(); g.moveTo(padL, y); g.lineTo(W - padR, y); g.stroke();
    g.fillText(fmtTick(v, step), 2 * dpr, y + 3 * dpr);
  }
  if (lo < 0 && hi > 0) { g.strokeStyle = "#3a4656"; g.beginPath(); g.moveTo(padL, Y(0)); g.lineTo(W - padR, Y(0)); g.stroke(); }
  shadeEvents(g, X, t0, tEnd, padT, H - padT - padB, dpr);
  for (let t = Math.ceil(t0); t <= tEnd; t++) { if (t % 5) continue; const x = X(t); g.strokeStyle = "#1a232e"; g.beginPath(); g.moveTo(x, padT); g.lineTo(x, H - padB); g.stroke(); }
  // series
  const keys = [];
  if (p.refs) {                                                            // limit lines
    for (const r of p.refs()) {
      if (r.v < lo || r.v > hi) continue;
      g.strokeStyle = r.c; g.globalAlpha = 0.45; g.lineWidth = dpr; g.setLineDash([2 * dpr, 4 * dpr]);
      g.beginPath(); g.moveTo(padL, Y(r.v)); g.lineTo(W - padR, Y(r.v)); g.stroke();
      g.globalAlpha = 1; g.setLineDash([]);
    }
  }
  for (const s of series) {
    g.strokeStyle = s.c; g.lineWidth = (s.lw || (s.dash ? 1.3 : 1.6)) * dpr;
    g.setLineDash(s.dashArr ? s.dashArr.map((x) => x * dpr) : s.dash ? [5 * dpr, 4 * dpr] : []);
    g.beginPath();
    const stride = Math.max(1, Math.floor((buf.length - i0) / (W / dpr)));
    for (let i = i0; i < buf.length; i += stride) { const x = X(buf[i].t), y = Y(s.f(buf[i])); i === i0 ? g.moveTo(x, y) : g.lineTo(x, y); }
    g.stroke();
    keys.push(`<span style="color:${s.c}">${s.n} ${fmt(s.f(buf[buf.length - 1]), 2)}</span>`);
  }
  g.setLineDash([]);
  if (p.nokeys) {
    let worst = null;
    for (const s of series) { const v = Math.abs(s.f(buf[buf.length - 1])); if (!worst || v > worst[1]) worst = [s.n, v]; }
    p.k.innerHTML = worst ? `max |${worst[0]}| ${worst[1].toFixed(1)}${tauMode === "nm" ? " N·m" : " %"}` : "";
  } else p.k.innerHTML = keys.join(" ");
}
function drawXY(p, g, W, H, dpr, padL, padR, padT, padB) {
  if (!path.length) return;
  const pts = path.concat([[last.dx, last.dy]]);
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of pts) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const w = W - padL - padR, h = H - padT - padB;
  const span = Math.max(x1 - x0, (y1 - y0) * w / h, 2) * 1.1;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, sc = w / span;
  const X = (x) => padL + w / 2 + (x - cx) * sc, Y = (y) => padT + h / 2 - (y - cy) * sc;
  g.strokeStyle = "#1f2935"; g.lineWidth = 1; g.fillStyle = "#6b7888"; g.font = `${10 * dpr}px ui-monospace,monospace`;
  const step = niceStep(span / 6);
  for (let v = Math.ceil((cx - span / 2) / step) * step; v <= cx + span / 2; v += step) { const x = X(v); g.beginPath(); g.moveTo(x, padT); g.lineTo(x, H - padB); g.stroke(); }
  for (let v = Math.ceil((cy - h / sc / 2) / step) * step; v <= cy + h / sc / 2; v += step) { const y = Y(v); g.beginPath(); g.moveTo(padL, y); g.lineTo(W - padR, y); g.stroke(); g.fillText(fmtTick(v, step), 2 * dpr, y + 3 * dpr); }
  g.strokeStyle = "#3a4656"; g.beginPath(); g.moveTo(padL, Y(0)); g.lineTo(W - padR, Y(0)); g.stroke();   // spawn heading line (y=0)
  g.strokeStyle = C.act; g.lineWidth = 1.6 * dpr; g.beginPath();
  pts.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); g.stroke();
  g.fillStyle = C.cmd; g.beginPath(); g.arc(X(last.dx), Y(last.dy), 3.5 * dpr, 0, 7); g.fill();
  const veer = Math.abs(last.dx) > 0.5 ? (10 * last.dy / last.dx).toFixed(2) : "-";
  p.k.innerHTML = `x ${last.dx.toFixed(1)} · y <b>${fmt(last.dy, 2)}</b> · veer ${veer} m/10 m`;
}
function shadeEvents(g, X, t0, tEnd, top, h, dpr) {         // translucent band per event, in its colour
  const seen = new Set();
  for (const ev of evOpen.concat(evEvents)) {
    if (seen.has(ev.id)) continue; seen.add(ev.id);
    const a = ev.t, b = ev.open ? tEnd : (ev.end ?? ev.t);
    if (b < t0 || a > tEnd) continue;
    g.globalAlpha = 0.28; g.fillStyle = ev.color;
    const xa = X(Math.max(a, t0)); g.fillRect(xa, top, Math.max(2 * dpr, X(b) - xa), h);
    g.globalAlpha = 1;
  }
}
function niceStep(r) { const e = Math.pow(10, Math.floor(Math.log10(r || 1))); const f = r / e; return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * e; }
function fmtTick(v, s) { return Math.abs(v) < 1e-9 ? "0" : v.toFixed(Math.max(0, -Math.floor(Math.log10(s)))); }

// ------------------------------------------------------------------ render loop
function resize() {
  const r = $("view").getBoundingClientRect();
  if (r.width > 0) { renderer.setSize(r.width, r.height, false); camera.aspect = r.width / r.height; camera.updateProjectionMatrix(); }
  const mr = $("mini").getBoundingClientRect();
  mRenderer.setSize(mr.width, mr.height, false); mCam.aspect = mr.width / mr.height; mCam.updateProjectionMatrix();
}
addEventListener("resize", resize);
const prevBase = new THREE.Vector3();
let plotT = 0;
function frame(now) {
  requestAnimationFrame(frame);
  pollGamepad();
  if (last) {
    const p = new THREE.Vector3(...last.pos), yaw = last.rpy[2] / R2D;
    if (camMode === "chase") {
      const off = new THREE.Vector3(-2.6 * Math.cos(yaw), -2.6 * Math.sin(yaw), 1.0);
      camera.position.copy(p).add(off); camera.lookAt(p.x, p.y, p.z + 0.1);
    } else if (camMode === "orbit") {
      camera.position.add(_v.subVectors(p, prevBase)); orbit.target.copy(p); orbit.update();
    } else if (camMode === "top") {
      camera.position.set(p.x - 0.01, p.y, p.z + 7); camera.lookAt(p);
    } else if (camMode === "side") {
      camera.position.set(p.x, p.y - 4.5, p.z + 0.6); camera.lookAt(p.x, p.y, p.z);
    }
    prevBase.copy(p);
    if (render3d && $("view").offsetParent !== null) { renderer.render(scene, camera); captureView(); }
    else captureId = null;
    renderMini(p, yaw);
  }
  if (now - plotT > (isPhone ? 66 : 33)) { plotT = now; for (const pl of plots) drawPlot(pl); }
}
// mini view: robot geoms with base translation and heading removed; roll, pitch and every joint kept
const _inv = new THREE.Matrix4(), _t = new THREE.Matrix4();
function renderMini(p, yaw) {
  if ($("mini").offsetParent === null) return;
  _inv.makeRotationZ(-yaw).multiply(_t.makeTranslation(-p.x, -p.y, -p.z));
  for (const { mesh, i } of mMeshes) mesh.matrix.multiplyMatrices(_inv, dynMeshes[i].matrix);
  // vectors (heading frame). body velocity -> heading frame via roll/pitch only
  const qb = baseFrame(last), qh = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -yaw).multiply(qb);
  const va = new THREE.Vector3(...last.v).applyQuaternion(qh); va.z = 0;
  const vc = new THREE.Vector3(last.cmd[0], last.cmd[1], 0);
  setArrow(arrowAct, va); setArrow(arrowCmd, vc);
  arrowUp.setDirection(new THREE.Vector3(0, 0, 1).applyQuaternion(qh));
  mRenderer.render(mScene, mCam);
}
function setArrow(a, v) {
  const n = v.length();
  if (n < 1e-3) { a.visible = false; return; }
  a.visible = true;
  a.setDirection(v.clone().normalize());
  a.setLength(Math.min(0.6, 0.06 + 0.07 * n), 0.06, 0.04);
}

// ------------------------------------------------------------------ command input (no ramp, no filter)
const env = { vxF: 7, vxB: 0.5, vy: 0.5, wz: 1.0 };
const maxes = { vxF: $("mVxF"), vxB: $("mVxB"), vy: $("mVy"), wz: $("mWz") };
const src = { stick: [0, 0, 0], stickOn: false, keys: new Set(), pad: [0, 0, 0], padOn: false, hold: null };
const sendState = { cur: [0, 0, 0], sent: null, inflight: false, lastSend: 0 };
function full(k) {
  let v = parseFloat(maxes[k].value);
  if (!isFinite(v)) v = env[k];
  v = Math.abs(v);
  return $("unlock").checked ? v : Math.min(v, env[k]);
}
function mapStick(dx, dy, dw) { // dx,dy,dw in [-1,1]; linear
  return [dy >= 0 ? dy * full("vxF") : dy * full("vxB"), -dx * full("vy"), -dw * full("wz")];
}
function computeCmd() {
  if (src.hold) return [src.hold, "cruise"];
  if (src.stickOn) return [src.stick, "stick"];
  if (src.keys.size) {
    const k = src.keys;
    const vx = k.has("w") ? full("vxF") : k.has("s") ? -full("vxB") : 0;
    const vy = k.has("a") ? full("vy") : k.has("d") ? -full("vy") : 0;
    const wz = k.has("q") ? full("wz") : k.has("e") ? -full("wz") : 0;
    return [[vx, vy, wz], "keyboard"];
  }
  if (src.padOn) return [src.pad, "gamepad"];
  return [[0, 0, 0], "none"];
}
function update() {
  const [c, from] = computeCmd();
  sendState.cur = c.map((x) => +x.toFixed(4));
  $("cVx").textContent = fmt(sendState.cur[0], 3); $("cVy").textContent = fmt(sendState.cur[1], 3); $("cWz").textContent = fmt(sendState.cur[2], 3);
  $("cSrc").textContent = "source: " + from;
  pump();
}
function pump() {
  if (sendState.inflight) return;
  const c = sendState.cur, same = sendState.sent && c.every((x, i) => x === sendState.sent[i]);
  const nonzero = c.some((x) => x !== 0);
  const now = performance.now();
  if (same && !(nonzero && now - sendState.lastSend > 100)) return;   // keep-alive for the 0.5 s deadman
  sendState.inflight = true; sendState.sent = c.slice(); sendState.lastSend = now;
  fetch("/cmd", { method: "POST", body: JSON.stringify({ v: c }), keepalive: true })
    .catch(() => {}).finally(() => { sendState.inflight = false; pump(); });
}
setInterval(pump, 50);

function stick(el, axes) {
  const knob = el.querySelector(".knob");
  let id = null;
  const move = (e) => {
    const r = el.getBoundingClientRect(), rad = r.width / 2 - 14;
    let dx = (e.clientX - (r.left + r.width / 2)) / rad, dy = -(e.clientY - (r.top + r.height / 2)) / rad;
    dx = Math.max(-1, Math.min(1, dx)); dy = Math.max(-1, Math.min(1, dy));
    if (axes === "x") dy = 0;
    knob.style.left = `${50 + dx * 50 * rad / (r.width / 2)}%`; knob.style.top = `${50 - dy * 50 * rad / (r.height / 2)}%`;
    el._v = [dx, dy];
    combineSticks();
  };
  el.addEventListener("pointerdown", (e) => { id = e.pointerId; el.setPointerCapture(id); el._on = true; move(e); e.preventDefault(); });
  el.addEventListener("pointermove", (e) => { if (e.pointerId === id) move(e); });
  const up = (e) => { if (e.pointerId !== id) return; id = null; el._on = false; el._v = [0, 0]; knob.style.left = "50%"; knob.style.top = "50%"; combineSticks(); };
  el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up);
  el._v = [0, 0]; el._on = false;
}
const sL = $("stickL"), sR = $("stickR");
stick(sL, "xy"); stick(sR, "x");
function combineSticks() {
  src.stickOn = sL._on || sR._on;
  src.stick = mapStick(sL._v[0], sL._v[1], sR._v[0]);
  update();
}
addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
  const k = e.key.toLowerCase();
  if ("wasdqe".includes(k) && k.length === 1) { src.keys.add(k); update(); e.preventDefault(); }
  else if (k === " ") { stopAll(); e.preventDefault(); }
  else if (k === "r") control({ op: "reset" });
  else if (k === "p") control({ op: "pause" });
});
addEventListener("keyup", (e) => { const k = e.key.toLowerCase(); if (src.keys.delete(k)) update(); });
addEventListener("blur", () => { src.keys.clear(); update(); });
addEventListener("gamepadconnected", () => { src.padOn = true; });
addEventListener("gamepaddisconnected", () => { src.padOn = false; src.pad = [0, 0, 0]; update(); });
function pollGamepad() {
  if (!src.padOn || !navigator.getGamepads) return;
  const gp = [...navigator.getGamepads()].find((g) => g);
  if (!gp) return;
  const a = gp.axes;  // standard mapping: 0 LX, 1 LY, 2 RX
  const v = mapStick(a[0] || 0, -(a[1] || 0), a[2] || 0);
  if (v.some((x, i) => x !== src.pad[i])) { src.pad = v; update(); }
}
function stopAll() { src.hold = null; $("btnHold").classList.remove("on"); src.keys.clear(); update(); }
$("btnHold").onclick = () => {
  let v = [$("hVx"), $("hVy"), $("hWz")].map((el) => parseFloat(el.value) || 0);
  if (!$("unlock").checked) v = [Math.max(-env.vxB, Math.min(env.vxF, v[0])), Math.max(-env.vy, Math.min(env.vy, v[1])), Math.max(-env.wz, Math.min(env.wz, v[2]))];
  src.hold = v; $("btnHold").classList.add("on"); update();
};
$("btnStop").onclick = stopAll;

// ------------------------------------------------------------------ pose command (sent on change, as is)
function poseInit() {
  const pr = info.pose;
  const box = $("poseBox");
  if (!info.has_pose || !pr) { box.style.display = "none"; return; }
  const set = [["pH", pr.height_range], ["pP", pr.pitch_range], ["pR", pr.roll_range]];
  set.forEach(([id, r], i) => {
    const el = $(id); el.min = r[0]; el.max = r[1]; el.step = 0.005; el.value = info.pose_now[i];
    el.oninput = sendPose;
  });
  $("btnPose0").onclick = () => { set.forEach(([id], i) => ($(id).value = 0)); sendPose(); };
  showPose();
}
function showPose() {
  $("pHv").textContent = fmt(+$("pH").value, 3) + " m";
  $("pPv").textContent = fmt(+$("pP").value * R2D, 1) + "°";
  $("pRv").textContent = fmt(+$("pR").value * R2D, 1) + "°";
}
function sendPose() {
  showPose();
  fetch("/cmd", { method: "POST", body: JSON.stringify({ pose: [+$("pH").value, +$("pP").value, +$("pR").value] }) });
}

// ------------------------------------------------------------------ controls
function control(body) { return fetch("/control", { method: "POST", body: JSON.stringify(body) }); }
$("btnReset").onclick = () => control({ op: "reset" });
$("btnPause").onclick = () => control({ op: "pause" });
$("world").onchange = (e) => { control({ op: "world", world: e.target.value }); e.target.blur(); };
$("btnPayload").onclick = () => control({ op: "payload", kg: parseFloat($("payload").value) || 0 });
document.querySelectorAll("[data-kick]").forEach((b) => (b.onclick = () => {
  if (!last) return;
  const k = parseFloat($("kickV").value) || 0, y = last.rpy[2] / R2D, c = Math.cos(y), s = Math.sin(y);
  const body = { F: [1, 0], B: [-1, 0], L: [0, 1], R: [0, -1] }[b.dataset.kick];
  const v = body ? [k * (c * body[0] - s * body[1]), k * (s * body[0] + c * body[1]), 0] : [0, 0, k];
  control({ op: "kick", v });
}));
document.querySelectorAll("[data-cam]").forEach((b) => (b.onclick = () => {
  camMode = b.dataset.cam;
  document.querySelectorAll("[data-cam]").forEach((x) => x.classList.toggle("on", x === b));
  orbit.enabled = camMode === "orbit";
  if (camMode === "orbit" && last) {
    const p = new THREE.Vector3(...last.pos); prevBase.copy(p); orbit.target.copy(p);
    camera.position.set(p.x - 2.2, p.y - 2.2, p.z + 1.2); orbit.update();
  }
}));
$("btn3d").onclick = (e) => { render3d = !render3d; e.target.classList.toggle("on", render3d); e.target.textContent = render3d ? "3D on" : "3D off"; };
$("btnFull").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.());
$("win").onchange = (e) => (windowS = +e.target.value);
// phone tabs
const tabs = { tabDrive: "", tabGraphs: "show-graphs", tabSetup: "show-setup" };
for (const [id, cls] of Object.entries(tabs)) $(id).onclick = () => {
  document.body.classList.remove("show-graphs", "show-setup"); if (cls) document.body.classList.add(cls);
  Object.keys(tabs).forEach((t) => $(t).classList.toggle("on", t === id)); setTimeout(resize, 30);
};

// torque graph controls
function tauButtons() {
  const box = $("tauCtl");
  const chip = (key, label, col, dash) => `<button class="chip on" data-tau="${key}" style="border-color:${col}">`
    + `<svg width="22" height="6"><line x1="0" y1="3" x2="22" y2="3" stroke="${col}" stroke-width="2" stroke-dasharray="${dash}"/></svg>${label}</button>`;
  box.innerHTML = TAU_TYPES.map((t) => chip(t, t, TAU_COL[t], "")).join("")
    + '<span class="sep"></span>' + TAU_LEGS.map((l) => chip(l, l, "#c9d4df", TAU_DASH[l].join(","))).join("")
    + '<span class="sep"></span><select id="tauMode"><option value="nm">N·m</option><option value="peak">% of peak</option>'
    + '<option value="avail">% of available now</option></select>';
  box.querySelectorAll("[data-tau]").forEach((b) => (b.onclick = () => {
    const k = b.dataset.tau; tauShow.has(k) ? tauShow.delete(k) : tauShow.add(k); b.classList.toggle("on", tauShow.has(k));
  }));
  $("tauMode").onchange = (e) => (tauMode = e.target.value);
}
tauButtons();

// ------------------------------------------------------------------ boot
(async function boot() {
  info = await (await fetch("/info")).json();
  const tw = info.twist;
  if (tw) { env.vxF = tw.lin_vel_x[1]; env.vxB = -tw.lin_vel_x[0]; env.vy = Math.max(...tw.lin_vel_y.map(Math.abs)); env.wz = Math.max(...tw.ang_vel_z.map(Math.abs)); }
  maxes.vxF.value = env.vxF; maxes.vxB.value = env.vxB; maxes.vy.value = env.vy; maxes.wz.value = env.wz;
  const sel = $("world");
  sel.innerHTML = info.worlds.map((w) => `<option>${w}</option>`).join("");
  sel.value = info.world;
  $("payload").value = info.payload;
  $("logPath").textContent = "log: " + info.log;
  $("polPath").textContent = "policy: " + info.policy.split("/").slice(-3).join("/");
  buildJointTable();
  poseInit();
  resize();
  await loadScene(info.scene);
  connect();
  update();
  requestAnimationFrame(frame);
})();
