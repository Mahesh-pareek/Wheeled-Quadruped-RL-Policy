"""Per-step ORT vs eager TreeFn from the same input state; prints the largest per-key differences."""
import sys, numpy as np, torch, onnxruntime as ort
sys.path.insert(0, '.')
from tree_fn import TreeFn, Exported
from check_tree import ALL
F = sys.argv[1]; ONNX = sys.argv[2]; name = sys.argv[3]; nshow = int(sys.argv[4]) if len(sys.argv) > 4 else 5
fn = TreeFn(torch.jit.load(F).eval()); ex = Exported(fn)
so = ort.SessionOptions(); so.intra_op_num_threads = 1
sess = ort.InferenceSession(ONNX, so, providers=["CPUExecutionProvider"])
S = dict(fn.init_state); shown = 0
for ep, xs in enumerate(ALL[name]()):
    for n, x in enumerate(xs):
        reset = n == 0
        S = fn.reset_state(S, torch.tensor(reset))
        flat_in = ex.pack(S).numpy()
        with torch.no_grad():
            a, S2 = fn.step(x, S)
        ga, gs = sess.run(None, {"obs": x.numpy(), "state": flat_in, "reset": np.array([False])})
        G = ex.unpack(torch.from_numpy(gs))
        da = float(np.abs(ga - a.numpy()).max())
        bad = sorted(((float((G[k] - S2[k]).abs().max()), k) for k in fn.keys), reverse=True)[:4]
        if da > 1e-4 or bad[0][0] > 1e-4:
            print(f"ep {ep} step {n} action diff {da:.3g}; worst states: " + ", ".join(f"{k} {d:.3g}" for d, k in bad))
            shown += 1
            if shown >= nshow: sys.exit()
        S = S2
print("no per-step differences > 1e-4")
