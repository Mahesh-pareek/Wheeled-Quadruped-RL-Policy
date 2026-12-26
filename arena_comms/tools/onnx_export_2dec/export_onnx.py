"""Export final.pt to a single ONNX file.

usage: python -I export_onnx.py <final.pt> <out.onnx>

Graph:  inputs  obs [1,360] float32, state [N] float32, reset [1] bool
        outputs action [1,16] float32, state_next [N] float32
reset = True applies final.pt's reset() before the step (call it on the first step of every episode); the runner feeds
state_next back as state. Metadata: state_layout (key, shape, offset per entry, keys = buffer paths in final.pt),
initial_state (final.pt's buffers as loaded), source_sha256.
"""
import hashlib, json, sys
from pathlib import Path

import onnx
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree_fn import Exported, TreeFn  # noqa: E402


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    fn = TreeFn(torch.jit.load(str(src)).eval()).eval()
    model = Exported(fn).eval()
    obs = torch.zeros(1, 360)
    state = model.pack(fn.init_state)
    reset = torch.tensor([True])
    with torch.no_grad():
        model(obs, state, reset)          # builds the shared MLP copies before tracing
        dyn = "--legacy" not in sys.argv
        kw = dict(opset_version=18, dynamo=dyn)
        if dyn:
            kw.update(optimize=True, external_data=False)
        else:
            kw.update(do_constant_folding=True)
        torch.onnx.export(model, (obs, state, reset), str(out), input_names=["obs", "state", "reset"],
                          output_names=["action", "state_next"], **kw)
    m = onnx.load(str(out))
    # drop the exporter's per-node debug info (stack traces, source names): about 2 MB, no effect on the maths
    for nd in m.graph.node:
        del nd.metadata_props[:]
        nd.doc_string = ""
    del m.graph.value_info[:]
    layout, off = [], 0
    for k, shp in model.layout:
        n = 1
        for d in shp:
            n *= d
        layout.append({"key": k, "shape": list(shp), "offset": off})
        off += n
    meta = {"state_layout": json.dumps(layout), "initial_state": json.dumps([float(v) for v in state.tolist()]),
            "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
            "usage": "state = initial_state; each step: action, state = run(obs, state, reset=[step == 0])"}
    for k, v in meta.items():
        p = m.metadata_props.add(); p.key, p.value = k, v
    onnx.checker.check_model(m)
    onnx.save(m, str(out))
    ops = {}
    for nd in m.graph.node:
        ops[nd.op_type] = ops.get(nd.op_type, 0) + 1
    print(f"{out}: {out.stat().st_size / 1e6:.2f} MB, {len(m.graph.node)} nodes, {len(m.graph.initializer)} initializers, "
          f"state {off} floats")
    print("ops:", dict(sorted(ops.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
