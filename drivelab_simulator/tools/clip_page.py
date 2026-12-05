"""Make a viewable page for a DriveLab clip / recording (4 Dec 2026): clip_view.html inside the clip folder, titled with the
model, build hash, world and time, with the clip summary, its events and plots of the recorded 50 Hz telemetry (no
re-simulation). usage: python clip_page.py <clip folder>   (prints the page path)"""
import csv
import hashlib
import html
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

C = Path(sys.argv[1]).resolve()
J = json.loads((C / "clip.json").read_text())
rows = list(csv.DictReader(open(C / "telemetry.csv")))


def f(r, k):
    try:
        return float(r[k])
    except (KeyError, TypeError, ValueError):
        return float("nan")


t = [f(r, "t") for r in rows]
pol = Path(J.get("policy") or "")
model = pol.parent.parent.name if pol.parent.name == "submission" else pol.stem
try:
    sha = hashlib.sha256(pol.read_bytes()).hexdigest()[:8]
except OSError:
    sha = "?"
when = (J.get("wall_start") or "").replace("T", " ")
title = f"DriveLab recording {J['name'].split('_')[0]} · {model} ({sha}) · {J.get('world')} · {when}, {J.get('duration_s', 0):.1f} s"
W = ("FL", "FR", "RL", "RR")
fig, ax = plt.subplots(5, 1, figsize=(11, 15), sharex=True)
ax[0].plot(t, [f(r, "cmd_vx") for r in rows], "k--", label="commanded vx")
ax[0].plot(t, [f(r, "vx_b") for r in rows], label="actual vx (body)")
ax[0].plot(t, [f(r, "vy_b") for r in rows], label="actual vy (body)", alpha=0.7)
ax[0].set_ylabel("speed (m/s)"); ax[0].legend(fontsize=8); ax[0].set_title("Command and speed")
for w in W:
    ax[1].plot(t, [abs(f(r, f"dq_{w}_wheel")) for r in rows], label=w, lw=1)
for y, c in ((33, "orange"), (35, "red")):
    ax[1].axhline(y, color=c, ls=":", lw=1)
ax[1].set_ylabel("|wheel speed| (rad/s)"); ax[1].legend(fontsize=8, ncol=4); ax[1].set_title("Wheel speeds (dotted: 33 and 35 rad/s)")
ax[2].plot(t, [f(r, "roll_deg") for r in rows], label="roll"); ax[2].plot(t, [f(r, "pitch_deg") for r in rows], label="pitch")
ax[2].plot(t, [f(r, "tilt_deg") for r in rows], label="tilt", alpha=0.7)
ax[2].set_ylabel("angle (deg)"); ax[2].legend(fontsize=8); ax[2].set_title("Body attitude")
for w in W:
    ax[3].plot(t, [f(r, f"q_{w}_hip") for r in rows], label=f"{w} hip", lw=1)
ax[3].set_ylabel("hip angle (rad)"); ax[3].legend(fontsize=8, ncol=4); ax[3].set_title("Hip joints (left legs tuck at negative angles, right legs at positive)")
for i, w in enumerate(W):
    ax[4].fill_between(t, i, [i + 0.8 * f(r, f"wheel_{w}") for r in rows], step="post", label=w)
ax[4].set_yticks([0.4, 1.4, 2.4, 3.4]); ax[4].set_yticklabels(W); ax[4].set_xlabel("session time (s)")
ax[4].set_title("Wheel ground contact (filled = on the ground)")
fig.tight_layout()
png = C / "clip_view.png"
fig.savefig(png, dpi=80)
S = J.get("summary") or {}
summ = "".join(f"<tr><th>{html.escape(str(k))}</th><td>{html.escape(json.dumps(v))}</td></tr>" for k, v in S.items())
evs = "".join(f"<li><b>{html.escape(str(e.get('title')))}</b> at t = {e.get('t_onset_s')} s: {html.escape(str(e.get('label', '')))}</li>"
              for e in J.get("events", [])) or "<li>none</li>"
meta = [("Model", f"{model} (sha256 {sha})"), ("Policy file", str(pol)), ("World", J.get("world")), ("Motor law", J.get("motor")),
        ("Payload", json.dumps(J.get("payload"))), ("Recorded", f"{when} (wall clock), session t {J['t_start']}–{J['t_end']} s, "
                                                               f"{J.get('duration_s')} s, {J.get('rows')} rows at 50 Hz"),
        ("Kind", f"{J.get('kind')} ({J.get('stop_reason')})"), ("Label / note", f"{J.get('label') or '-'} / {J.get('note') or '-'}"),
        ("Folder", str(C))]
page = (f"<!doctype html><meta charset='utf-8'><title>{html.escape(title)}</title>"
        "<style>body{font-family:sans-serif;max-width:1100px;margin:20px auto;padding:0 12px}th{text-align:left;padding-right:12px;"
        "vertical-align:top}td{font-family:monospace}table{border-collapse:collapse;margin-bottom:14px}img{max-width:100%}</style>"
        f"<h1 style='font-size:20px'>{html.escape(title)}</h1><table>"
        + "".join(f"<tr><th>{k}</th><td>{html.escape(str(v))}</td></tr>" for k, v in meta)
        + f"</table><h2>Summary</h2><table>{summ}</table><h2>Events in the recording</h2><ul>{evs}</ul>"
        + ("<h2>Video (kinematic replay of the recording, real time)</h2><p>Following view:</p><video controls autoplay muted loop "
           "width='960' src='clip_video.mp4'></video><p>Side view:</p><video controls muted loop width='960' src='clip_video_side.mp4'></video>"
           if (C / "clip_video.mp4").exists() else "")
        + f"<h2>Recorded telemetry</h2><img src='clip_view.png' alt='telemetry plots'>"
        f"<p style='color:#666'>Plots of the recorded 50 Hz telemetry (no re-simulation). Files: telemetry.csv, substeps.csv.gz (2 kHz), clip.json.</p>")
out = C / "clip_view.html"
out.write_text(page)
print(out)
