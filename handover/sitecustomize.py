# Round 5.1 hand-over training: installs iterations/handover.py when XTHO_NET is set (python imports this file at start-up
# because the repo root is on PYTHONPATH). A failed install stops the process: site.py would otherwise only print the
# error and training would run without hand-overs. Any other sitecustomize further down sys.path (Colab ships one) is
# run afterwards, so it is not hidden by this file.
import os
import sys

if os.environ.get("XTHO_NET"):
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
