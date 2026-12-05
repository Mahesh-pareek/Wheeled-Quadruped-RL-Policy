"""Video clips with live panels, and three close-up pictures at the event, drawn from the saved poses.
usage: clips.py WORKERS BUDGET_SECONDS [--smoke]"""
import os
import gzip
import json
import math
import sys
import time
import traceback
from multiprocessing import get_context

import numpy as np

import common

RES = common.RES
OUT = RES / "clips"
CAP = int(os.environ.get("CLIP_CAP", "400"))
W, H, PW = 640, 480, 400


def metrics():
    out = {}
    for f in (RES / "metrics").glob("*.jsonl"):
        for line in open(f):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            out[m["id"]] = m
    return out


def select(M, cap=CAP):
    """Falls first, then one per event type per block and terrain, one per gait regime and terrain, and the dashes."""
    chosen, why = [], {}

    def add(m, reason, ev=None):
        if m["id"] in why or len(chosen) >= cap:
            return
        why[m["id"]] = 1
        chosen.append(dict(id=m["id"], data=m["data"], reason=reason, event=ev, block=m["block"], terrain=m["terrain"],
                           name=m["name"], payload=m["payload"], latency=m["latency"]))
    ms = sorted(M.values(), key=lambda m: m["id"])
    for m in (m for m in ms if m["block"] == "G"):
        add(m, "100 m dash")
    count = {}
    falls = [m for m in ms if m["fell"] is not None]
    for per in (1, 3):
        for m in falls:
            key = (m["block"], m["terrain"])
            if m["id"] not in why and count.get(key, 0) < per and sum(c["reason"] == "fall" for c in chosen) < 220:
                count[key] = count.get(key, 0) + 1
                add(m, "fall", next((e for e in m["events"] if e["severity"] == "fall"), None))
    seen = set()
    for eid in ("E3", "E1", "E4", "E5"):
        for m in ms:
            ev = next((e for e in m["events"] if e["id"] == eid), None)
            key = (eid, m["block"], m["terrain"])
            if ev and key not in seen and m["id"] not in why:
                seen.add(key)
                add(m, ev["label"], ev)
    for m in ms:
        g = m.get("gait")
        if g and m["block"] in ("A1", "A2", "A3"):
            key = ("gait", g["name"], m["terrain"])
            if key not in seen and m["id"] not in why:
                seen.add(key)
                add(m, "gait: " + g["name"])
    return chosen


def one(item):
    out = OUT / f"run_{item['id']:05d}"
    if (out / "info.json").exists():
        return "kept"
    if time.time() > item["deadline"]:
        return "late"
    try:
        make(item, out)
        return "ok"
    except Exception:  # noqa: BLE001
        (RES / "errors").mkdir(exist_ok=True)
        (RES / "errors" / f"clip_{item['id']:05d}.{int(time.time())}.txt").write_text(traceback.format_exc())
        return "error"


def make(item, out):
    import imageio.v2 as imageio
    import mujoco
    from PIL import Image, ImageDraw, ImageFont

    D = json.load(gzip.open(RES / item["data"], "rt"))
    case, rec = D["case"], D["rec"]
    sim = common.make_sim(case["terrain"], __import__("cases").PAYLOADS[case["payload"]])
    m, d = sim.model, sim.data
    n = len(rec["t"])
    ev = item.get("event")
    if item["block"] == "G":
        k0, k1, step = D["i_cmd"], n, 4
    elif ev:
        k = int(ev["t"] / 0.02)
        k0, k1, step = max(0, k - 250), min(n, k + 100), 2
    else:
        k0, k1, step = D["i_cmd"], min(n, D["i_cmd"] + 400), 2
    out.mkdir(parents=True, exist_ok=True)
    ren = mujoco.Renderer(m, H, W)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    font, small = ImageFont.load_default(size=15), ImageFont.load_default(size=12)
    base_rgba = m.geom_rgba.copy()
    base_mat = m.geom_matid.copy()
    gid = lambda nm: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, nm + "_collision")   # noqa: E731
    jn = D["joints"]
    eff = [77.4 if "calf" in j else (14.0 if "wheel" in j else 38.7) for j in jn]
    video = out / "clip.mp4"
    wr = imageio.get_writer(str(video), fps=int(round(1 / (0.02 * step))), codec="libx264", quality=None,
                            ffmpeg_params=["-crf", "30", "-preset", "veryfast"], macro_block_size=8, pixelformat="yuv420p")
    hist = []
    for k in range(k0, k1, step):
        d.qpos[:] = rec["qpos"][k]
        mujoco.mj_forward(m, d)
        base = d.xpos[sim.base_id]
        yaw = math.degrees(rec["yaw"][k])
        cam.lookat[:] = base
        cam.distance, cam.elevation, cam.azimuth = 2.4, -16, yaw + 125
        ren.update_scene(d, cam)
        img = Image.new("RGB", (W + PW, H), (18, 20, 24))
        img.paste(Image.fromarray(ren.render()), (0, 0))
        g = ImageDraw.Draw(img)
        t = rec["t"][k]
        g.text((10, 8), f"{item['terrain']}  {item['name']}  payload {item['payload']}  latency {item['latency']:g} ms",
               font=small, fill=(255, 255, 255))
        g.text((10, 24), f"t = {t:5.2f} s", font=font, fill=(255, 255, 255))
        x0, y = W + 12, 10
        cmd, v, rates = rec["cmd"][k], rec["v"][k], rec["rates"][k]
        for lab, c, a, lim in (("vx m/s", cmd[0], v[0], 9.0), ("vy m/s", cmd[1], v[1], 0.8), ("wz rad/s", cmd[2], rates[2], 1.6)):
            g.text((x0, y), f"{lab:9s} cmd {c:5.2f}  got {a:5.2f}", font=small, fill=(220, 220, 220))
            mid = x0 + 180
            g.line((x0, y + 20, x0 + 360, y + 20), fill=(70, 70, 70))
            g.rectangle(sorted_box(mid, y + 16, mid + 180 * max(-1, min(1, a / lim)), y + 24), fill=(80, 170, 255))
            cx = mid + 180 * max(-1, min(1, c / lim))
            g.line((cx, y + 13, cx, y + 27), fill=(255, 200, 60), width=3)
            y += 34
        for lab, val, lim in (("roll", rec["roll"][k], 17), ("pitch (nose down +)", rec["pitch"][k], 17)):
            bad = abs(val) > lim
            g.text((x0, y), f"{lab}: {val:6.1f} deg  limit {lim}", font=small, fill=(255, 90, 90) if bad else (220, 220, 220))
            mid = x0 + 180
            g.line((x0, y + 20, x0 + 360, y + 20), fill=(70, 70, 70))
            g.rectangle(sorted_box(mid, y + 16, mid + 180 * max(-1, min(1, val / 40)), y + 24),
                        fill=(255, 90, 90) if bad else (120, 220, 140))
            for s in (-1, 1):
                g.line((mid + s * 180 * lim / 40, y + 13, mid + s * 180 * lim / 40, y + 27), fill=(255, 90, 90))
            y += 34
        low = rec["height"][k] < 0.30
        g.text((x0, y), f"body height {rec['height'][k]:.3f} m (limit 0.30)", font=small,
               fill=(255, 90, 90) if low else (220, 220, 220))
        y += 22
        g.text((x0, y), "wheel contact", font=small, fill=(220, 220, 220))
        for i, leg in enumerate(common.LEGS):
            bx = x0 + 110 + i * 60
            g.rectangle((bx, y, bx + 48, y + 16), fill=(60, 190, 100) if rec["contact"][k][i] > 0.5 else (70, 70, 70))
            g.text((bx + 14, y + 1), leg, font=small, fill=(0, 0, 0))
        y += 26
        g.text((x0, y), "torque used (% of peak)", font=small, fill=(220, 220, 220))
        y += 16
        for i, (j, e) in enumerate(zip(jn, eff)):
            col, row = i // 8, i % 8
            bx, by = x0 + col * 190, y + row * 14
            frac = min(1.0, abs(rec["tau"][k][i]) / e)
            g.text((bx, by), j.replace("_joint", ""), font=small, fill=(200, 200, 200))
            g.rectangle((bx + 70, by + 3, bx + 70 + 100 * frac, by + 11), fill=(255, 90, 90) if frac > 0.97 else (80, 170, 255))
        y += 8 * 14 + 8
        g.text((x0, y), f"driving network (from command): {common.band(cmd[0])}", font=small, fill=(220, 220, 220))
        active = [e for e in D["events"] if e["t"] <= t <= e["t"] + max(e["dur"], 0.3)]
        if rec["push"][k] > 0.5:
            active.append(dict(label="PUSH", severity="warning"))
        if active:
            txt = " + ".join(sorted({e["label"] for e in active}))
            col = (190, 30, 30) if any(e["severity"] != "warning" for e in active) else (200, 130, 0)
            g.rectangle((10, H - 40, W - 10, H - 10), fill=col)
            g.text((20, H - 34), "EVENT: " + txt, font=font, fill=(255, 255, 255))
        wr.append_data(np.asarray(img))
    wr.close()
    shots = []
    if ev:
        k = min(n - 1, int((ev["t"] + min(ev["dur"], 0.02)) / 0.02))
        d.qpos[:] = rec["qpos"][k]
        mujoco.mj_forward(m, d)
        for name in {p for part in ev.get("parts", []) for p in part.split("|")}:
            i = gid(name)
            if i >= 0:
                m.geom_matid[i] = -1
                m.geom_rgba[i] = (1, 0.05, 0.05, 1)
        opt = mujoco.MjvOption()
        if ev.get("parts"):
            opt.geomgroup[:] = 1
        yaw = math.degrees(rec["yaw"][k])
        for tag, az, el, dist in (("behind", 0, -8, 1.6), ("side", 90, -5, 1.2), ("front", 180, -5, 1.2)):
            cam.lookat[:] = d.xpos[sim.base_id]
            cam.distance, cam.elevation, cam.azimuth = dist, el, yaw + az
            ren.update_scene(d, cam, opt)
            Image.fromarray(ren.render()).save(out / f"{tag}.jpg", quality=80)
            shots.append(f"{tag}.jpg")
        m.geom_rgba[:], m.geom_matid[:] = base_rgba, base_mat
    ren.close()
    info = {k: item[k] for k in ("id", "reason", "event", "block", "terrain", "name", "payload", "latency")}
    info.update(video=f"clips/{out.name}/clip.mp4", shots=[f"clips/{out.name}/{s}" for s in shots])
    (out / "info.json").write_text(json.dumps(info))


def sorted_box(x0, y0, x1, y1):
    return (min(x0, x1), y0, max(x0, x1), y1)


if __name__ == "__main__":
    workers, budget = int(sys.argv[1]), float(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    items = select(metrics(), 3 if "--smoke" in sys.argv else CAP)
    if "--smoke" in sys.argv:
        M = metrics()
        extra = [m for m in M.values() if m["events"]][:2]
        for m in extra:
            items.append(dict(id=m["id"], data=m["data"], reason="smoke", event=m["events"][0], block=m["block"],
                              terrain=m["terrain"], name=m["name"], payload=m["payload"], latency=m["latency"]))
        items = list({i["id"]: i for i in items}.values())
    for i in items:
        i["deadline"] = time.time() + budget
    t0, count = time.time(), {}
    print(f"{len(items)} clips to make with {workers} workers", flush=True)
    with get_context("spawn").Pool(workers, maxtasksperchild=15) as pool:
        for r in pool.imap_unordered(one, items, chunksize=1):
            count[r] = count.get(r, 0) + 1
            if sum(count.values()) % 25 == 0:
                print(count, f"{time.time() - t0:.0f} s", flush=True)
    print("clips finished", count, f"{time.time() - t0:.0f} s", flush=True)
