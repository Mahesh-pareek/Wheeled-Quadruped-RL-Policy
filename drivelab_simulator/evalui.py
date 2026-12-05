"""The Evaluation page (/eval): run the evaluation suite (evaluation/evaluate.py) on a policy from the browser.

One evaluation runs at a time; more wait in a queue. Each run writes its own folder in drivelab_simulator/eval_runs/ with
REPORT.html, status.json and run.log; the page lists them and serves their files under /evalout/<run>/."""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL = HERE / "evaluation"
RUNS = HERE / "eval_runs"
CTYPES = {"html": "text/html; charset=utf-8", "png": "image/png", "jpg": "image/jpeg", "mp4": "video/mp4", "json": "application/json",
          "txt": "text/plain; charset=utf-8", "log": "text/plain; charset=utf-8", "js": "text/javascript", "css": "text/css"}
MB_PER_RUN = 0.45                     # raw data per run while a report is built (deleted afterwards unless kept)


class EvalManager:
    def __init__(self, policy: str, repo: Path):
        self.policy, self.repo = policy, repo
        self.proc: subprocess.Popen | None = None
        self.current: Path | None = None
        self.queue: list[dict] = []
        self.lock = threading.Lock()
        self._tests: dict[int, list] = {}
        self.paused = False
        RUNS.mkdir(exist_ok=True)
        threading.Thread(target=self._loop, daemon=True).start()

    # ------------------------------------------------------------------ data for the page
    def tests(self, workers: int):
        if workers not in self._tests:
            out = subprocess.run([sys.executable, str(EVAL / "evaluate.py"), "--list-json", "--workers", str(workers)],
                                 cwd=self.repo, capture_output=True, text=True, timeout=120)
            self._tests[workers] = json.loads(out.stdout) if out.returncode == 0 else []
        return self._tests[workers]

    def runs(self):
        out = []
        for d in sorted(RUNS.iterdir(), reverse=True) if RUNS.exists() else []:
            f = d / "status.json"
            if not f.is_file():
                continue
            try:
                s = json.loads(f.read_text())
            except ValueError:
                continue
            s["run"] = d.name
            s["done"] = len(os.listdir(d / "done")) if (d / "done").is_dir() else s.get("done", 0)
            if s.get("state") == "running" and not (self.current == d and self.proc and self.proc.poll() is None):
                s["state"] = "interrupted"
            s["has_report"] = (d / "REPORT.html").is_file()
            out.append(s)
        return out

    def info(self):
        du = shutil.disk_usage(HERE)
        return {"policy": self.policy, "free_gb": round(du.free / 1e9, 2), "cpus": os.cpu_count(), "mb_per_run": MB_PER_RUN,
                "queue": [dict(q) for q in self.queue], "busy": bool(self.proc and self.proc.poll() is None), "paused": self.paused,
                "current": self.current.name if self.current else None}

    def log(self, run: str, n: int = 80):
        f = self._dir(run) / "run.log"
        if not f.is_file():
            return ""
        lines = f.read_text(errors="replace").splitlines()
        return "\n".join(lines[-n:])

    # ------------------------------------------------------------------ actions
    def start(self, body: dict):
        if body.get("resume"):
            d = self._dir(str(body["resume"]))
            if not (d / "status.json").is_file():
                return {"ok": False, "error": "not found"}
            st = json.loads((d / "status.json").read_text())
            with self.lock:
                self.queue.append({"test": st["test"], "size": st["size"], "workers": max(1, min(int(body.get("workers", 4)), os.cpu_count() or 4)),
                                   "policy": st["policy"], "name": st["name"], "keep": False, "resume": str(d)})
            return {"ok": True, "queued": len(self.queue)}
        job = {"test": str(body.get("test", "")), "size": str(body.get("size", "quick")),
               "workers": max(1, min(int(body.get("workers", 4)), os.cpu_count() or 4)),
               "policy": str(body.get("policy") or self.policy), "name": str(body.get("name") or ""),
               "keep": bool(body.get("keep_data", False))}
        if not Path(job["policy"]).expanduser().is_file():
            return {"ok": False, "error": f"policy not found: {job['policy']}"}
        with self.lock:
            self.queue.append(job)
        return {"ok": True, "queued": len(self.queue)}

    def stop(self, run: str):
        with self.lock:
            if self.current is not None and self.current.name == run and self.proc and self.proc.poll() is None:
                if self.paused:
                    os.killpg(self.proc.pid, signal.SIGCONT)
                os.killpg(self.proc.pid, signal.SIGTERM)
                return {"ok": True}
        return {"ok": False, "error": "that run is not running"}

    def pause(self, on: bool):
        """pause (SIGSTOP) or resume (SIGCONT) the running evaluation and all its workers; nothing is lost"""
        with self.lock:
            if not (self.proc and self.proc.poll() is None):
                return {"ok": False, "error": "nothing is running"}
            os.killpg(self.proc.pid, signal.SIGSTOP if on else signal.SIGCONT)
            self.paused = on
        return {"ok": True, "paused": on}

    def unqueue(self, i: int):
        with self.lock:
            if 0 <= i < len(self.queue):
                self.queue.pop(i)
        return {"ok": True}

    def delete(self, run: str):
        d = self._dir(run)
        if self.current == d and self.proc and self.proc.poll() is None:
            return {"ok": False, "error": "stop it first"}
        if d.is_dir() and d.parent == RUNS:
            shutil.rmtree(d)
            return {"ok": True}
        return {"ok": False, "error": "not found"}

    def file(self, run: str, rel: str):
        d = self._dir(run)
        f = (d / rel).resolve()
        if d.is_dir() and str(f).startswith(str(d.resolve()) + os.sep) and f.is_file():
            return f
        return None

    # ------------------------------------------------------------------ internals
    def _dir(self, run: str) -> Path:
        return RUNS / Path(run).name

    def _loop(self):
        while True:
            time.sleep(1.0)
            with self.lock:
                if self.proc is not None and self.proc.poll() is None:
                    continue
                if not self.queue:
                    continue
                job = self.queue.pop(0)
            name = job["name"] or _policy_name(Path(job["policy"]).expanduser())
            if job.get("resume"):
                out = Path(job["resume"])
                args = [sys.executable, "-u", str(EVAL / "evaluate.py"), "--resume", str(out), "--workers", str(job["workers"])]
            else:
                out = RUNS / f"{time.strftime('%Y%m%d_%H%M%S')}_{job['test']}_{job['size']}_{_safe(name)}"
                args = [sys.executable, "-u", str(EVAL / "evaluate.py"), job["test"], "--size", job["size"], "--policy", job["policy"],
                        "--name", name, "--workers", str(job["workers"]), "--out", str(out)] + (["--keep-data"] if job["keep"] else [])
            log = open(RUNS / "launcher.log", "a")
            log.write(f"{time.strftime('%H:%M:%S')} start {' '.join(args)}\n")
            log.flush()
            with self.lock:
                self.current = out
                # low CPU priority, so live driving in the main view keeps real time while an evaluation runs
                self.proc = subprocess.Popen(args, cwd=self.repo, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                                             preexec_fn=lambda: os.nice(15))
                self.paused = False


def _policy_name(p: Path) -> str:
    return p.parent.parent.name if p.parent.name == "submission" else (p.parent.name or p.stem)


def _safe(s: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in s)[:40] or "policy"


def handle_get(mgr: EvalManager, path: str, query: dict, web: Path):
    """returns (code, body bytes, content type) or None when the path is not ours"""
    if path in ("/eval", "/eval.html"):
        return 200, (web / "eval.html").read_bytes(), CTYPES["html"]
    if path == "/eval.js":
        return 200, (web / "eval.js").read_bytes(), CTYPES["js"]
    if path == "/evalapi/info":
        return 200, json.dumps(mgr.info()).encode(), CTYPES["json"]
    if path == "/evalapi/tests":
        return 200, json.dumps(mgr.tests(int(query.get("workers", ["4"])[0]))).encode(), CTYPES["json"]
    if path == "/evalapi/runs":
        return 200, json.dumps(mgr.runs()).encode(), CTYPES["json"]
    if path == "/evalapi/log":
        return 200, mgr.log(query.get("run", [""])[0]).encode(), CTYPES["txt"]
    if path.startswith("/evalout/"):
        parts = path.split("/", 3)
        if len(parts) == 4:
            from urllib.parse import unquote
            f = mgr.file(unquote(parts[2]), unquote(parts[3]))
            if f is not None:
                return 200, f.read_bytes(), CTYPES.get(f.suffix.lstrip(".").lower(), "application/octet-stream")
        return 404, b"not found", CTYPES["txt"]
    return None


def handle_post(mgr: EvalManager, path: str, body: dict):
    if path == "/evalapi/start":
        return mgr.start(body)
    if path == "/evalapi/stop":
        return mgr.stop(str(body.get("run", "")))
    if path == "/evalapi/delete":
        return mgr.delete(str(body.get("run", "")))
    if path == "/evalapi/pause":
        return mgr.pause(bool(body.get("on", True)))
    if path == "/evalapi/unqueue":
        return mgr.unqueue(int(body.get("i", -1)))
    return None
