// DriveLab browser client: renders the MuJoCo state with three.js, plots telemetry, sends commands.
// Commands are sent exactly as produced by the input (linear stick mapping, no deadzone, no ramp,
// no filter). Release a stick -> 0 on the next message.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const $ = (id) => document.getElementById(id);
const isPhone = matchMedia("(max-width: 900px)").matches;
const TAU_LIM = [40, 40, 80, 14];               // hip, thigh, calf, wheel peak torque [N·m]; replaced from /info at boot
const R2D = 180 / Math.PI;

// button text with its keyboard shortcut; the DOM is only touched when the text changes
function setLabel(id, text, key) {
  const el = $(id), sig = `${text}|${key || ""}`;
  if (el.dataset.label === sig) return;
  el.dataset.label = sig;
  el.textContent = text;
  if (key) { const k = document.createElement("kbd"); k.textContent = key; el.appendChild(k); }
}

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
scene.fog = new THREE.Fog(0x0a0e13, 40, 120);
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
  g.fillStyle = "#4a5a6c"; g.fillRect(0, 0, 128, 128);              // light enough to stand out from the dark background
  g.fillStyle = "#3a4858"; g.fillRect(0, 0, 64, 64); g.fillRect(64, 64, 64, 64);
  g.strokeStyle = "#8da3bb"; g.lineWidth = 2; g.strokeRect(0, 0, 128, 128);   // 1 m grid lines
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
      // plain surface plus real 1 m grid lines (an image texture rendered as noise on some browsers); seen from below too
      mat = new THREE.MeshStandardMaterial({ color: 0x4a5563, roughness: 0.95, side: THREE.DoubleSide,
                                             polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
      const pm = new THREE.Mesh(geo, mat);
      const n = Math.round(2 * Math.max(hx, hy));
      const grid = new THREE.GridHelper(n, n, 0x9fb3c8, 0x7a8ca0);
      grid.rotation.x = Math.PI / 2;                  // GridHelper lies in x-z; the plane is in x-y
      grid.material.transparent = true; grid.material.opacity = 0.55;
      grid.updateMatrix();
      pm.add(grid);
      pm.matrixAutoUpdate = false;
      return pm;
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
  el.textContent = ok ? "Connected" : "Connection lost";
  el.className = "pill " + (ok ? "ok" : "bad");
}
function resetSession() {
  buf.length = 0; path.length = 0; spawn = null; prevYaw = null; yawUnwrap = 0; fpTrail.length = 0;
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
  try { health(m); } catch (e) { /* never let the strip break the page */ }
  try { onClips(m); } catch (e) { /* ditto */ }
  try { onDash(m); } catch (e) { /* ditto */ }
  try { onGait(m); } catch (e) { /* ditto */ }
  try { onContact(m); } catch (e) { /* ditto */ }
  clInfo(m);
  fpPush(m);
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
  pill.textContent = `Events: ${E.n}` + (E.n ? ` (self-collision ${nsc}, tilt ${evEvents.length - nsc})` : "");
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
  if ("wheel_on" in c) $("evWheel").checked = !!c.wheel_on;
  if (a !== $("evWheelThr") && "wheel_thr" in c) $("evWheelThr").value = c.wheel_thr;
  const t = E.tilt;
  $("evHome").textContent = t.home ? `Standing: roll ${fmt(t.home[0], 1)}°, pitch ${fmt(t.home[1], 1)}°` : "Measuring standing pose…";
}
async function refreshEvents() {
  try {
    const r = await (await fetch("/events")).json();
    evEvents = r.events;
    $("evInfo").textContent = r.render ? "" : "Server images unavailable: " + (r.render_error || "").slice(0, 60);
    renderEvList();
  } catch (e) { /* next frame retries */ }
}
const evUrl = (ev, f) => `/ev/${ev.name}/${f}`;
const evDetail = (ev) => ev.kind === "self_collision" ? Object.keys(ev.detail.pairs || {}).join("<br>") : ev.label;
function renderEvList() {
  let h = "<tr><th>#</th><th>Event</th><th>t [s]</th><th>Duration</th><th>Detail</th><th>Command</th><th></th></tr>";
  for (const ev of [...evEvents].reverse()) {
    h += `<tr class="${ev.open ? "open" : ""}"><td>${ev.id}</td><td><span class="evtag" style="background:${ev.color}">${ev.title}</span></td>`
      + `<td>${ev.t.toFixed(3)}</td><td>${ev.open ? "…" : ev.dur_ms + " ms"}</td><td>${evDetail(ev)}</td>`
      + `<td>${ev.cmd.map((x) => x.toFixed(2)).join(" ")}</td>`
      + `<td><a href="${evUrl(ev, "report.html")}" target="_blank">Report</a></td></tr>`;
  }
  $("evlist").innerHTML = h;
}
function showToast(ev) {
  const t = $("sctoast");
  t.style.borderColor = ev.color;
  t.innerHTML = `<div class="h" style="color:${ev.color}">${ev.title} #${ev.id} · t = ${ev.t.toFixed(4)} s</div>`
    + `<div>${ev.kind === "self_collision" ? Object.keys(ev.detail.pairs).join(" · ") : ev.label}</div>`
    + `<div>Command <span class="c">vx ${fmt(ev.cmd[0], 3)} vy ${fmt(ev.cmd[1], 3)} wz ${fmt(ev.cmd[2], 3)}</span></div>`
    + `<div>v ${ev.v.map((x) => fmt(x, 2)).join(" ")} m/s · w ${ev.w.map((x) => fmt(x, 2)).join(" ")} rad/s</div>`
    + `<div>roll ${fmt(ev.rpy[0], 1)}° pitch ${fmt(ev.rpy[1], 1)}° yaw ${fmt(ev.rpy[2], 1)}° · tilt ${ev.tilt.toFixed(1)}°</div>`
    + `<div style="margin-top:3px"><a href="${evUrl(ev, "report.html")}" target="_blank">Open full report (images and all states)</a> · select to close</div>`;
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
$("evWheel").onchange = (e) => control({ op: "ev_cfg", wheel_on: e.target.checked });
$("evWheelThr").onchange = (e) => control({ op: "ev_cfg", wheel_thr: parseFloat(e.target.value) || 33 });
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

let topV = 0, topF = 0, topT = -1;           // highest speed this run (resets when the sim time restarts)
function hud(m) {
  if (m.t < topT - 1e-6) topV = topF = 0;
  topT = m.t;
  topV = Math.max(topV, Math.hypot(m.v[0], m.v[1]));
  topF = Math.max(topF, m.v[0]);
  $("hTop").textContent = topV.toFixed(2);
  $("hTopF").textContent = topF.toFixed(2);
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
      ? `<span style="color:#7cc4ff">${md.medium}</span><br>Wheel depth ${md.water_mm.map((x) => x.toFixed(0)).join("/")} mm · buoyancy ${md.buoy_N} N · drag ${md.drag_N} N`
      : `<span style="color:#e8cf95">${md.medium}</span><br>Sinkage ${md.sink_mm.map((x) => x.toFixed(0)).join("/")} mm · resistance ${md.Rc_N.reduce((a, b) => a + b, 0).toFixed(0)} N`
        + (md.plough_parts ? ` · <b style="color:var(--bad)">${md.plough_parts} body part(s) in the ground</b>` : "");
    if (isWater && md.flow_mps) hm.innerHTML += `<br>Current ${md.flow_mps} m/s · force ${md.current_N} N`;
  } else hm.style.display = "none";
  $("p_media").style.display = md ? "" : "none";
  const pl = m.pl, hp = $("hPl");
  if (pl) {
    hp.style.display = "";
    const mv = Object.entries(pl.moving).map(([k, v]) => `${k} ${fmt(v, 0)}${k.startsWith("sway") ? "°" : "mm"}`).join(" · ");
    hp.innerHTML = `<span style="color:#7cc4ff">Payload ${pl.mass.toFixed(1)} kg · ${pl.label}</span>`
      + (pl.com_cm ? `<br>COM ${pl.com_cm.map((x) => fmt(x, 1)).join(" ")} cm` : "") + (mv ? `<br>${mv}` : "")
      + (pl.slams ? ` · impacts <b style="color:var(--cmd)">${pl.slams}</b>` : "");
    $("plDesc").textContent = `On the robot: ${pl.label}, ${pl.mass.toFixed(1)} kg, offset ${pl.offset_cm.join("/")} cm`
      + (pl.slosh_hz ? ` · slosh ${pl.slosh_kg} kg at ${pl.slosh_hz.join(" / ")} Hz (x/y)` : "");
  } else { hp.style.display = "none"; $("plDesc").textContent = "On the robot: no payload"; }
  $("p_pl").style.display = pl && Object.keys(pl.moving).length ? "" : "none";
  const ob = m.obj, ho = $("hObj");
  if (ob) { ho.style.display = ""; ho.innerHTML = `Objects displaced <b style="color:${ob.knocked ? "var(--cmd)" : "inherit"}">${ob.knocked}</b>/${ob.n} · moving ${ob.moving} · maximum displacement ${ob.max_disp_m} m`; }
  else ho.style.display = "none";
  const b = $("banner");
  if (m.fall) { b.className = "fall"; b.textContent = `Fall detected (tilt ${m.tilt.toFixed(0)}°). Press Reset to continue.`; }
  else if (m.deadman) { b.className = "link"; b.textContent = "No command received for 0.5 s: command set to zero"; }
  else b.className = "";
  $("btnPause").classList.toggle("on", m.paused);
  setLabel("btnPause", m.paused ? "Resume" : "Pause", "P");
  if ($("world").value !== m.world && document.activeElement !== $("world")) $("world").value = m.world;
  ["FL", "FR", "RL", "RR"].forEach((n, i) => { const el = $("w" + n); el.className = m.wheels[i] ? "down" : "up"; });   // text: wheelStats()
  $("contactsTxt").innerHTML = `Illegal contacts <span style="color:${m.illegal ? "var(--bad)" : "var(--ok)"}">${m.illegal}</span> · self-contacts <span style="color:${m.self ? "var(--bad)" : "var(--ok)"}">${m.self}</span>`;
  $("mAtt").innerHTML = `roll  <b>${fmt(m.rpy[0], 1)}°</b><br>pitch <b>${fmt(m.rpy[1], 1)}°</b><br>yaw   <b>${fmt(m.rpy[2], 1)}°</b><br>tilt  <b style="color:${m.tilt > 45 ? "var(--bad)" : "inherit"}">${m.tilt.toFixed(1)}°</b>`;
}
const fmt = (x, d) => (x >= 0 ? "+" : "") + x.toFixed(d);

// ------------------------------------------------------------------ joint table (10 Hz)
const jtab = $("jtab");
function buildJointTable() {
  let h = "<tr><th>Joint</th><th>q</th><th>dq</th><th>τ</th><th>|τ|/peak</th></tr>";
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
const tauShow = new Set([...TAU_TYPES, ...TAU_LEGS]);
let tauMode = "nm";                                          // nm | peak | avail
function tauValue(m, i) {
  const k = i % 4, tau = m.tau[i], sat = TAU_LIM[k];
  if (tauMode === "nm") return tau;
  if (tauMode === "peak") return 100 * tau / sat;
  // % of what the motor can give right now: the window from the server, exactly the one this torque was clipped to
  const hi = m.thi[i], lo = m.tlo[i];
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

// ---- self-collision clearance: surface-to-surface gaps from the server (cm, negative = overlapping)
const CL_PAIRS = ["FL-RL", "FR-RR", "FL-FR", "RL-RR", "FL-RR", "FR-RL"];
const CL_COL = ["#4cc2ff", "#f472b6", "#a3e635", "#facc15", "#c084fc", "#fb923c"];
const CL_DASH = [null, null, [6, 3], [6, 3], [2, 3], [2, 3]];          // solid same side · dashed front/rear axle · dotted diagonal
const CL_WARN = 2.0;                                                    // cm: orange below this, red below 0
const clRefs = () => [{ v: 0, c: "#ff5c6c" }, { v: CL_WARN, c: "#ffb347" }];
function clSeries(key) {
  return CL_PAIRS.map((n, k) => ({ f: (m) => (m.cl ? m.cl[key][k] : 0), c: CL_COL[k], dashArr: CL_DASH[k], n, lw: 1.4 }));
}
function clInfo(m) {
  const el = $("clInfo");
  if (!m.cl) { el.textContent = "Not available for this robot model"; return; }
  const v = m.cl.min, col = v < 0 ? "var(--bad)" : v < CL_WARN ? "var(--cmd)" : "var(--dim)";
  el.innerHTML = `Closest <span style="color:${col};font-weight:700">${v.toFixed(1)} cm</span> ${m.cl.min_n}`;
}

const plots = [
  { id: "p_vx", t: "vx [m/s]", s: [{ f: (m) => m.cmd[0], c: C.cmd, dash: true, n: "cmd" }, { f: (m) => m.v[0], c: C.act, n: "vx" }] },
  { id: "p_vy", t: "vy [m/s]", s: [{ f: (m) => m.cmd[1], c: C.cmd, dash: true, n: "cmd" }, { f: (m) => m.v[1], c: C.act, n: "vy" }], min: 0.3 },
  { id: "p_wz", t: "Yaw rate wz [rad/s]", s: [{ f: (m) => m.cmd[2], c: C.cmd, dash: true, n: "cmd" }, { f: (m) => m.w[2], c: C.act, n: "wz" }], min: 0.3 },
  { id: "p_vz", t: "vz [m/s]", s: [{ f: (m) => m.v[2], c: C.c, n: "vz" }], min: 0.2 },
  { id: "p_rp", t: "Roll and pitch [°]", s: [{ f: (m) => m.rpy[0], c: C.a, n: "roll" }, { f: (m) => m.rpy[1], c: C.b, n: "pitch" },
    { f: (m) => m.pose[1] * R2D, c: C.b, dash: true, n: "pitch cmd" }, { f: (m) => m.pose[2] * R2D, c: C.a, dash: true, n: "roll cmd" }],
    min: 4, refs: rpRefs, refsExpand: true },
  { id: "p_yaw", t: "Yaw, unwrapped [°]", s: [{ f: (m) => m.yawU, c: C.d, n: "yaw" }], min: 4 },
  { id: "p_rates", t: "Roll and pitch rate [rad/s]", s: [{ f: (m) => m.w[0], c: C.a, n: "wx" }, { f: (m) => m.w[1], c: C.b, n: "wy" }], min: 0.5 },
  { id: "p_h", t: "Height z [m] and tilt/100", s: [{ f: (m) => m.pos[2], c: C.c, n: "z" }, { f: (m) => m.tilt / 100, c: C.e, n: "tilt/100" }], min: 0.1 },
  { id: "p_drift", t: "Path from spawn [m]", xy: true },
  { id: "p_pl", t: "Payload motion [mm or °]", s: [0, 1].map((k) => ({
    f: (m) => (m.pl ? Object.values(m.pl.moving)[k] ?? 0 : 0), c: [C.a, C.b][k], n: ["x/roll", "y/pitch"][k] })), min: 5 },
  { id: "p_media", t: "Sinkage or water depth [mm]", s: ["FL", "FR", "RL", "RR"].map((n, i) => ({
    f: (m) => (m.media ? (m.media.sink_mm[i] || m.media.water_mm[i]) : 0), c: [C.a, C.b, C.c, C.e][i], n })), min: 10 },
  { id: "p_ww", t: "Wheel-to-wheel gap [cm]", s: clSeries("ww"), min: 6, refs: clRefs, refsExpand: true },
  { id: "p_lp", t: "Closest parts per leg pair [cm]", s: clSeries("lp").concat([
    { f: (m) => (m.cl ? m.cl.trunk : 0), c: "#e5e7eb", dashArr: [1, 3], n: "trunk", lw: 1.4 }]), min: 6, refs: clRefs, refsExpand: true },
  { id: "p_tau", t: "Motor torques", s: TAU_SERIES(), nokeys: true, min: 5, refs: tauRefs },
];
// Overview tab: copies of three plots (own canvases, same data)
for (const [src, id] of [["p_vx", "p_ov_vx"], ["p_wz", "p_ov_wz"], ["p_rp", "p_ov_rp"]]) {
  const o = plots.find((p) => p.id === src); if (o) plots.push({ ...o, id });
}
for (const p of plots) {
  const el = $(p.id);
  el.innerHTML = `<div class="hd"><span class="t" style="color:#c9d4df">${p.t}</span><span class="k"></span></div><canvas></canvas>`;
  p.cv = el.querySelector("canvas"); p.k = el.querySelector(".k"); p.el = el;
}
// ---- floor projection (top view) + leg side views (hip fixed)
const FP_LEGS = ["FL", "FR", "RL", "RR"], FP_COL = ["#4cc2ff", "#f472b6", "#a3e635", "#facc15"];
const FP_TRAIL_S = 1.0, FP_BAD = "#ff5c6c";
const fpTrail = [];                                    // {t, pts, side}
const fpR = { th: 3, kn: 8, wh: 12, show: true };      // limit radii [cm] around the standing positions
try { Object.assign(fpR, JSON.parse(localStorage.getItem("drivelab_fp_limits") || "{}")); } catch (e) { /* ok */ }
function fpSaveR() { try { localStorage.setItem("drivelab_fp_limits", JSON.stringify(fpR)); } catch (e) { /* ok */ } }
$("fpRth").value = fpR.th; $("fpRkn").value = fpR.kn; $("fpRwh").value = fpR.wh; $("fpShowLim").checked = fpR.show;
for (const [id, k] of [["fpRth", "th"], ["fpRkn", "kn"], ["fpRwh", "wh"]])
  $(id).onchange = (e) => { const v = parseFloat(e.target.value); if (v > 0) { fpR[k] = v; fpSaveR(); } };
$("fpShowLim").onchange = (e) => { fpR.show = e.target.checked; fpSaveR(); };
$("fpRehome").onclick = () => control({ op: "fp_rehome" });
const fpRad = () => [fpR.th, fpR.kn, fpR.wh];          // thigh, knee, wheel

function fpPush(m) {
  if (!m.fp || m.paused) return;
  if (fpTrail.length && m.t <= fpTrail[fpTrail.length - 1].t) { if (m.t + 1e-6 < fpTrail[fpTrail.length - 1].t) fpTrail.length = 0; else return; }
  fpTrail.push({ t: m.t, pts: m.fp.pts, side: m.fp.side });
  while (fpTrail.length && m.t - fpTrail[0].t > FP_TRAIL_S) fpTrail.shift();
}
// signed distance [cm] of point p from convex polygon P: + inside, - outside
function fpMargin(p, P) {
  let area = 0;
  for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length]; area += a[0] * b[1] - b[0] * a[1]; }
  const sgn = area >= 0 ? 1 : -1;
  let inside = true, best = Infinity;
  for (let i = 0; i < P.length; i++) {
    const a = P[i], b = P[(i + 1) % P.length], ex = b[0] - a[0], ey = b[1] - a[1], L = Math.hypot(ex, ey) || 1e-9;
    if (sgn * (ex * (p[1] - a[1]) - ey * (p[0] - a[0])) / L < 0) inside = false;
    const u = Math.max(0, Math.min(1, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / (L * L)));
    best = Math.min(best, Math.hypot(p[0] - a[0] - u * ex, p[1] - a[1] - u * ey));
  }
  return inside ? best : -best;
}
// markers: 0 hip (open circle), 1 thigh (square), 2 knee (diamond), 3 wheel (disc)
function fpMarker(g, k, x, y, c, dpr, filled, bad) {
  g.lineWidth = 1.6 * dpr;
  if (k === 0) { g.strokeStyle = c; g.fillStyle = "#0f141b"; g.beginPath(); g.arc(x, y, 4 * dpr, 0, 7); g.fill(); g.stroke(); }
  else if (k === 1) { const q = 3.5 * dpr; g.fillStyle = c; g.fillRect(x - q, y - q, 2 * q, 2 * q); }
  else if (k === 2) { const q = 5.5 * dpr; g.fillStyle = c; g.beginPath(); g.moveTo(x, y - q); g.lineTo(x + q, y); g.lineTo(x, y + q); g.lineTo(x - q, y); g.closePath(); g.fill(); }
  else {
    g.beginPath(); g.arc(x, y, 6.5 * dpr, 0, 7);
    if (filled) { g.fillStyle = c; g.fill(); g.strokeStyle = "#0b0f14"; g.lineWidth = 1 * dpr; g.stroke(); }
    else { g.fillStyle = "#0f141b"; g.fill(); g.strokeStyle = c; g.lineWidth = 2 * dpr; g.stroke(); }
  }
  if (bad) { g.strokeStyle = FP_BAD; g.lineWidth = 2 * dpr; g.beginPath(); g.arc(x, y, 9.5 * dpr, 0, 7); g.stroke(); }
}
function fpLimit(g, x, y, r, c, dpr, bad) {
  g.strokeStyle = bad ? FP_BAD : c; g.globalAlpha = bad ? 0.95 : 0.55; g.lineWidth = (bad ? 1.6 : 1) * dpr;
  g.setLineDash([3 * dpr, 3 * dpr]); g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
}
function fpRings(g, W, H, cx, cy, R, sc, dpr, step) {
  g.lineWidth = 1 * dpr; g.font = `${12 * dpr}px ui-monospace,monospace`;
  for (let r = step; r <= R; r += step) {
    g.strokeStyle = r % 50 === 0 ? "#2b3644" : "#1c2530"; g.beginPath(); g.arc(cx, cy, r * sc, 0, 7); g.stroke();
    if (r % 20 === 0) { g.fillStyle = "#56637a"; g.fillText(`${r}`, cx + r * sc * 0.71 + 2 * dpr, cy - r * sc * 0.71); }
  }
  g.strokeStyle = "#1c2530";
  for (let a = 0; a < 8; a++) { const t = a * Math.PI / 4; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(t) * R * sc, cy + Math.sin(t) * R * sc); g.stroke(); }
}

function drawFloor() {
  const cv = $("fpCanvas"), m = last;
  if (!cv || cv.offsetParent === null) return;
  const [W, H, dpr] = sizeCanvas(cv), g = cv.getContext("2d");
  g.clearRect(0, 0, W, H);
  const info = $("fpInfo");
  if (!m || !m.fp) { info.textContent = "Not available for this robot model"; return; }
  const P = m.fp.pts, ref = m.fp.ref, rad = fpRad();  // P per leg [hip, thigh, knee, wheel] x,y; ref per leg [thigh, knee, wheel] x,y
  let R = 60;
  for (const r of P) for (let k = 0; k < 8; k += 2) R = Math.max(R, Math.ceil(Math.hypot(r[k], r[k + 1]) / 10 + 0.5) * 10);
  R = Math.min(R, 150);
  const cx = W / 2, cy = H / 2, sc = (Math.min(W, H) / 2 - 18 * dpr) / R;
  const S = (x, y) => [cx - y * sc, cy - x * sc];      // x forward = up, y left = left
  fpRings(g, W, H, cx, cy, R, sc, dpr, 10);
  g.fillStyle = "#8b98a8"; g.textAlign = "center"; g.fillText("FRONT", cx, 13 * dpr); g.fillText("REAR", cx, H - 4 * dpr);
  g.textAlign = "left"; g.fillText("L", 4 * dpr, cy + 4 * dpr); g.textAlign = "right"; g.fillText("R", W - 4 * dpr, cy + 4 * dpr); g.textAlign = "left";
  if (m.fp.trunk) {
    g.fillStyle = "rgba(201,212,223,0.07)"; g.strokeStyle = "#5b6878"; g.lineWidth = 1.2 * dpr; g.beginPath();
    m.fp.trunk.forEach((p, i) => { const [x, y] = S(p[0], p[1]); i ? g.lineTo(x, y) : g.moveTo(x, y); });
    g.closePath(); g.fill(); g.stroke();
  }
  const order = [0, 1, 3, 2], on = order.filter((i) => m.wheels && m.wheels[i]);
  const poly = on.map((i) => [P[i][6], P[i][7]]);
  if (poly.length >= 2) {
    g.fillStyle = "rgba(76,194,255,0.10)"; g.strokeStyle = "rgba(76,194,255,0.55)"; g.lineWidth = 1 * dpr; g.setLineDash([4 * dpr, 3 * dpr]);
    g.beginPath(); poly.forEach((p, i) => { const [x, y] = S(p[0], p[1]); i ? g.lineTo(x, y) : g.moveTo(x, y); });
    if (poly.length >= 3) { g.closePath(); g.fill(); }
    g.stroke(); g.setLineDash([]);
  }
  // which joints are outside their limit circle (2-D distance in this view)
  const bad = P.map((r, L) => [1, 2, 3].map((k) => !!ref && Math.hypot(r[2 * k] - ref[L][2 * k - 2], r[2 * k + 1] - ref[L][2 * k - 1]) > rad[k - 1]));
  if (ref && fpR.show) for (let L = 0; L < 4; L++) for (let k = 1; k <= 3; k++) {
    const [x, y] = S(ref[L][2 * k - 2], ref[L][2 * k - 1]); fpLimit(g, x, y, rad[k - 1] * sc, FP_COL[L], dpr, bad[L][k - 1]);
  }
  const n = fpTrail.length;
  for (let L = 0; L < 4; L++) for (const k of [4, 6]) for (let s = 1; s < n; s++) {
    const a = fpTrail[s - 1].pts[L], b = fpTrail[s].pts[L];
    if (!a || a.length < 8 || !b || b.length < 8) continue;
    g.strokeStyle = FP_COL[L]; g.globalAlpha = 0.05 + 0.5 * (s / n); g.lineWidth = (k === 6 ? 1.6 : 1.1) * dpr;
    const [x0, y0] = S(a[k], a[k + 1]), [x1, y1] = S(b[k], b[k + 1]); g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
  }
  g.globalAlpha = 1;
  for (let L = 0; L < 4; L++) {
    const r = P[L], c = FP_COL[L], q = [0, 1, 2, 3].map((k) => S(r[2 * k], r[2 * k + 1]));
    g.strokeStyle = c; g.lineWidth = 2 * dpr; g.beginPath(); q.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
    for (let k = 0; k < 4; k++) fpMarker(g, k, q[k][0], q[k][1], c, dpr, m.wheels && m.wheels[L], k > 0 && fpR.show && bad[L][k - 1]);
    g.fillStyle = c; g.font = `bold ${12 * dpr}px ui-monospace,monospace`; g.fillText(FP_LEGS[L], q[3][0] + 9 * dpr, q[3][1] + 3 * dpr);
  }
  g.font = `${12 * dpr}px ui-monospace,monospace`;
  const [mx, my] = S(m.fp.com[0], m.fp.com[1]), z = 7 * dpr;
  g.strokeStyle = "#ffffff"; g.lineWidth = 2 * dpr;
  g.beginPath(); g.moveTo(mx - z, my); g.lineTo(mx + z, my); g.moveTo(mx, my - z); g.lineTo(mx, my + z); g.stroke();
  g.beginPath(); g.arc(mx, my, 3 * dpr, 0, 7); g.stroke();
  const nb = bad.flat().filter(Boolean).length;
  let txt = "";
  if (poly.length >= 3) {
    const mg = fpMargin(m.fp.com, poly), col = mg < 0 ? "var(--bad)" : mg < 5 ? "var(--cmd)" : "var(--dim)";
    txt = `COM <span style="color:${col};font-weight:700">${mg >= 0 ? "inside" : "outside"} ${Math.abs(mg).toFixed(1)} cm</span> · ${on.length} wheels down`;
  } else txt = `<span style="color:var(--bad);font-weight:700">${on.length} wheel${on.length === 1 ? "" : "s"} down</span>: no support polygon`;
  txt += ref ? (fpR.show ? ` · <span style="color:${nb ? "var(--bad)" : "var(--dim)"}">${nb} outside limits</span>` : "") : " · waiting for standing reference…";
  info.innerHTML = txt;
}

function drawLegSides() {
  const m = last, info = $("lsInfo");
  if (!m || !m.fp || !m.fp.side) { if (info) info.textContent = ""; return; }
  const rad = fpRad(), home = m.fp.home, dev = m.fp.dev;
  // common scale for all four: fit every point (and the standing points) with 10 cm margin
  let R = 30;
  for (const s of m.fp.side) for (let k = 0; k < 9; k += 3) R = Math.max(R, Math.ceil((Math.max(Math.abs(s[k]), Math.abs(s[k + 2]) / 1.6) + 6) / 10) * 10);
  R = Math.min(R, 100);
  for (let L = 0; L < 4; L++) {
    const cv = $(`ls_${FP_LEGS[L]}`);
    if (!cv || cv.offsetParent === null) continue;
    const [W, H, dpr] = sizeCanvas(cv), g = cv.getContext("2d"), c = FP_COL[L];
    g.clearRect(0, 0, W, H);
    // view box: x in [-R, R], z in [-1.6R, 0.4R]; hip at (0, 0)
    const sc = (Math.min(W, H) - 28 * dpr) / (2 * R), ox = W / 2, oy = 18 * dpr + 0.4 * R * sc;
    const S = (x, z) => [ox + x * sc, oy - z * sc];
    g.lineWidth = 1 * dpr; g.font = `${11.5 * dpr}px ui-monospace,monospace`;
    for (let v = -Math.floor(R / 10) * 10; v <= R; v += 10) {
      const [x] = S(v, 0); g.strokeStyle = v === 0 ? "#2b3644" : "#1c2530"; g.beginPath(); g.moveTo(x, 16 * dpr); g.lineTo(x, H - 2 * dpr); g.stroke();
    }
    for (let v = 0.4 * R; v >= -1.6 * R; v -= 10) {
      const z = Math.round(v / 10) * 10, [, y] = S(0, z); if (y < 16 * dpr) continue;
      g.strokeStyle = z === 0 ? "#2b3644" : "#1c2530"; g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke();
      if (z % 20 === 0 && z !== 0) { g.fillStyle = "#56637a"; g.fillText(`${z}`, 3 * dpr, y - 2 * dpr); }
    }
    g.fillStyle = c; g.font = `bold ${12.5 * dpr}px ui-monospace,monospace`; g.fillText(FP_LEGS[L], 4 * dpr, 13 * dpr);
    g.font = `${11.5 * dpr}px ui-monospace,monospace`; g.fillStyle = "#8b98a8"; g.textAlign = "right"; g.fillText("FRONT", W - 4 * dpr, 13 * dpr); g.textAlign = "left";
    const s = m.fp.side[L], q = [[0, 0], [s[0], s[2]], [s[3], s[5]], [s[6], s[8]]].map(([x, z]) => S(x, z));
    const badL = [0, 1, 2].map((k) => !!home && Math.hypot(s[3 * k] - home[L][3 * k], s[3 * k + 2] - home[L][3 * k + 2]) > rad[k]);
    if (home && fpR.show) for (let k = 0; k < 3; k++) {
      const [x, y] = S(home[L][3 * k], home[L][3 * k + 2]); fpLimit(g, x, y, rad[k] * sc, c, dpr, badL[k]);
    }
    if (m.fp.wheel_r) { g.strokeStyle = c; g.globalAlpha = 0.25; g.lineWidth = 1 * dpr; g.beginPath(); g.arc(q[3][0], q[3][1], m.fp.wheel_r * sc, 0, 7); g.stroke(); g.globalAlpha = 1; }
    const n = fpTrail.length;
    for (const k of [1, 2]) for (let i = 1; i < n; i++) {
      const a = fpTrail[i - 1].side && fpTrail[i - 1].side[L], b = fpTrail[i].side && fpTrail[i].side[L];
      if (!a || !b) continue;
      g.strokeStyle = c; g.globalAlpha = 0.05 + 0.55 * (i / n); g.lineWidth = (k === 2 ? 1.6 : 1.1) * dpr;
      const [x0, y0] = S(a[3 * k], a[3 * k + 2]), [x1, y1] = S(b[3 * k], b[3 * k + 2]); g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
    }
    g.globalAlpha = 1;
    g.strokeStyle = c; g.lineWidth = 2.2 * dpr; g.beginPath(); q.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
    for (let k = 0; k < 4; k++) fpMarker(g, k, q[k][0], q[k][1], c, dpr, m.wheels && m.wheels[L], k > 0 && fpR.show && badL[k - 1]);
    if (dev) cv.title = `${FP_LEGS[L]}: distance from standing (3-D, cm): thigh ${dev[L][0]}, knee ${dev[L][1]}, wheel ${dev[L][2]}`;
  }
  if (dev) {
    const tx = ["th", "kn", "wh"];
    info.innerHTML = FP_LEGS.map((l, L) => `<b style="color:${FP_COL[L]}">${l}</b> ` + dev[L].map((v, k) =>
      `<span style="color:${fpR.show && v > rad[k] ? FP_BAD : "#8b98a8"}">${tx[k]} ${v.toFixed(1)}</span>`).join(" ")).join(" · ") + " cm";
  } else info.textContent = "Waiting for standing reference…";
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
  const padL = 42 * dpr, padR = 6 * dpr, padT = 6 * dpr, padB = 4 * dpr;   // title/keys sit above the canvas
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
  g.strokeStyle = "#1f2935"; g.lineWidth = 1; g.fillStyle = "#6b7888"; g.font = `${12 * dpr}px ui-monospace,monospace`;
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
  g.strokeStyle = "#1f2935"; g.lineWidth = 1; g.fillStyle = "#6b7888"; g.font = `${12 * dpr}px ui-monospace,monospace`;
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
    updatePushArrows(p, yaw);
    if (render3d && $("view").offsetParent !== null) { renderer.render(scene, camera); captureView(); }
    else captureId = null;
    renderMini(p, yaw);
  }
  if (now - plotT > (isPhone ? 66 : 33)) { plotT = now; for (const pl of plots) drawPlot(pl); drawFloor(); drawLegSides(); }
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
// ------------------------------------------------------------------ force push (problem statement: lateral 250 N for 0.1 s)
// 48 points on the body box (35.6 x 20 x 11.4 cm), the same grid as the evaluation protocol (cases.py placements()).
// "face" is the side that is hit; the force points into the body, horizontal, fixed at the heading when the push starts.
const PUSH_FACES = {
  left:  { dir: [0, -1], fixed: ["y", 0.10],  along: [["front end", 0.178], ["middle", 0], ["rear end", -0.178]] },
  right: { dir: [0, 1],  fixed: ["y", -0.10], along: [["front end", 0.178], ["middle", 0], ["rear end", -0.178]] },
  front: { dir: [-1, 0], fixed: ["x", 0.178], along: [["left edge", 0.10], ["middle", 0], ["right edge", -0.10]] },
  back:  { dir: [1, 0],  fixed: ["x", -0.178], along: [["left edge", 0.10], ["middle", 0], ["right edge", -0.10]] },
};
const PUSH_HEIGHTS = [["bottom", -0.057], ["centre", 0], ["top", 0.057], ["payload", 0.15]];
function pushSpec() {
  const f = PUSH_FACES[$("pushFace").value], a = f.along[+$("pushAlong").value], h = PUSH_HEIGHTS[+$("pushHeight").value];
  const point = f.fixed[0] === "y" ? [a[1], f.fixed[1], h[1]] : [f.fixed[1], a[1], h[1]];
  const yawD = parseFloat($("pushYaw").value) || 0, tiltD = parseFloat($("pushTilt").value) || 0;
  const cy = Math.cos(yawD / R2D), sy = Math.sin(yawD / R2D), cv = Math.cos(tiltD / R2D);
  const hx = cy * f.dir[0] - sy * f.dir[1], hy = sy * f.dir[0] + cy * f.dir[1];   // + turns it anticlockwise, seen from above
  const dir = [cv * hx, cv * hy, -Math.sin(tiltD / R2D)];                         // + tilts it down (push from above)
  const ang = (yawD || tiltD) ? `, turned ${yawD}°, tilted ${tiltD}°` : "";
  return { force: parseFloat($("pushF").value) || 0, dur: parseFloat($("pushT").value) || 0.1, point, dir,
           yaw: yawD, tilt: tiltD, label: `${$("pushFace").value} side, ${a[0]}, ${h[0]}${ang}` };
}
function pushAlongOpts() {
  const f = PUSH_FACES[$("pushFace").value], keep = $("pushAlong").value || "1";
  $("pushAlong").innerHTML = f.along.map(([n], i) => `<option value="${i}">${n}</option>`).join("");
  $("pushAlong").value = keep;
}
function pushDesc() {
  const s = pushSpec();
  $("pushImp").textContent = `${(s.force * s.dur).toFixed(1)} N·s`;
  $("pushYawV").textContent = `${s.yaw > 0 ? "+" : ""}${s.yaw}°`; $("pushTiltV").textContent = `${s.tilt > 0 ? "+" : ""}${s.tilt}°`;
  const lat = Math.abs(s.yaw) < 1e-9 && Math.abs(s.tilt) < 1e-9 ? "straight in (as the protocol)" :
    `${Math.abs(s.yaw)}° ${s.yaw > 0 ? "anticlockwise" : "clockwise"} seen from above, ${Math.abs(s.tilt)}° ${s.tilt > 0 ? "downward" : "upward"}`;
  $("pushDesc").textContent = `Hits the ${s.label} at (${s.point.map((x) => (100 * x).toFixed(1)).join(", ")}) cm from the ` +
    `body centre (x forward, y left, z up), pushing ${({ left: "to the right", right: "to the left", front: "backwards", back: "forwards" })[$("pushFace").value]}, ${lat}. ` +
    `Horizontal part ${(s.force * Math.hypot(s.dir[0], s.dir[1])).toFixed(0)} N, vertical part ${(s.force * -s.dir[2]).toFixed(0)} N (+ is down).`;
}
function solidArrow(color, r) {                       // shaft + head along +y, unit length (scaled in placeArrow)
  const mat = new THREE.MeshBasicMaterial({ color, depthTest: false, transparent: true });
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 1, 16), mat);
  const head = new THREE.Mesh(new THREE.ConeGeometry(2.6 * r, 1, 20), mat);
  g.add(shaft, head); g.userData = { shaft, head, mat, r }; g.renderOrder = 10;
  shaft.renderOrder = head.renderOrder = 10;
  return g;
}
const pushAim = solidArrow(0xffd166, 0.012), pushHit = solidArrow(0xff4d4d, 0.016);
const pushAimM = solidArrow(0xffd166, 0.012), pushHitM = solidArrow(0xff4d4d, 0.015);
const pushDot = new THREE.Mesh(new THREE.SphereGeometry(0.022, 16, 12), new THREE.MeshBasicMaterial({ color: 0xff4d4d, depthTest: false }));
const pushDotM = pushDot.clone();
pushDot.renderOrder = pushDotM.renderOrder = 11;
scene.add(pushAim, pushHit, pushDot); mScene.add(pushAimM, pushHitM, pushDotM);
const _yAxis = new THREE.Vector3(0, 1, 0);
function placeArrow(a, dot, tip, dirv, len) {           // arrow ends at the hit point, pointing into the body
  a.visible = true; dot.visible = true;
  const { shaft, head, r } = a.userData, hl = Math.min(0.1, 0.3 * len);
  a.position.copy(tip.clone().addScaledVector(dirv, -len));
  a.quaternion.setFromUnitVectors(_yAxis, dirv);
  shaft.scale.set(1, len - hl, 1); shaft.position.set(0, (len - hl) / 2, 0);
  head.scale.set(1, hl, 1); head.position.set(0, len - hl / 2, 0);
  dot.position.copy(tip);
}
function updatePushArrows(p, yaw) {
  for (const o of [pushAim, pushHit, pushAimM, pushHitM, pushDot, pushDotM]) o.visible = false;
  if (!last) return;
  const toMini = (v) => v.clone().sub(p).applyAxisAngle(new THREE.Vector3(0, 0, 1), -yaw);
  const ps = last.push;
  if (ps) {                                             // the live push (red), kept 1.5 s after it ends (dimmer)
    const tip = new THREE.Vector3(...ps.p), F = new THREE.Vector3(...ps.F);
    const dirv = F.clone().normalize(), len = Math.min(0.6, 0.12 + 0.25 * ps.force / 250);
    for (const a of [pushHit, pushHitM]) a.userData.mat.opacity = ps.on ? 1 : 0.45;
    placeArrow(pushHit, pushDot, tip, dirv, len);
    placeArrow(pushHitM, pushDotM, toMini(tip), dirv.clone().applyAxisAngle(new THREE.Vector3(0, 0, 1), -yaw), len);
    $("pushLive").textContent = ps.on ? `PUSHING: ${ps.force} N, ${ps.label}` : `Last push: ${ps.force} N for ${ps.dur} s, ${ps.label}`;
    return;
  }
  $("pushLive").textContent = "";
  if (!$("pushShow").checked || !last.bq) return;        // aim preview (yellow) at the chosen point
  const s = pushSpec(), q = new THREE.Quaternion(last.bq[1], last.bq[2], last.bq[3], last.bq[0]);
  const tip = new THREE.Vector3(...s.point).applyQuaternion(q).add(new THREE.Vector3(...last.pos));
  const dirv = new THREE.Vector3(...s.dir).applyAxisAngle(new THREE.Vector3(0, 0, 1), yaw);
  const len = Math.min(0.6, 0.12 + 0.25 * s.force / 250);
  placeArrow(pushAim, pushDot, tip, dirv, len);
  placeArrow(pushAimM, pushDotM, toMini(tip), new THREE.Vector3(...s.dir), len);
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
const DEFAULT_FS = { vxF: 8.5, vxB: 1, vy: 0.5, wz: 1 };   // stick / key full-scale at start-up: the protocol's command limits (4 Dec)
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
  $("cSrc").textContent = "Source: " + from;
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
  else if (k === "c") clipNow();
  else if (k === "v") recToggle();
  else if (k === "p") control({ op: "pause" });
  else if (k === "m") dashToggle();
  else if (k === "g") gaitNow();
  else if (k === "t") contactNow();
  else if (k === "escape" && dashState && dashState.active) { control({ op: "dash_abort" }); e.preventDefault(); }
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
// ---- clips: save the last pre s + next post s; recording start / stop
let clipState = null;
function clipNow() {
  const pre = parseFloat($("clipPre").value) || 10, post = parseFloat($("clipPost").value);
  control({ op: "clip", pre, post: Number.isFinite(post) ? post : 5, label: $("clipLabel").value, note: $("clipNote").value });
}
function recToggle() {
  const on = !(clipState && clipState.rec);
  control({ op: "rec", on, label: $("clipLabel").value, note: $("clipNote").value });
}
$("btnClip").onclick = $("btnClip2").onclick = clipNow;
$("btnRec").onclick = $("btnRec2").onclick = recToggle;
$("clipSub").onchange = (e) => control({ op: "clip_cfg", sub_on: e.target.checked });
try {
  const c = JSON.parse(localStorage.getItem("drivelab_clip") || "{}");
  if (c.pre) $("clipPre").value = c.pre; if (c.post !== undefined) $("clipPost").value = c.post;
} catch (e) { /* ok */ }
for (const id of ["clipPre", "clipPost"]) $(id).addEventListener("change", () => {
  try { localStorage.setItem("drivelab_clip", JSON.stringify({ pre: $("clipPre").value, post: $("clipPost").value })); } catch (e) { /* ok */ }
});
let clipListSig = "";
function onClips(m) {
  const C = m.clips; clipState = C;
  if (!C) return;
  const pend = C.pending.length ? C.pending[C.pending.length - 1] : null;
  for (const id of ["btnClip", "btnClip2"]) {
    $(id).classList.toggle("on", !!pend);
    if (pend) setLabel(id, `Saving in ${pend.remaining_s.toFixed(1)} s`); else setLabel(id, "Save clip", "C");
  }
  for (const id of ["btnRec", "btnRec2"]) {
    $(id).classList.toggle("on", !!C.rec);
    if (C.rec) setLabel(id, `Stop (${C.rec.elapsed_s.toFixed(1)} s)`, "V"); else setLabel(id, id === "btnRec" ? "Record" : "Start recording", "V");
  }
  if ($("clipSub").checked !== C.sub_on && document.activeElement !== $("clipSub")) $("clipSub").checked = C.sub_on;
  $("clipInfo").textContent = `${C.saved.length} saved this session` + (C.saving ? ` · writing ${C.saving}…` : "");
  const sig = C.saved.map((c) => c.id).join(",");
  if (sig !== clipListSig) {
    clipListSig = sig;
    const esc = (x) => String(x ?? "").replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
    $("cliplist").innerHTML = !C.saved.length ? "" : '<tr><th>#</th><th>Kind</th><th>Label</th><th>Length</th><th>Events</th><th>Limits</th><th>Folder</th></tr>'
      + C.saved.slice().reverse().map((c) => `<tr><td>${c.id}</td><td>${c.kind === "rec" ? "Recording" : "Clip"}</td><td>${esc(c.label) || "-"}</td>`
        + `<td>${c.duration_s.toFixed(1)} s</td><td>${c.n_events}</td><td>${c.n_joint_eps}</td><td class="f" title="${esc(c.folder)}">clips/${esc(c.name)}</td></tr>`).join("");
  }
}
// ---- 100 m dash: the server drives (settle, ramp, brake at 100 m); manual inputs are ignored meanwhile
let dashState = null, dashListSig = "";
function dashRamp() { const r = parseFloat($("dashRamp").value); return Number.isFinite(r) && r > 0 ? r : 2; }
function dashToggle() {
  if (dashState && dashState.active) control({ op: "dash_abort" });
  else control({ op: "dash", vmax: full("vxF"), ramp: dashRamp() });
}
$("btnDash").onclick = $("btnDash2").onclick = (e) => { dashToggle(); e.currentTarget.blur(); };
try { const r = localStorage.getItem("drivelab_dash_ramp"); if (r) $("dashRamp").value = r; } catch (e) { /* ok */ }
$("dashRamp").addEventListener("change", () => { try { localStorage.setItem("drivelab_dash_ramp", $("dashRamp").value); } catch (e) { /* ok */ } });
function onDash(m) {
  const D = m.dash; dashState = D;
  if (!D) return;
  $("dashVmax").textContent = full("vxF").toFixed(1);
  const a = D.active;
  for (const id of ["btnDash", "btnDash2"]) {
    $(id).classList.toggle("on", !!a);
    if (a) setLabel(id, "Abort dash", "Esc"); else setLabel(id, id === "btnDash" ? "100 m dash" : "Start 100 m dash", "M");
  }
  const pill = $("sDash");
  pill.hidden = !a;
  if (a) pill.textContent = `Dash: ${a.phase} · ${a.dist_m.toFixed(1)} m · ${a.speed.toFixed(2)} m/s`;
  $("dashInfo").textContent = `${D.saved.length} this run` + (D.writing ? ` · rendering ${D.writing}…` : "");
  const sig = D.saved.map((e) => `${e.id}:${e.status}`).join(",");
  if (sig === dashListSig) return;
  dashListSig = sig;
  const esc = (x) => String(x ?? "").replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  const f = (x, n, u) => (x === null || x === undefined ? "-" : `${(+x).toFixed(n)}${u}`);
  $("dashlist").innerHTML = D.saved.slice().reverse().map((e) => {
    const s = e.summary || {}, v = encodeURIComponent(e.status);
    const rows = [["100 m time", f(s.time_to_100m_s, 2, " s")],
      ["Top speed", `${f(s.top_speed_mps, 2, " m/s")} at ${f(s.top_speed_t_s, 1, " s")}`],
      ["Braking", `${f(s.braking_distance_m, 2, " m")} in ${f(s.braking_time_s, 2, " s")}`],
      ["Maximum roll / pitch", `${f(s.max_abs_roll_deg, 1, "°")} / ${f(s.max_abs_pitch_deg, 1, "°")}`],
      ["Roll while braking", `${f(s.braking_max_roll_change_deg, 1, "°")} ${esc(s.braking_tip_side || "")}`],
      ["Time in contact", shares(s.wheel_contact_pct)],
      ["Events / limit episodes", `${s.n_events ?? "-"} / ${s.n_joint_limit_episodes ?? "-"}`],
      ["Setup", `${esc(s.world || "")}, ${esc((s.payload || {}).type || "")}, ${esc(s.policy_file || "")}`]];
    const links = [`<a href="/dash/${e.id}/dash.json" target="_blank">JSON</a>`,
      e.gait ? `<a href="/dash/${e.id}/dash_gait.png?v=${v}" target="_blank">Gait plot</a>` : "",
      e.contact ? `<a href="/dash/${e.id}/dash_contact.png?v=${v}" target="_blank">Contact map</a>` : "",
      e.mp4 ? `<a href="/dash/${e.id}/dash.mp4" target="_blank">Video</a>` : ""].filter(Boolean).join(" · ");
    const img = e.png ? `<a href="/dash/${e.id}/dash_side.png?v=${v}" target="_blank" title="Open at full size"><img src="/dash/${e.id}/dash_side.png?v=${v}" alt="Side view"></a>`
      : `<span class="small">${e.status === "writing" ? "Rendering…" : "No image"}</span>`;
    return `<div class="item" title="${esc(e.session)}/dash/${esc(e.name)}"><div class="ih"><b>Dash ${e.id}: ${esc(e.outcome)}</b><span>${links}</span></div>`
      + (e.reason ? `<div class="small">${esc(e.reason)}</div>` : "")
      + `<dl>${rows.map(([k, val]) => `<dt>${k}</dt><dd>${val}</dd>`).join("")}</dl>${img}</div>`;
  }).join("");
}
// ---- gait clip: side-view gait plot of the last N seconds
let gaitListSig = "";
function gaitNow() { const n = parseFloat($("gaitLen").value); control({ op: "gait", len: Number.isFinite(n) && n > 0 ? n : 5 }); }
$("btnGait").onclick = $("btnGait2").onclick = (e) => { gaitNow(); e.currentTarget.blur(); };
try { const g = localStorage.getItem("drivelab_gait_len"); if (g) $("gaitLen").value = g; } catch (e) { /* ok */ }
$("gaitLen").addEventListener("change", () => { try { localStorage.setItem("drivelab_gait_len", $("gaitLen").value); } catch (e) { /* ok */ } });
function onGait(m) {
  const G = m.gait;
  if (!G) return;
  $("gaitInfo").textContent = `${G.saved.length} this run` + (G.writing ? ` · drawing ${G.writing}…` : "");
  const sig = G.saved.map((e) => `${e.id}:${e.status}`).join(",");
  if (sig === gaitListSig) return;
  gaitListSig = sig;
  const esc = (x) => String(x ?? "").replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  $("gaitlist").innerHTML = G.saved.slice().reverse().map((e) => {
    const v = encodeURIComponent(e.status);
    const img = e.png ? `<a href="/gait/${e.id}/gait.png?v=${v}" target="_blank" title="Open at full size"><img src="/gait/${e.id}/gait.png?v=${v}" alt="Gait plot"></a>`
      : `<span class="small">${e.status === "writing" ? "Drawing…" : esc(e.status)}</span>`;
    return `<div class="item" title="${esc(e.session)}/gait/${esc(e.name)}"><div class="ih"><b>Gait clip ${e.id}</b><a href="/gait/${e.id}/gait.json" target="_blank">JSON</a></div>`
      + `<dl><dt>Ending at</dt><dd>${e.t_end.toFixed(2)} s (last ${e.length_s} s)</dd><dt>Mean speed</dt><dd>${e.speed_mean_mps.toFixed(2)} m/s</dd></dl>${img}</div>`;
  }).join("");
}
// ---- wheel contact: live share of the time window each wheel is on the ground, and saved contact maps
const WHEELS = ["FL", "FR", "RL", "RR"];
function wheelStats() {
  if (!last || !buf.length) return;
  const t0 = buf[buf.length - 1].t - windowS;
  let i0 = buf.length - 1;
  while (i0 > 0 && buf[i0 - 1].t >= t0) i0--;
  const n = buf.length - i0, on = [0, 0, 0, 0];
  for (let i = i0; i < buf.length; i++) for (let k = 0; k < 4; k++) if (buf[i].wheels[k]) on[k]++;
  const pct = on.map((c) => (100 * c) / n);
  WHEELS.forEach((w, k) => { $("w" + w).textContent = `${w}\n${pct[k].toFixed(0)}%`; });
  if ($("wctab").offsetParent === null) return;
  const deg = (v) => `${fmt(v, 1)}°`;
  $("wcInfo").textContent = `last ${(buf[buf.length - 1].t - buf[i0].t).toFixed(1)} s`;
  $("wctab").innerHTML = "<tr><th>Wheel</th><th>Time in contact</th><th>Now</th><th>Fore</th><th>Side</th></tr>"
    + WHEELS.map((w, k) => {
      const c = last.wc && last.wc[k];
      return `<tr><td><b style="color:${FP_COL[k]}">${w}</b></td><td class="share"><div class="bar"><i style="width:${pct[k].toFixed(1)}%;background:${FP_COL[k]}"></i></div><span class="n">${pct[k].toFixed(1)}%</span></td>`
        + `<td>${last.wheels[k] ? "Ground" : "Air"}</td><td class="n">${c ? deg(c[0]) : "-"}</td><td class="n">${c ? deg(c[1]) : "-"}</td></tr>`;
    }).join("");
}
setInterval(wheelStats, 150);
let contactListSig = "";
function contactNow() { const n = parseFloat($("contactLen").value); control({ op: "contact", len: Number.isFinite(n) && n > 0 ? n : 10 }); }
$("btnContact").onclick = $("btnContact2").onclick = $("btnContact3").onclick = (e) => { contactNow(); e.currentTarget.blur(); };
try { const c = localStorage.getItem("drivelab_contact_len"); if (c) $("contactLen").value = c; } catch (e) { /* ok */ }
$("contactLen").addEventListener("change", () => { try { localStorage.setItem("drivelab_contact_len", $("contactLen").value); } catch (e) { /* ok */ } });
const shares = (p) => WHEELS.map((w) => `${w} ${p && p[w] !== null && p[w] !== undefined ? p[w].toFixed(0) + "%" : "-"}`).join("  ");
function onContact(m) {
  const C = m.contact;
  if (!C) return;
  $("contactInfo").textContent = `${C.saved.length} this run` + (C.writing ? ` · drawing ${C.writing}…` : "");
  const sig = C.saved.map((e) => `${e.id}:${e.status}`).join(",");
  if (sig === contactListSig) return;
  contactListSig = sig;
  const esc = (x) => String(x ?? "").replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  $("contactlist").innerHTML = C.saved.slice().reverse().map((e) => {
    const v = encodeURIComponent(e.status);
    const img = e.png ? `<a href="/contact/${e.id}/contact.png?v=${v}" target="_blank" title="Open at full size"><img src="/contact/${e.id}/contact.png?v=${v}" alt="Wheel contact map"></a>`
      : `<span class="small">${e.status === "writing" ? "Drawing…" : esc(e.status)}</span>`;
    return `<div class="item" title="${esc(e.session)}/contact/${esc(e.name)}"><div class="ih"><b>Contact map ${e.id}</b><a href="/contact/${e.id}/contact.json" target="_blank">JSON</a></div>`
      + `<dl><dt>Ending at</dt><dd>${e.t_end.toFixed(2)} s (last ${e.length_s} s)</dd><dt>Time in contact</dt><dd>${shares(e.contact_pct)}</dd></dl>${img}</div>`;
  }).join("");
}
$("btnPause").onclick = () => control({ op: "pause" });
$("world").onchange = (e) => { control({ op: "world", world: e.target.value }); e.target.blur(); };
// payload: type, mass, COM offset (x +-5, y +-7, z 0..14 cm above the 10 cm mount), water fill / cans, chaos
function plCfg() {
  return { type: $("plType").value, mass: +$("plMass").value, x: +$("plX").value / 100, y: +$("plY").value / 100,
           z: +$("plZ").value / 100, fill: +$("plFill").value / 100, cans: +$("plCans").value, chaos: +$("plChaos").value };
}
function plShow() {
  const t = $("plType").value;
  $("plMassV").textContent = (+$("plMass").value).toFixed(1) + " kg";
  $("plXV").textContent = fmt(+$("plX").value, 1) + " cm";
  $("plYV").textContent = fmt(+$("plY").value, 1) + " cm" + (+$("plY").value > 0 ? " L" : +$("plY").value < 0 ? " R" : "");
  $("plZV").textContent = "+" + (+$("plZ").value).toFixed(1) + " cm (" + (10 + +$("plZ").value).toFixed(1) + " above base)";
  $("plFillV").textContent = $("plFill").value + " %";
  $("plChaosV").textContent = (+$("plChaos").value).toFixed(2);
  document.querySelectorAll(".pl-water").forEach((e) => (e.style.display = t === "water" ? "" : "none"));
  document.querySelectorAll(".pl-chaos").forEach((e) => (e.style.display = t === "water" || t === "sandbag" ? "" : "none"));
  ["plMass", "plX", "plY", "plZ"].forEach((id) => ($(id).disabled = t === "none"));
}
["plType", "plMass", "plX", "plY", "plZ", "plFill", "plCans", "plChaos"].forEach((id) => ($(id).oninput = plShow));
$("plApply").onclick = () => control({ op: "payload", cfg: plCfg() });
$("plRandom").onclick = () => {
  if ($("plType").value === "none") $("plType").value = "water";
  const r = (a, b, st) => Math.round((a + Math.random() * (b - a)) / st) * st;
  $("plMass").value = r(6, 10, 0.1); $("plX").value = r(-5, 5, 0.5); $("plY").value = r(-7, 7, 0.5); $("plZ").value = r(0, 14, 0.5);
  plShow();
};
function plInit() {
  $("plType").innerHTML = Object.entries(info.payload_types).map(([k, v]) => `<option value="${k}">${v}</option>`).join("");
  const c = info.payload_cfg;
  $("plType").value = c.type; $("plMass").value = c.mass; $("plX").value = 100 * c.x; $("plY").value = 100 * c.y;
  $("plZ").value = 100 * c.z; $("plFill").value = Math.round(100 * c.fill); $("plCans").value = c.cans; $("plChaos").value = c.chaos;
  plShow();
}
pushAlongOpts(); pushDesc();
$("pushFace").onchange = () => { pushAlongOpts(); pushDesc(); };
for (const id of ["pushAlong", "pushHeight", "pushF", "pushT", "pushYaw", "pushTilt"]) $(id).oninput = $(id).onchange = pushDesc;
$("pushStraight").onclick = () => { $("pushYaw").value = 0; $("pushTilt").value = 0; pushDesc(); };
$("pushPS").onclick = () => { $("pushF").value = 250; $("pushT").value = 0.1; pushDesc(); };
$("pushGo").onclick = (e) => { control({ op: "push", ...pushSpec() }); e.target.blur(); };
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
$("btn3d").onclick = (e) => { render3d = !render3d; e.target.classList.toggle("on", render3d); e.target.textContent = render3d ? "3-D view: on" : "3-D view: off"; };
$("btnFull").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.());
$("win").onchange = (e) => (windowS = +e.target.value);
// ---- right-column tabs (remembered), control sub-tabs, health strip
function gtab(name) {
  document.querySelectorAll("#gtabs button[data-gtab]").forEach((b) => b.classList.toggle("on", b.dataset.gtab === name));
  document.querySelectorAll("#graphs section.gtab").forEach((x) => x.classList.toggle("on", x.dataset.gtab === name));
  if (name === "ev") $("gtabEv").classList.remove("alert");
  $("gwin").hidden = name === "ev" || name === "cp";
  try { localStorage.setItem("drivelab_gtab", name); } catch (e) { /* ok */ }
  if (document.body.classList.contains("show-graphs") === false && innerWidth <= 900) $("tabGraphs").click();
  setTimeout(resize, 30);
}
document.querySelectorAll("#gtabs button[data-gtab]").forEach((b) => (b.onclick = () => gtab(b.dataset.gtab)));
// ---------------------------------------------------------------- recordings browser (4 Dec 2026)
const recEsc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function recOpen(r, redo) {
  // a tab named after the clip: opening the same recording again reuses its tab instead of adding one
  const url = `/recview?s=${encodeURIComponent(r.session)}&c=${encodeURIComponent(r.clip)}${redo ? "&redo=1" : ""}`;
  window.open(url, "rec_" + (r.session + "_" + r.clip).replace(/[^A-Za-z0-9_]/g, "_"));
  setTimeout(recLoad, 1500);
}
async function recLoad() {
  let L = [];
  try { L = (await (await fetch("/recordings")).json()).recordings || []; } catch (e) { return; }
  const tb = $("recTable").querySelector("tbody");
  tb.innerHTML = L.length ? "" : "<tr><td colspan=8>No clips or recordings saved yet (Capture tab: Save clip or REC).</td></tr>";
  L.forEach((r) => {
    const tr = document.createElement("tr");
    const vid = r.job === "rendering" ? "rendering…" : r.job.startsWith("error") ? "error" : r.ready ? "ready" : "not yet";
    tr.innerHTML = `<td>${recEsc(r.when)}</td><td><b>${recEsc(r.model)}</b></td><td>${recEsc(r.world)}</td>` +
      `<td>${r.duration_s != null ? Number(r.duration_s).toFixed(1) + " s" : "-"}</td>` +
      `<td>${recEsc(r.kind)}${r.label ? " · " + recEsc(r.label) : ""}</td><td>${r.events}</td><td title="${recEsc(r.job)}">${vid}</td>` +
      `<td style="white-space:nowrap"><button class="ro">Open</button> <button class="rr" title="Render the video again">Re-render</button></td>`;
    tr.querySelector(".ro").onclick = () => recOpen(r, false);
    tr.querySelector(".rr").onclick = () => recOpen(r, true);
    tb.appendChild(tr);
  });
}
$("recRefresh").onclick = recLoad;
$("gtabRc").addEventListener("click", recLoad);
setInterval(() => { if (document.querySelector('#graphs section.gtab[data-gtab="rc"].on')) recLoad(); }, 3000);
function ctab(name) {
  document.querySelectorAll("#ctabs button").forEach((b) => b.classList.toggle("on", b.dataset.ctab === name));
  document.querySelectorAll("#ctl .box.desk[data-ctab]").forEach((x) => x.classList.toggle("act", x.dataset.ctab === name));
  try { localStorage.setItem("drivelab_ctab", name); } catch (e) { /* ok */ }
}
document.querySelectorAll("#ctabs button").forEach((b) => (b.onclick = () => ctab(b.dataset.ctab)));
document.querySelectorAll("#health .hi").forEach((h) => (h.onclick = () => gtab(h.dataset.go)));
$("sSc").onclick = () => gtab("ev");
(() => {
  let g = "ov", c = "dr";
  try { g = localStorage.getItem("drivelab_gtab") || g; c = localStorage.getItem("drivelab_ctab") || c; } catch (e) { /* ok */ }
  if (!document.querySelector(`#gtabs button[data-gtab="${g}"]`)) g = "ov";
  document.querySelectorAll("#gtabs button[data-gtab]").forEach((b) => b.classList.toggle("on", b.dataset.gtab === g));
  document.querySelectorAll("#graphs section.gtab").forEach((x) => x.classList.toggle("on", x.dataset.gtab === g));
  $("gwin").hidden = g === "ev" || g === "cp";
  ctab(c);
})();
let hsEvSeen = 0;
function hsSet(id, txt, level) {
  const el = $(id); if (!el) return;
  el.querySelector("b").textContent = txt;
  el.classList.toggle("warn", level === 1); el.classList.toggle("bad", level === 2);
}
// joint names in the 16-joint order used by q / dq / tau
const HS_J = ["FL", "FR", "RL", "RR"].flatMap((l) => ["hip", "thigh", "calf", "wheel"].map((t) => `${l}_${t}`));
function health(m) {
  // speed
  hsSet("hs_spd", `${Math.hypot(m.v[0], m.v[1]).toFixed(2)} m/s`, 0);
  // tilt: worst of roll / pitch deviation from standing, against its event threshold
  const T = m.ev && m.ev.tilt;
  if (T && T.home) {
    const dr = m.rpy[0] - T.home[0], dp = m.rpy[1] - T.home[1];
    const fr = Math.abs(dr) / T.thr.roll, fpch = T.on.pitch ? Math.abs(dp) / T.thr.pitch : 0;
    const f = Math.max(fr, fpch), w = fr >= fpch ? `roll ${dr >= 0 ? "+" : ""}${dr.toFixed(1)}°` : `pitch ${dp >= 0 ? "+" : ""}${dp.toFixed(1)}°`;
    hsSet("hs_tilt", w, f >= 1 ? 2 : f > 0.7 ? 1 : 0);
  } else hsSet("hs_tilt", `${(m.tilt || 0).toFixed(1)}°`, 0);
  // COM margin to the support polygon
  if (m.fp && m.fp.pts) {
    const P = m.fp.pts, on = [0, 1, 3, 2].filter((i) => m.wheels && m.wheels[i]);
    if (on.length >= 3) {
      const mg = fpMargin(m.fp.com, on.map((i) => [P[i][6], P[i][7]]));
      hsSet("hs_com", `${mg >= 0 ? "+" : ""}${mg.toFixed(1)} cm`, mg < 0 ? 2 : mg < 5 ? 1 : 0);
    } else hsSet("hs_com", `${on.length} wheels down`, 2);
  } else hsSet("hs_com", "n/a", 0);
  // limit circles: joints farther than their radius from standing (3-D)
  if (m.fp && m.fp.dev) {
    const rad = fpRad(); let n = 0;
    m.fp.dev.forEach((d) => d.forEach((v, k) => { if (v > rad[k]) n++; }));
    hsSet("hs_lim", `${n} out`, n ? 1 : 0);
  } else hsSet("hs_lim", "waiting", 0);
  // closest self-clearance
  if (m.cl) hsSet("hs_cl", `${m.cl.min.toFixed(1)} cm`, m.cl.min < 0 ? 2 : m.cl.min < 2 ? 1 : 0);
  else hsSet("hs_cl", "n/a", 0);
  // worst joint: torque wanted / available in that direction
  if (m.tdes && m.thi) {
    let worst = 0, wi = 0;
    for (let i = 0; i < m.tdes.length; i++) {
      const w = m.tdes[i], e = w >= 0 ? m.thi[i] : m.tlo[i];
      const r = Math.abs(w) < 1e-6 ? 0 : w * e > 1e-9 ? w / e : 99;
      if (r > worst) { worst = r; wi = i; }
    }
    hsSet("hs_jt", `${HS_J[wi]} ${worst >= 9.99 ? ">999" : (100 * worst).toFixed(0)}%`, worst > 1.01 ? 2 : worst > 0.85 ? 1 : 0);
  }
  // events: badge on the Events tab when something new happened while it was not open
  const n = m.ev ? m.ev.n : 0;
  if (n > hsEvSeen && !$("gtabEv").classList.contains("on")) $("gtabEv").classList.add("alert");
  if (n < hsEvSeen) $("gtabEv").classList.remove("alert");
  hsEvSeen = n;
}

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
  {  // tab title names the model and port, so several DriveLab tabs stay recognisable (4 Dec)
    const pp = String(info.policy || "").split("/"), i = pp.lastIndexOf("submission");
    const model = i > 0 ? pp[i - 1] : (pp.pop() || "policy").replace(/\.pt$/, "");
    document.title = `DriveLab · ${model} · ${info.world || ""}${info.wheel_armature != null ? ` · wheels locked (armature ${info.wheel_armature})` : ""} · :${location.port || 80}`;
  }
  const tw = info.twist;
  (info.limits || []).slice(0, 4).forEach((J, k) => (TAU_LIM[k] = J.effort));   // peak torque of the motor law in use
  if (tw) { env.vxF = tw.lin_vel_x[1]; env.vxB = -tw.lin_vel_x[0]; env.vy = Math.max(...tw.lin_vel_y.map(Math.abs)); env.wz = Math.max(...tw.ang_vel_z.map(Math.abs)); }
  // default full-scale = the protocol's command limits: vx -1..8.5 m/s, |vy| 0.5 m/s, |wz| 1 rad/s, clamped to the trained envelope
  // (deploy.yaml) unless 'Allow commands outside the trained envelope' is ticked (off by default since 4 Dec)
  maxes.vxF.value = DEFAULT_FS.vxF; maxes.vxB.value = DEFAULT_FS.vxB; maxes.vy.value = DEFAULT_FS.vy; maxes.wz.value = DEFAULT_FS.wz;
  $("unlock").title = `Trained envelope (deploy.yaml): vx ${-env.vxB}…${env.vxF} m/s, |vy| ${env.vy} m/s, |wz| ${env.wz} rad/s`;
  const sel = $("world");
  sel.innerHTML = info.worlds.map((w) => `<option>${w}</option>`).join("");
  sel.value = info.world;
  plInit();
  $("logPath").textContent = "Log: " + info.log;
  $("polPath").textContent = "Policy: " + info.policy.split("/").slice(-3).join("/");
  buildJointTable();
  poseInit();
  resize();
  await loadScene(info.scene);
  connect();
  update();
  requestAnimationFrame(frame);
})();
