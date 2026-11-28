// 3D replay of a scored run: the MuJoCo scene (static geoms, meshes, height fields) rebuilt with three.js the way
// DriveLab's live view does, then the recorded per-step poses of every moving geom played back.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);

function checkerTexture() {
  const cv = document.createElement("canvas");
  cv.width = cv.height = 128;
  const g = cv.getContext("2d");
  g.fillStyle = "#1d2a38"; g.fillRect(0, 0, 128, 128);
  g.fillStyle = "#16212d"; g.fillRect(0, 0, 64, 64); g.fillRect(64, 64, 64, 64);
  g.strokeStyle = "#3a4c60"; g.lineWidth = 2; g.strokeRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(cv);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export class Replay {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0a0e13);
    this.scene.fog = new THREE.Fog(0x0a0e13, 30, 90);
    this.camera = new THREE.PerspectiveCamera(50, 1, 0.05, 400);
    this.camera.position.set(-3, -2, 1.5);
    this.orbit = new OrbitControls(this.camera, canvas);
    this.orbit.enabled = false;
    this.scene.add(new THREE.HemisphereLight(0xdfe9ff, 0x2a2f36, 1.6));
    const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(3, -4, 8); this.scene.add(sun);
    this.world = new THREE.Group(); this.dyn = new THREE.Group(); this.scene.add(this.world, this.dyn);
    this.mats = new Map(); this.meshes = new Map(); this.hfields = new Map();
    this.camMode = "chase"; this.frame = 0; this.frames = null; this.nDyn = 0; this.objs = [];
    this.trail = null; this.center = new THREE.Vector3(); this.heading = new THREE.Vector3(1, 0, 0);
    this.highlight = null;
    new ResizeObserver(() => this.resize()).observe(canvas);
    const loop = () => { requestAnimationFrame(loop); this.render(); };
    loop();
  }
  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }
  material(rgba) {
    const k = rgba.join(",");
    if (!this.mats.has(k)) this.mats.set(k, new THREE.MeshStandardMaterial({ color: new THREE.Color(rgba[0], rgba[1], rgba[2]), roughness: 0.75, metalness: 0.08, transparent: rgba[3] < 0.99, opacity: rgba[3] }));
    return this.mats.get(k);
  }
  async mesh(world, id) {
    const k = `${world}:${id}`;
    if (!this.meshes.has(k)) this.meshes.set(k, fetch(`/api/scene/${world}/mesh_${id}.bin`).then((r) => r.arrayBuffer()).then((ab) => {
      const [nv, nf] = new Uint32Array(ab, 0, 2);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(ab, 8, nv * 3), 3));
      geo.setIndex(new THREE.BufferAttribute(new Uint32Array(ab, 8 + nv * 12, nf * 3), 1));
      geo.computeVertexNormals(); return geo;
    }));
    return this.meshes.get(k);
  }
  async hfield(world, id) {
    const k = `${world}:${id}`;
    if (!this.hfields.has(k)) this.hfields.set(k, fetch(`/api/scene/${world}/hfield_${id}.bin`).then((r) => r.arrayBuffer()).then((ab) => {
      const [nr, nc] = new Uint32Array(ab, 0, 2);
      const [sx, sy, top] = new Float32Array(ab, 8, 4);
      const z = new Float32Array(ab, 24, nr * nc), pos = new Float32Array(nr * nc * 3), idx = [];
      for (let r = 0; r < nr; r++) for (let c = 0; c < nc; c++) { const i = r * nc + c; pos[3 * i] = -sx + (2 * sx * c) / (nc - 1); pos[3 * i + 1] = -sy + (2 * sy * r) / (nr - 1); pos[3 * i + 2] = z[i] * top; }
      for (let r = 0; r < nr - 1; r++) for (let c = 0; c < nc - 1; c++) { const a = r * nc + c, b = a + 1, d = a + nc, e = d + 1; idx.push(a, b, e, a, e, d); }
      const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3)); geo.setIndex(idx); geo.computeVertexNormals(); return geo;
    }));
    return this.hfields.get(k);
  }
  async geom(world, gd) {
    const s = gd.size; let geo, mat = this.material(gd.rgba);
    switch (gd.type) {
      case 0: { const hx = s[0] > 0 ? s[0] : 200, hy = s[1] > 0 ? s[1] : 200; geo = new THREE.PlaneGeometry(2 * hx, 2 * hy); const tex = checkerTexture(); tex.repeat.set(hx, hy); mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95 }); break; }
      case 1: geo = await this.hfield(world, gd.hfield); mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(gd.rgba[0], gd.rgba[1], gd.rgba[2]), roughness: 1 }); break;
      case 2: geo = new THREE.SphereGeometry(s[0], 20, 14); break;
      case 3: geo = new THREE.CapsuleGeometry(s[0], 2 * s[1], 6, 16); geo.rotateX(Math.PI / 2); break;
      case 4: geo = new THREE.SphereGeometry(1, 20, 14); geo.scale(s[0], s[1], s[2]); break;
      case 5: geo = new THREE.CylinderGeometry(s[0], s[0], 2 * s[1], 24); geo.rotateX(Math.PI / 2); break;
      case 6: geo = new THREE.BoxGeometry(2 * s[0], 2 * s[1], 2 * s[2]); break;
      case 7: geo = await this.mesh(world, gd.mesh); break;
      default: return null;
    }
    const m = new THREE.Mesh(geo, mat); m.matrixAutoUpdate = false; return m;
  }
  async load(world, scene, replayBuffer) {
    this.world.clear(); this.dyn.clear(); this.objs = [];
    for (const gd of scene.static) {
      const o = await this.geom(world, gd); if (!o) continue;
      o.position.set(...gd.pos); o.quaternion.set(gd.quat[1], gd.quat[2], gd.quat[3], gd.quat[0]); o.updateMatrix(); this.world.add(o);
    }
    for (const gd of scene.dynamic) {
      const o = await this.geom(world, gd); this.objs.push(o ? { o, robot: gd.robot, base: o.material } : null);
      if (o) this.dyn.add(o);
    }
    const [nf, nd] = new Uint32Array(replayBuffer, 0, 2);
    this.nFrames = nf; this.nDyn = nd; this.frames = new Float32Array(replayBuffer, 8, nf * nd * 12);
    // robot centroid per frame (camera target) and a path trail
    this.centers = new Float32Array(nf * 3);
    const robotIdx = scene.dynamic.map((g, i) => (g.robot ? i : -1)).filter((i) => i >= 0);
    for (let f = 0; f < nf; f++) {
      let cx = 0, cy = 0, cz = 0;
      for (const i of robotIdx) { const o = (f * nd + i) * 12; cx += this.frames[o]; cy += this.frames[o + 1]; cz += this.frames[o + 2]; }
      const n = Math.max(1, robotIdx.length); this.centers[3 * f] = cx / n; this.centers[3 * f + 1] = cy / n; this.centers[3 * f + 2] = cz / n;
    }
    if (this.trail) this.scene.remove(this.trail);
    const pts = []; for (let f = 0; f < nf; f += 2) pts.push(new THREE.Vector3(this.centers[3 * f], this.centers[3 * f + 1], 0.02));
    this.trail = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x4cc2ff, transparent: true, opacity: 0.55 }));
    this.scene.add(this.trail);
    // 10 m gates along the spawn heading
    const s0 = new THREE.Vector3(this.centers[0], this.centers[1], 0), s1 = new THREE.Vector3(this.centers[3 * Math.min(nf - 1, 60)], this.centers[3 * Math.min(nf - 1, 60) + 1], 0);
    const dir = s1.clone().sub(s0); dir.z = 0; if (dir.length() < 0.1) dir.set(1, 0, 0); dir.normalize();
    const side = new THREE.Vector3(-dir.y, dir.x, 0);
    const marks = new THREE.Group();
    for (let m = 10; m <= 100; m += 10) {
      const p = s0.clone().addScaledVector(dir, m);
      const g = new THREE.BufferGeometry().setFromPoints([p.clone().addScaledVector(side, -1.5).setZ(0.01), p.clone().addScaledVector(side, 1.5).setZ(0.01)]);
      marks.add(new THREE.Line(g, new THREE.LineBasicMaterial({ color: m === 100 ? 0x4ade80 : 0x3a4c60 })));
    }
    if (this.marks) this.scene.remove(this.marks); this.marks = marks; this.scene.add(marks);
    this.setFrame(0);
  }
  setFrame(f) {
    if (!this.frames) return;
    f = Math.max(0, Math.min(this.nFrames - 1, Math.round(f))); this.frame = f;
    const g = this.frames, nd = this.nDyn, m4 = new THREE.Matrix4();
    for (let i = 0; i < nd; i++) {
      const e = this.objs[i]; if (!e) continue; const o = (f * nd + i) * 12;
      m4.set(g[o + 3], g[o + 4], g[o + 5], g[o], g[o + 6], g[o + 7], g[o + 8], g[o + 1], g[o + 9], g[o + 10], g[o + 11], g[o + 2], 0, 0, 0, 1);
      e.o.matrix.copy(m4);
    }
    const c = this.centers; this.center.set(c[3 * f], c[3 * f + 1], c[3 * f + 2]);
    const fb = Math.max(0, f - 8), d = new THREE.Vector3(c[3 * f] - c[3 * fb], c[3 * f + 1] - c[3 * fb + 1], 0);
    if (d.length() > 0.05) this.heading.lerp(d.normalize(), 0.25).normalize();
  }
  setCam(mode) { this.camMode = mode; this.orbit.enabled = mode === "orbit"; if (mode === "orbit") { this.orbit.target.copy(this.center); } }
  render() {
    if (!this.frames) return;
    const c = this.center, h = this.heading, side = new THREE.Vector3(-h.y, h.x, 0);
    const cam = this.camera;
    switch (this.camMode) {
      case "chase": cam.position.copy(c).addScaledVector(h, -2.6).add(new THREE.Vector3(0, 0, 1.1)); cam.lookAt(c.x + h.x, c.y + h.y, c.z); break;
      case "side": cam.position.copy(c).addScaledVector(side, -3.2).add(new THREE.Vector3(0, 0, 0.5)); cam.lookAt(c); break;
      case "front": cam.position.copy(c).addScaledVector(h, 3.0).add(new THREE.Vector3(0, 0, 0.6)); cam.lookAt(c); break;
      case "top": cam.position.set(c.x, c.y, c.z + 6); cam.up.set(h.x, h.y, 0); cam.lookAt(c); cam.up.set(0, 0, 1); break;
      case "close": cam.position.copy(c).addScaledVector(side, -1.1).addScaledVector(h, 0.6).add(new THREE.Vector3(0, 0, 0.25)); cam.lookAt(c); break;
      case "trackside": cam.position.set(this.centers[0] + 50 * h.x - 12 * side.x, this.centers[1] + 50 * h.y - 12 * side.y, 3); cam.lookAt(c); break;
      case "orbit": this.orbit.target.lerp(c, 0.3); this.orbit.update(); break;
    }
    this.renderer.render(this.scene, cam);
  }
}
