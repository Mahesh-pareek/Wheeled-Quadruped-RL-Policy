"""Command-sweep video of one policy: vx sweep, sideways (vy), yaw, each at friction 0.4 and 0.2, joined into one webm.

    python scripts/mjlab/generate_video_clips.py <policy.pt> <deploy.yaml> <out dir> [--label NAME] [--vx-max 7] [--vx-step 1]
        [--mu 0.4,0.2] [--duration 10] [--jobs 6] [--plan plan.csv] [--curve bench] [--keep-clips]
        [--backtester DIR] [--python PY]

--backtester is the extracted backtester release (it needs the release scripts/sim2sim_mujoco_dhav1w.py, which has
--friction-scale; the repo's scripts/ copy is older). Default: $XT_BACKTESTER, else logs/backtest/_release.
--python is the interpreter for the simulator. Default: $XT_PYTHON, else this interpreter.

Every subpart is one flat-ground run in the backtester's simulator (sim2sim --analyze; timestep unchanged), started
from standstill, then a kinematic replay of the logged base pose + joint angles through two cameras that follow the
robot: FRONT (looking at the robot's face) and SIDE (its left side). Under them a HUD with the subpart number,
group, friction, commanded vs measured vx / vy / yaw rate, body height and t, plus vx / vy / yaw / height traces
with a moving cursor. Measured values on the HUD are 0.25 s moving averages of the logged body-frame velocities.

Default plan (per friction value, in this order):
    vx   : vx = 1, 2, ..., vx-max                      (vy = 0, yaw = 0)
    vy   : vy = 0, 0.5, 1.0 at vx 0                    (--vy-values, --side-vx to change)
    yaw  : yaw = 0, 0.5, 1.0 at vx 0                   (--yaw-values, --side-vx to change)
--plan CSV replaces it: header "group,vx,vy,wz" and one row per subpart (each row runs at every --mu value).

Friction: the floor's sliding friction is 0.8 and it has contact priority, so mu is applied as the simulator's
--friction-scale mu/0.8. Outputs <out>/<label>_sweep.webm and <out>/<label>_sweep.csv (one row per subpart:
mean measured vx/vy/yaw over the last half, min/max height, fell). Raw simulator output is deleted after each clip.
"""
import argparse
import csv
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BT = Path(os.environ.get("XT_BACKTESTER", ROOT / "logs/backtest/_release"))
XML = BT / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
PY = Path(os.environ.get("XT_PYTHON", sys.executable))
FLOOR_MU = 0.8
FPS = 25
CW, CH = 640, 420              # one camera tile; video = 2 tiles wide
HW, HH = 2 * CW, 300           # HUD strip under the cameras
TXT_W = 470                    # HUD text column; traces use the rest
STANCE = 0.446
VIEWS = (("FRONT", 180.0, -10.0), ("SIDE", 90.0, -6.0))
SMOOTH_S = 0.25


def default_plan(vx_max, vx_step, vy_values=(0.0, 0.5, 1.0), yaw_values=(0.0, 0.5, 1.0), side_vx=(0.0,)):
    p, v = [], 1.0
    while v <= vx_max + 1e-9:
        p.append(("vx", round(v, 3), 0.0, 0.0)); v += vx_step
    for vx in side_vx:
        for vy in vy_values:
            p.append(("vy", float(vx), float(vy), 0.0))
    for vx in side_vx:
        for wz in yaw_values:
            p.append(("yaw", float(vx), 0.0, float(wz)))
    return p


def run_sim(policy, deploy, vx, vy, wz, mu, dur, out, curve):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "XT_ACT_CURVE")}
    env.update(OMP_NUM_THREADS="1", MUJOCO_GL="egl")
    if curve:
        env["XT_ACT_CURVE"] = curve
    cmd = [str(PY), "-I", "scripts/sim2sim_mujoco_dhav1w.py", "-m", str(XML.relative_to(BT)), "-p", str(policy),
           "--deploy-cfg", str(deploy), "--cmd-vel", str(vx), str(vy), str(wz), "--duration", str(dur), "--seed", "7",
           "--friction-scale", f"{mu / FLOOR_MU:.6f}", "--analyze", "--analyze-dir", str(out), "--plot-format", "none"]
    r = subprocess.run(cmd, cwd=BT, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if not (out / "timeseries_policy.csv").exists():
        raise RuntimeError(f"sim failed for vx={vx} vy={vy} wz={wz} mu={mu}:\n{r.stderr[-2000:]}")


def load(out):
    P = list(csv.DictReader(open(out / "timeseries_policy.csv")))
    pol = {k: np.array([float(r[k]) for r in P]) for k in P[0]}
    q_t, q_rows = [], []
    with open(out / "timeseries_sim.csv") as f:
        rd = csv.reader(f)
        head = next(rd)
        jn = [h[2:] for h in head if h.startswith("q_")]
        ci = [head.index("q_" + j) for j in jn]
        for i, row in enumerate(rd):
            if i % 20 == 0:
                q_t.append(float(row[0])); q_rows.append([float(row[c]) for c in ci])
    return pol, jn, np.array(q_t), np.array(q_rows)


def rpy_quat(r, p, y):
    cr, sr, cp, sp, cy, sy = np.cos(r / 2), np.sin(r / 2), np.cos(p / 2), np.sin(p / 2), np.cos(y / 2), np.sin(y / 2)
    return np.array([cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
                     cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy])


def smooth(t, x):
    dt = max(float(np.median(np.diff(t))), 1e-3) if len(t) > 1 else 0.02
    n = max(1, int(round(SMOOTH_S / dt)))
    k = np.ones(n) / n
    return np.convolve(np.pad(x, (n - 1, 0), mode="edge"), k, mode="valid")


def trace_panel(pol, dur):
    t = pol["t"]
    W, H = HW - TXT_W, HH
    fig, ax = plt.subplots(4, 1, figsize=(W / 100, H / 100), dpi=100, sharex=True)
    rows = (("vx", "cmd_vx", "v_x"), ("vy", "cmd_vy", "v_y"), ("yaw", "cmd_wz", "w_z"))
    for a, (lab, c, v) in zip(ax, rows):
        a.plot(t, pol[c], color="#c0392b", lw=1.4, ls="--")
        a.plot(t, pol[v], color="#1f5fa8", lw=1.0)
        lo = min(float(pol[c].min()), float(pol[v].min())) - 0.2; hi = max(float(pol[c].max()), float(pol[v].max())) + 0.2
        a.set_ylim(lo, hi); a.set_ylabel(lab, fontsize=7); a.grid(alpha=0.3); a.tick_params(labelsize=6)
    ax[3].plot(t, pol["base_z"], color="#1f5fa8", lw=1.0); ax[3].axhline(STANCE, color="#555", ls=":", lw=1)
    ax[3].set_ylim(0.0, 0.65); ax[3].set_ylabel("height", fontsize=7); ax[3].grid(alpha=0.3); ax[3].tick_params(labelsize=6)
    ax[3].set_xlim(0, dur); ax[3].set_xlabel("t [s]   (red dashed = command, blue = measured)", fontsize=7)
    fig.tight_layout(pad=0.4)
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    x0 = ax[3].transData.transform((0, 0))[0]; x1 = ax[3].transData.transform((dur, 0))[0]
    top = int(img.shape[0] - ax[0].get_window_extent().y1); bot = int(img.shape[0] - ax[3].get_window_extent().y0)
    plt.close(fig)
    return img, (lambda tt: int(round(x0 + (x1 - x0) * tt / dur))), top, bot


def fonts():
    try:
        return ImageFont.truetype("DejaVuSansMono-Bold.ttf", 22), ImageFont.truetype("DejaVuSansMono.ttf", 18)
    except OSError:
        f = ImageFont.load_default(); return f, f


def clip(job):
    """Simulate + render one subpart. Returns (summary row, webm path)."""
    import imageio_ffmpeg
    import mujoco
    (idx, total, group, vx, vy, wz, mu, a) = job
    big, small = fonts()
    tmp = Path(tempfile.mkdtemp(dir=a["tmp"]))
    try:
        run_sim(a["policy"], a["deploy"], vx, vy, wz, mu, a["duration"], tmp / "a", a["curve"])
        pol, jn, qt, qq = load(tmp / "a")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    dur = a["duration"]
    fell = bool(pol["t"][-1] < dur - 0.1)
    sm = {k: smooth(pol["t"], pol[k]) for k in ("v_x", "v_y", "w_z")}
    m = mujoco.MjModel.from_xml_path(str(XML))
    m.vis.global_.offwidth = max(m.vis.global_.offwidth, CW); m.vis.global_.offheight = max(m.vis.global_.offheight, CH)
    d = mujoco.MjData(m)
    free = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE][0]
    fadr = m.jnt_qposadr[free]
    jadr = [m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in jn]
    rnd = mujoco.Renderer(m, CH, CW)
    cam = mujoco.MjvCamera(); cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    panel, cx, ytop, ybot = trace_panel(pol, dur)
    out = Path(a["clips"]) / f"{idx:03d}.webm"
    w = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt",
                          "rgb24", "-s", f"{HW}x{CH + HH}", "-r", str(FPS), "-i", "-", "-c:v", "libvpx-vp9", "-b:v", "0",
                          "-crf", "38", "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1", "-pix_fmt",
                          "yuv420p", str(out)], stdin=subprocess.PIPE)
    sub = f"subpart {idx}/{total}  [{group}]"
    for k in range(int(round(dur * FPS))):
        tt = k / FPS
        i = min(int(np.searchsorted(pol["t"], tt)), len(pol["t"]) - 1)
        j = min(int(np.searchsorted(qt, tt)), len(qt) - 1)
        d.qpos[:] = m.qpos0
        d.qpos[fadr:fadr + 3] = (pol["base_x"][i], pol["base_y"][i], pol["base_z"][i])
        d.qpos[fadr + 3:fadr + 7] = rpy_quat(pol["roll"][i], pol["pitch"][i], pol["yaw"][i])
        for adr, v in zip(jadr, qq[j]):
            d.qpos[adr] = v
        mujoco.mj_forward(m, d)
        yaw = np.degrees(pol["yaw"][i])
        tiles = []
        for vname, daz, el in VIEWS:
            cam.lookat[:] = (pol["base_x"][i], pol["base_y"][i], 0.28)
            cam.distance = 2.0; cam.azimuth = yaw + daz; cam.elevation = el
            rnd.update_scene(d, cam); im = Image.fromarray(rnd.render())
            dr = ImageDraw.Draw(im)
            dr.rectangle([0, 0, 120, 34], fill=(0, 0, 0)); dr.text((10, 5), vname, fill=(255, 255, 255), font=big)
            if fell and tt >= pol["t"][-1]:
                dr.text((CW // 2 - 60, CH // 2), "FELL / ENDED", fill=(230, 40, 40), font=big)
            tiles.append(np.asarray(im))
        hud = Image.new("RGB", (HW, HH), (250, 250, 250)); dr = ImageDraw.Draw(hud)
        dr.text((14, 10), sub, fill=(0, 0, 0), font=big)
        dr.text((14, 44), f"friction mu {mu:.1f}    t {tt:4.1f} s", fill=(0, 0, 0), font=small)
        dr.text((14, 84), "            vx     vy    yaw", fill=(80, 80, 80), font=small)
        dr.text((14, 110), f"command  {pol['cmd_vx'][i]:6.2f} {pol['cmd_vy'][i]:6.2f} {pol['cmd_wz'][i]:6.2f}",
                fill=(192, 57, 43), font=small)
        dr.text((14, 136), f"measured {sm['v_x'][i]:6.2f} {sm['v_y'][i]:6.2f} {sm['w_z'][i]:6.2f}",
                fill=(31, 95, 168), font=small)
        dr.text((14, 176), f"body height {pol['base_z'][i]:.3f} m", fill=(0, 0, 0), font=small)
        dr.text((14, 206), "units: m/s, yaw rad/s", fill=(120, 120, 120), font=small)
        dr.text((14, 236), a["label"][:40], fill=(120, 120, 120), font=small)
        p = Image.fromarray(panel.copy()); pd = ImageDraw.Draw(p)
        x = cx(min(tt, dur)); pd.line([(x, ytop), (x, ybot)], fill=(30, 30, 30), width=2)
        hud.paste(p, (TXT_W, 0))
        frame = np.concatenate([np.concatenate(tiles, 1), np.asarray(hud)], 0)
        w.stdin.write(frame.tobytes())
    w.stdin.close(); w.wait()
    rnd.close()
    late = pol["t"] >= min(dur / 2, pol["t"][-1] / 2)
    row = dict(subpart=idx, group=group, mu=mu, cmd_vx=vx, cmd_vy=vy, cmd_wz=wz,
               vx=round(float(pol["v_x"][late].mean()), 3), vy=round(float(pol["v_y"][late].mean()), 3),
               wz=round(float(pol["w_z"][late].mean()), 3), height_min=round(float(pol["base_z"].min()), 3),
               height_max=round(float(pol["base_z"].max()), 3), fell=fell)
    print(f"[sweep] {idx:3d}/{total} {group:3s} mu {mu} cmd ({vx}, {vy}, {wz}) -> vx {row['vx']:.2f} vy {row['vy']:.2f} "
          f"yaw {row['wz']:.2f} height {row['height_min']:.3f}-{row['height_max']:.3f} fell {fell}", flush=True)
    return row, str(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("policy"); ap.add_argument("deploy"); ap.add_argument("out")
    ap.add_argument("--label", default="policy")
    ap.add_argument("--vx-max", type=float, default=7.0); ap.add_argument("--vx-step", type=float, default=1.0)
    ap.add_argument("--mu", default="0.4,0.2", help="friction values, each must be 0.2 or 0.4 unless --any-mu")
    ap.add_argument("--any-mu", action="store_true")
    ap.add_argument("--duration", type=float, default=10.0)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--vy-values", default="0,0.5,1.0"); ap.add_argument("--yaw-values", default="0,0.5,1.0")
    ap.add_argument("--side-vx", default="0", help="forward commands the vy / yaw subparts run at, e.g. 0,2")
    ap.add_argument("--plan", help="CSV group,vx,vy,wz replacing the default plan")
    ap.add_argument("--curve", default="", help="XT_ACT_CURVE for the sim, e.g. bench for bench-motor policies")
    ap.add_argument("--keep-clips", action="store_true")
    ap.add_argument("--backtester", help="backtester release dir (default $XT_BACKTESTER or logs/backtest/_release)")
    ap.add_argument("--python", help="python for the simulator (default $XT_PYTHON or this interpreter)")
    a = ap.parse_args()
    # Workers re-import this module, so pass the paths through the environment.
    if a.backtester:
        os.environ["XT_BACKTESTER"] = str(Path(a.backtester).resolve())
    if a.python:
        os.environ["XT_PYTHON"] = str(Path(a.python).resolve())
    global BT, XML, PY
    BT = Path(os.environ.get("XT_BACKTESTER", BT)); PY = Path(os.environ.get("XT_PYTHON", PY))
    XML = BT / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
    if not (BT / "scripts/sim2sim_mujoco_dhav1w.py").exists() or not XML.exists():
        raise SystemExit(f"backtester not found at {BT} (pass --backtester)")
    mus = [float(x) for x in a.mu.split(",")]
    if not a.any_mu and any(m not in (0.2, 0.4) for m in mus):
        raise SystemExit("--mu values must be 0.2 or 0.4 (pass --any-mu to override)")
    if a.plan:
        plan = [(r["group"], float(r["vx"]), float(r["vy"]), float(r["wz"])) for r in csv.DictReader(open(a.plan))]
    else:
        fl = lambda x: tuple(float(v) for v in x.split(","))
        plan = default_plan(a.vx_max, a.vx_step, fl(a.vy_values), fl(a.yaw_values), fl(a.side_vx))
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    clips = out / f"{a.label}_clips"; clips.mkdir(exist_ok=True)
    tmpd = Path(os.environ.get("CLAUDE_TMP", tempfile.gettempdir())); tmpd.mkdir(parents=True, exist_ok=True)
    args = dict(policy=str(Path(a.policy).resolve()), deploy=str(Path(a.deploy).resolve()), duration=a.duration,
                curve=a.curve, label=a.label, clips=str(clips), tmp=str(tmpd))
    jobs, n = [], 0
    total = len(plan) * len(mus)
    for mu in mus:
        for g, vx, vy, wz in plan:
            n += 1; jobs.append((n, total, g, vx, vy, wz, mu, args))
    with ProcessPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        res = list(ex.map(clip, jobs))
    res.sort(key=lambda r: r[0]["subpart"])
    with open(out / f"{a.label}_sweep.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(res[0][0])); wr.writeheader(); wr.writerows(r[0] for r in res)
    import imageio_ffmpeg
    lst = clips / "list.txt"; lst.write_text("".join(f"file '{Path(p).name}'\n" for _, p in res))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                    str(lst), "-c", "copy", str(out / f"{a.label}_sweep.webm")], check=True)
    if not a.keep_clips:
        shutil.rmtree(clips)
    print(f"[sweep] done: {out / (a.label + '_sweep.webm')} ({total} subparts x {a.duration:g} s), "
          f"table {out / (a.label + '_sweep.csv')}")


if __name__ == "__main__":
    main()
