"""Run final.onnx with ONNX Runtime only (no torch). Same interface as final.pt: reset(), then act(obs) every 20 ms.

    from onnx_policy import OnnxPolicy
    pol = OnnxPolicy("final.onnx")
    pol.reset()                         # episode start (final.pt's reset())
    action = pol.act(obs)               # obs: 360 float32 values (or [1, 360]) -> 16 float32 values

The model is stateless; this class keeps the policy state (366 floats) between calls and feeds it back.
"""
import json

import numpy as np
import onnxruntime as ort


class OnnxPolicy:
    def __init__(self, path: str, threads: int = 1):
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads
        so.inter_op_num_threads = 1
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        self.sess = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
        meta = self.sess.get_modelmeta().custom_metadata_map
        self.state = np.asarray(json.loads(meta["initial_state"]), dtype=np.float32)
        self.layout = json.loads(meta["state_layout"])
        self._reset = np.array([True])

    def reset(self):
        self._reset = np.array([True])

    def act(self, obs) -> np.ndarray:
        obs = np.asarray(obs, dtype=np.float32).reshape(1, 360)
        action, self.state = self.sess.run(None, {"obs": obs, "state": self.state, "reset": self._reset})
        self._reset = np.array([False])
        return action.reshape(16)
