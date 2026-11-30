"""One command: rebuild G2's inputs for some candidates, re-run their unsafe G2 cases with video, and sort the videos.

    python3 final_eval/tools/render_failures.py 28 37 [--py <venv>/bin/python] [--out <dir>] [--sheets]

The numbers are PR numbers of G2 candidates (28, 35, 36, 37). From the repo's own git remote, the script:
  1. checks out each candidate PR's head, and PR #32's back-tester at ARENA_COMMIT, under final_eval/renders/_workspace/
     (gitignored), laid out the way g2.sh expects (pull_requests/PR-NN/source/tree);
  2. restores the terrain scenes the arena doesn't ship (xmls/scene_* is gitignored) from SCENES_COMMIT;
  3. checks every hash G2 recorded in each run's manifest.json: policy, deploy.yaml, scenes, meshes and back-tester
     source. Any mismatch stops the script, so the re-run uses exactly what G2 tested;
  4. runs render_unsafe.py on those candidates' runs (one rollout per unsafe case, with --video);
  5. copies the videos to --out, sorted into still_unsafe/ (the re-run fails again) and now_safe/ (it passes), with
     comparison.csv (G2 vs re-run per case) and, with --sheets, a contact sheet of the last 0.6 s of each failure.

G2 is repeatable on one machine but not across machines, even with identical code, assets and library versions: on a
Mac with a newer OS patch, about half of #28's and #37's unsafe cases passed. comparison.csv records both platforms.
Videos stop at the first self-collision because the back-tester ends the case there.
"""
import argparse, csv, hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path

ARENA_PR, ARENA_COMMIT = 32, "d25aaf4946b4d0fa527b8b157d620f8afaf5f960"   # G2's back-tester source hashes match this
SCENES_REF, SCENES_COMMIT = "stride-realism/version-1", "bf1c84522ce7311a2f0784107e159d4a891dc8e4"  # scene_* XMLs

T = Path(__file__).resolve().parent
FE = T.parent
G2 = FE / "results" / "g2"
R = FE / "renders"
SCENE_DIR = "xterra_loco/mjlab/assets/dhav1w/xmls"


def git(*a, cwd=None, out=False):
    r = subprocess.run(["git", *a], cwd=cwd or FE.parent, check=True, text=not out, capture_output=True)
    return r.stdout


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree(ref, path):
    """Detached worktree of ref at path (reused and moved to ref if it already exists)."""
    if (path / ".git").exists():
        git("checkout", "-q", "--detach", ref, cwd=path)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        git("worktree", "add", "-q", "--detach", str(path), ref)
    return path


def check(label, want, got):
    if want != got:
        sys.exit(f"stop: {label} differs from G2 ({got[:12]} here, {want[:12]} in G2)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prs", nargs="+", type=int, help="candidate PR numbers, e.g. 28 37")
    ap.add_argument("--py", default=os.environ.get("PY", sys.executable),
                    help="python with the back-tester's requirements (mujoco, torch, imageio for --sheets)")
    ap.add_argument("--out", type=Path, default=R / "failures", help="where the sorted videos go")
    ap.add_argument("--work", type=Path, default=R / "_workspace", help="checkouts for g2.sh")
    ap.add_argument("--sheets", action="store_true", help="also save a contact sheet for each still-unsafe case")
    a = ap.parse_args()

    runs = {n: sorted(d.name for d in G2.glob(f"pr{n}__*_M1_s*") if (d / "manifest.json").exists()) for n in a.prs}
    for n, rs in runs.items():
        if not rs:
            sys.exit(f"no G2 runs for PR #{n} under {G2}")

    print("== fetching", flush=True)
    for n in [*a.prs, ARENA_PR]:
        git("fetch", "-q", "origin", f"pull/{n}/head:refs/remotes/origin/pr-{n}")
    git("fetch", "-q", "origin", SCENES_REF)

    P = a.work / "pull_requests"
    bt = tree(ARENA_COMMIT, P / f"PR-{ARENA_PR}" / "source" / "tree")
    for n in a.prs:
        tree(f"origin/pr-{n}", P / f"PR-{n}" / "source" / "tree")
    for f in git("ls-tree", "--name-only", f"{SCENES_COMMIT}:{SCENE_DIR}").split():
        dst = bt / SCENE_DIR / f
        if f.startswith("scene_") and not dst.exists():
            dst.write_bytes(git("show", f"{SCENES_COMMIT}:{SCENE_DIR}/{f}", out=True))

    print("== checking inputs against G2's manifests", flush=True)
    for n, rs in runs.items():
        sub = P / f"PR-{n}" / "source" / "tree" / "submission"
        for run in rs:
            m = json.load(open(G2 / run / "manifest.json"))
            check(f"{run} policy", m["policy_sha256"], sha(sub / "final.pt"))
            check(f"{run} deploy.yaml", m["deploy_cfg_sha256"], sha(sub / "deploy.yaml"))
            for k in ("asset_sha256s", "source_sha256s"):
                for p, h in m[k].items():
                    check(f"{run} {p}", h, sha(bt / p) if (bt / p).exists() else "missing")
    print(f"   policies, deploy files, scenes and back-tester source match G2 for {sum(map(len, runs.values()))} runs")

    print("== re-running unsafe cases with video", flush=True)
    env = {**os.environ, "P": str(P), "BT": str(bt), "PY": a.py}
    subprocess.run([sys.executable, str(T / "render_unsafe.py"), *[f"pr{n}__" for n in a.prs]], env=env, check=True)

    print("== sorting videos", flush=True)
    rows = []
    for n, rs in runs.items():
        for run in rs:
            s = R / run / "summary.csv"
            if not s.exists():
                continue          # no unsafe cases in this run
            g2 = {r["scenario_id"]: r for r in csv.DictReader(open(G2 / run / "summary.csv"))}
            g2_os = json.load(open(G2 / run / "manifest.json")).get("platform", "")
            now_os = json.load(open(R / run / "manifest.json")).get("platform", platform.platform())
            for r in csv.DictReader(open(s)):
                g, bad = g2[r["scenario_id"]], r["safety_pass"] != "True"
                name = f"{run}__{r['scenario_id']}.mp4"
                rel = f"{'still_unsafe' if bad else 'now_safe'}/{name}"
                (a.out / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(R / run / "cases" / r["case_id"] / "media" / "rollout.mp4", a.out / rel)
                rows.append({"file": rel, "run": run, "scenario_id": r["scenario_id"],
                             "g2_safe": g["safety_pass"], "g2_max_tilt_deg": round(float(g["max_tilt_deg"]), 1),
                             "rerun_safe": r["safety_pass"], "rerun_max_tilt_deg": round(float(r["max_tilt_deg"]), 1),
                             "rerun_failure_reasons": r["failure_reasons"], "g2_platform": g2_os,
                             "rerun_platform": now_os})
    with open(a.out / "comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    still = [r for r in rows if r["rerun_safe"] != "True"]
    print(f"   {len(rows)} videos: {len(still)} still unsafe, {len(rows) - len(still)} now safe -> {a.out}")

    if a.sheets:
        print("== contact sheets", flush=True)
        (a.out / "sheets").mkdir(exist_ok=True)
        for r in still:
            v = a.out / r["file"]
            subprocess.run([a.py, "-c", SHEET, str(v), str(a.out / "sheets" / (v.stem + ".jpg"))], check=True)


# Last 0.6 s of a video as a 4x2 grid: the HUD's command/body/pose lines above a crop around the robot.
SHEET = r"""
import sys, imageio.v3 as iio
from PIL import Image, ImageDraw
src, dst = sys.argv[1:3]
fr = list(iio.imiter(src)); fps = iio.immeta(src).get("fps", 25.0); N = len(fr)
f0 = max(0, N - 1 - int(0.6 * fps)); idx = sorted({round(f0 + (N - 1 - f0) * i / 7) for i in range(8)})
tiles = []
for i in idx:
    im = Image.fromarray(fr[i]); W, H = im.size; s = W / 960
    hud = im.crop((0, int(40 * s), int(370 * s), int(190 * s))).resize((444, 180))
    bot = im.crop((int(300 * s), int(170 * s), int(660 * s), int(530 * s))).resize((450, 450))
    t = Image.new("RGB", (450, 630)); t.paste(hud, (0, 0)); t.paste(bot, (0, 180))
    d = ImageDraw.Draw(t); d.rectangle([0, 608, 150, 630], fill="black"); d.text((5, 612), f"t={i / fps:.2f}s", fill="yellow")
    tiles.append(t)
sheet = Image.new("RGB", (4 * 450, 2 * 630))
for k, t in enumerate(tiles): sheet.paste(t, ((k % 4) * 450, (k // 4) * 630))
sheet.save(dst, quality=88)
"""

if __name__ == "__main__":
    main()
