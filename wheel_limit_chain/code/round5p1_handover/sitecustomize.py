# Round 5.1 hand-over training: installs iterations/handover.py when XTHO_NET is set (python imports this file at start-up
# because the repo root is on PYTHONPATH). A failed install stops the process: site.py would otherwise only print the
# error and training would run without hand-overs. Any other sitecustomize further down sys.path (some hosted notebook environments ship one) is
# run afterwards, so it is not hidden by this file.
import os
import sys

# XTHO_HOOK_PID marks the process that installed the hook. Python processes it starts (glfw, imported by mjlab, runs
# `python -c` to probe its library version) inherit the marker and skip the install; without it each child would import
# mjlab again and start another child, without end. The trainer is started from bash, so it never inherits the marker.
if os.environ.get("XTHO_NET") and not os.environ.get("XTHO_HOOK_PID"):
    os.environ["XTHO_HOOK_PID"] = str(os.getpid())
    try:
        from iterations import handover as _handover
        _handover.install()
    except Exception as _e:  # noqa: BLE001
        print(f"[handover] install FAILED: {_e!r}", flush=True)
        os._exit(3)

_here = os.path.dirname(os.path.abspath(__file__))
for _p in sys.path:
    _f = os.path.join(_p or ".", "sitecustomize.py")
    if os.path.abspath(_p or ".") != _here and os.path.isfile(_f):
        try:
            exec(compile(open(_f, encoding="utf-8").read(), _f, "exec"), {"__name__": "sitecustomize", "__file__": _f})
        except Exception as _e:  # noqa: BLE001
            print(f"[handover] note: {_f} raised {_e!r}", flush=True)
        break
