"""DriveLab Score: web app for rating policies (leaderboard, per-run scorecards, 3D replays, telemetry, actuator
graphs, comparisons, launching evaluations).

    python -m scoring.server --drivelab <DriveLab dir> --repo <organisers' repo> [--results scoring/results] [--port 8780]
    -> http://127.0.0.1:8780

Stdlib only (http.server), like DriveLab. three.js comes from the jsDelivr CDN (cached under ~/.cache/drivelab/vendor
by DriveLab when available).
"""
import argparse
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .scenarios import SCENARIOS, SUITES
from .score import DEFAULT_CFG

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
VENDOR = Path.home() / ".cache" / "drivelab" / "vendor"
THREE_VER = "0.160.0"
CDN = {"three": f"https://cdn.jsdelivr.net/npm/three@{THREE_VER}/build/three.module.min.js",
       "orbit": f"https://cdn.jsdelivr.net/npm/three@{THREE_VER}/examples/jsm/controls/OrbitControls.js"}
SAFE = re.compile(r"^[A-Za-z0-9_.@-]+$")


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def policies(self):
        out = []
        for p in sorted(self.root.iterdir()):
            if not p.is_dir() or p.name.startswith("_") or not (p / "policy.json").exists():
                continue
            info = json.loads((p / "policy.json").read_text())
            sc = json.loads((p / "policy_score.json").read_text()) if (p / "policy_score.json").exists() else {}
            runs = {}
            for motor in sorted(x for x in p.iterdir() if x.is_dir() and x.name in ("dc", "measured")):
                for r in sorted(x for x in motor.iterdir() if (x / "score.json").exists()):
                    s = json.loads((r / "score.json").read_text())
                    runs[f"{motor.name}/{r.name}"] = {"overall": s["overall_gated"], "passed": s["passed"],
                                                       "t100_s": s["measures"].get("t100_s"),
                                                       "end": s["measures"].get("end"),
                                                       "categories": {c: v["score"] for c, v in s["categories"].items()}}
            out.append({**info, "score": sc, "runs": runs})
        return out

    def run_dir(self, pid, motor, scn):
        for x in (pid, motor, scn):
            if not SAFE.match(x):
                raise ValueError("bad id")
        d = self.root / pid / motor / scn
        if not d.is_dir():
            raise FileNotFoundError(d)
        return d


class Jobs:
    def __init__(self, store, drivelab, repo):
        self.store, self.drivelab, self.repo = store, drivelab, repo
        self.jobs = {}
        self.lock = threading.Lock()
        self.queue = []
        self.running = None
        threading.Thread(target=self._loop, daemon=True).start()

    def submit(self, policy, label, suite, motor, notes=""):
        if not Path(policy).is_file():
            raise FileNotFoundError(policy)
        jid = time.strftime("%H%M%S") + f"_{len(self.jobs)}"
        status = self.store.root / "_jobs" / f"{jid}.json"
        status.parent.mkdir(exist_ok=True)
        job = {"id": jid, "policy": policy, "label": label, "suite": suite, "motor": motor, "notes": notes,
               "status_file": str(status), "state": "queued", "log": str(status.with_suffix(".log"))}
        with self.lock:
            self.jobs[jid] = job
            self.queue.append(jid)
        return job

    def _loop(self):
        while True:
            jid = None
            with self.lock:
                if self.running is None and self.queue:
                    jid = self.queue.pop(0)
                    self.running = jid
            if jid is None:
                time.sleep(0.5)
                continue
            job = self.jobs[jid]
            job["state"] = "running"
            cmd = [sys.executable, "-m", "scoring.evaluate", "--policy", job["policy"], "--suite", job["suite"],
                   "--motor", job["motor"], "--drivelab", self.drivelab, "--repo", self.repo,
                   "--results", str(self.store.root), "--status", job["status_file"], "--notes", job["notes"]]
            if job["label"]:
                cmd += ["--label", job["label"]]
            env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
            env.setdefault("MUJOCO_GL", "glfw")
            with open(job["log"], "w") as log:
                rc = subprocess.call(cmd, cwd=str(HERE.parent), stdout=log, stderr=subprocess.STDOUT, env=env)
            job["state"] = "done" if rc == 0 else f"failed ({rc})"
            with self.lock:
                self.running = None

    def list(self):
        out = []
        for j in self.jobs.values():
            st = {}
            if Path(j["status_file"]).exists():
                try:
                    st = json.loads(Path(j["status_file"]).read_text())
                except json.JSONDecodeError:
                    pass
            tail = ""
            if Path(j["log"]).exists():
                tail = "\n".join(Path(j["log"]).read_text(errors="replace").splitlines()[-6:])
            out.append({**j, "progress": st, "tail": tail})
        return out[::-1]


def make_handler(store, jobs, vendor_local):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype, cache=False):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=200):
            self._send(code, json.dumps(obj, default=float).encode(), "application/json")

        def _file(self, path, ctype=None, cache=False):
            p = Path(path)
            if not p.is_file():
                return self._send(404, b"not found", "text/plain")
            ct = ctype or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            return self._send(200, p.read_bytes(), ct, cache)

        def do_GET(self):
            u = urlparse(self.path)
            path, q = unquote(u.path), parse_qs(u.query)
            try:
                if path in ("/", "/index.html"):
                    html = (WEB / "index.html").read_text(encoding="utf-8")
                    three = "/vendor/three.module.min.js" if vendor_local else CDN["three"]
                    orbit = "/vendor/OrbitControls.js" if vendor_local else CDN["orbit"]
                    return self._send(200, html.replace("__THREE__", three).replace("__ORBIT__", orbit).encode(),
                                      "text/html; charset=utf-8")
                if path.startswith("/static/"):
                    name = path[len("/static/"):]
                    if not SAFE.match(name):
                        return self._send(404, b"", "text/plain")
                    return self._file(WEB / name, "text/javascript" if name.endswith(".js") else None)
                if path.startswith("/vendor/"):
                    return self._file(VENDOR / Path(path).name, "text/javascript", cache=True)
                if path == "/api/policies":
                    return self._json(store.policies())
                if path == "/api/config":
                    return self._json({"scenarios": SCENARIOS, "suites": SUITES,
                                       "weights": json.loads(DEFAULT_CFG.read_text())})
                if path == "/api/jobs":
                    return self._json(jobs.list())
                m = re.match(r"^/api/run/([^/]+)/([^/]+)/([^/]+)/([a-z_]+)$", path)
                if m:
                    d = store.run_dir(m.group(1), m.group(2), m.group(3))
                    what = m.group(4)
                    if what == "replay":
                        return self._file(d / "replay.bin", "application/octet-stream")
                    if what in ("meta", "metrics", "score", "timeseries", "actuator", "scene"):
                        return self._file(d / f"{what}.json", "application/json")
                    return self._send(404, b"", "text/plain")
                m = re.match(r"^/api/scene/([^/]+)/((?:mesh|hfield)_\d+\.bin)$", path)
                if m and SAFE.match(m.group(1)):
                    return self._file(store.root / "_scenes" / m.group(1) / m.group(2), "application/octet-stream",
                                      cache=True)
                return self._send(404, b"not found", "text/plain")
            except FileNotFoundError:
                return self._send(404, b"not found", "text/plain")
            except ValueError as e:
                return self._json({"error": str(e)}, 400)

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/evaluate":
                try:
                    job = jobs.submit(body["policy"].strip().strip('"'), body.get("label", "").strip(),
                                      body.get("suite", "quick"), body.get("motor", "dc"), body.get("notes", ""))
                    return self._json(job)
                except (KeyError, FileNotFoundError) as e:
                    return self._json({"error": f"policy not found: {e}"}, 400)
            if self.path == "/api/rescore":
                from .evaluate import rescore
                for p in store.policies():
                    rescore(store.root / p["id"])
                return self._json({"ok": True})
            return self._send(404, b"", "text/plain")

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drivelab", required=True, help="DriveLab folder (holds drivelab.py, worlds/)")
    ap.add_argument("--repo", required=True, help="organisers' repo whose scripts/ define the physics")
    ap.add_argument("--results", default=str(HERE / "results"))
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    vendor_local = all((VENDOR / f).is_file() for f in ("three.module.min.js", "OrbitControls.js"))
    store = Store(a.results)
    jobs = Jobs(store, str(Path(a.drivelab).resolve()), str(Path(a.repo).resolve()))
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(store, jobs, vendor_local))
    srv.daemon_threads = True
    print(f"[score] DriveLab Score on http://{a.host}:{a.port}  (results: {a.results})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
