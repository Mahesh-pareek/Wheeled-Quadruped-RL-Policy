"""Export any TorchScript policy .pt to ONNX without knowing its blocks (ts2fn.GenericPolicy).

usage: python -I export_generic.py <policy.pt> <out.onnx> [--obs N]

Same model interface as export_onnx.py: inputs obs [1,N] f32, state [S] f32, reset [1] bool; outputs action,
state_next. State = every buffer the policy's forward()/reset() writes (keys = buffer paths), packed as float32.
"""
import hashlib, json, sys, time
from pathlib import Path

import onnx
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ts2fn import GenericPolicy  # noqa: E402


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    n_obs = int(sys.argv[sys.argv.index("--obs") + 1]) if "--obs" in sys.argv else 360
    t0 = time.time()
    model = GenericPolicy(torch.jit.load(str(src)).eval(), [torch.zeros(1, n_obs)]).eval()
    for k in model.keys:
        dt = model.dtypes[k]
        if dt not in (torch.float32, torch.bool, torch.int32, torch.int64, torch.uint8, torch.int8, torch.int16):
            raise SystemExit(f"state buffer {k} has dtype {dt}: float32 packing would change it")
        if dt == torch.int64 or dt == torch.int32:
            v = model.init_state[k]
            if v.numel() and int(v.abs().max()) > 2 ** 24:
                raise SystemExit(f"state buffer {k} holds ints beyond float32's exact range")
    print(f"state: {len(model.keys)} buffers, {sum(v.numel() for v in model.init_state.values())} values "
          f"({time.time() - t0:.0f} s)", flush=True)
    obs = torch.zeros(1, n_obs)
    state = model.pack(model.init_state)
    reset = torch.tensor([True])
    with torch.no_grad():
        torch.onnx.export(model, (obs, state, reset), str(out), input_names=["obs", "state", "reset"],
                          output_names=["action", "state_next"], opset_version=18, dynamo=True, optimize=True,
                          external_data=False)
    print(f"exported ({time.time() - t0:.0f} s)", flush=True)
    m = onnx.load(str(out))
    for nd in m.graph.node:
        del nd.metadata_props[:]
        nd.doc_string = ""
    del m.graph.value_info[:]
    layout, off = [], 0
    for k in model.keys:
        n = 1
        for d in model.shapes[k]:
            n *= d
        layout.append({"key": k, "shape": list(model.shapes[k]), "offset": off, "dtype": str(model.dtypes[k])})
        off += n
    meta = {"state_layout": json.dumps(layout), "initial_state": json.dumps([float(v) for v in state.tolist()]),
            "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "converter": "ts2fn (generic)",
            "usage": "state = initial_state; each step: action, state = run(obs, state, reset=[step == 0])"}
    for k, v in meta.items():
        p = m.metadata_props.add(); p.key, p.value = k, v
    onnx.checker.check_model(m)
    onnx.save(m, str(out))
    ops = {}
    for nd in m.graph.node:
        ops[nd.op_type] = ops.get(nd.op_type, 0) + 1
    print(f"{out}: {out.stat().st_size / 1e6:.2f} MB, {len(m.graph.node)} nodes, state {off} values")
    print("ops:", dict(sorted(ops.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
