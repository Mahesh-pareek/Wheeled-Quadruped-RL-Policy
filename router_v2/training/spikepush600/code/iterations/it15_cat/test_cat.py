import unittest

import torch

from iterations.it15_cat import cat
from iterations.it15_cat.monitor import Monitor


def block(it, ep_len=600.0, progress=5.0, std=0.7):
    # The format Dhav1wVelocityRunner prints (checked on a local 16-env run).
    return [f"\x1b[1m                             Learning iteration {it}/7000 \x1b[0m ",
            f"                              mean action std: {std:.2f}",
            "                                  mean reward: -0.55",
            f"                          mean episode length: {ep_len:.2f}",
            f"                         directional_progress: {progress:.4f}",
            "                     speed_levels/speed_cap_x: 4.5000"]


def run(monitor, lines):
    for line in lines:
        reason = monitor.feed(line)
        if reason:
            return reason
    return None


class CatMath(unittest.TestCase):
    def test_probability_follows_eq6_and_7(self):
        c_max = {}
        viol = {"a": torch.tensor([[-1.0, 0.5], [2.0, 0.0]]), "b": torch.tensor([[0.0], [0.0]])}
        delta = cat.termination_probability(viol, c_max, p=0.2, tau=0.5)
        # first batch: c_max a = 2 (seeded with the batch max), b = 0
        self.assertAlmostEqual(float(c_max["a"]), 2.0)
        torch.testing.assert_close(delta, torch.tensor([0.2 * 0.25, 0.2]))
        viol = {"a": torch.tensor([[1.0, 0.0], [0.0, 0.0]]), "b": torch.tensor([[0.0], [0.0]])}
        delta = cat.termination_probability(viol, c_max, p=0.2, tau=0.5)
        self.assertAlmostEqual(float(c_max["a"]), 1.5)
        torch.testing.assert_close(delta, torch.tensor([0.2 / 1.5, 0.0]))

    def test_ramp(self):
        self.assertAlmostEqual(cat.p_max(0), cat.P0)
        self.assertAlmostEqual(cat.p_max(cat.RAMP), cat.P1)
        self.assertAlmostEqual(cat.p_max(10 * cat.RAMP), cat.P1)

    def test_negative_reward_is_never_shrunk(self):
        r = cat.shrink_reward(torch.tensor([2.0, -2.0]), torch.tensor([0.5, 0.5]))
        torch.testing.assert_close(r, torch.tensor([1.0, -2.0]))

    def test_soft_dones(self):
        dones = torch.tensor([[[0]], [[1]], [[0]]], dtype=torch.uint8)
        delta = torch.tensor([[[0.5]], [[0.5]], [[0.5]]])
        values = torch.tensor([[[1.0]], [[-1.0]], [[1.0]]])
        last = torch.tensor([[1.0]])
        d = cat.soft_dones(dones, delta, values, last)
        # step 0: next value -1 -> no cut; step 1: real done; step 2: last value 1 -> cut 0.5
        torch.testing.assert_close(d, torch.tensor([[[0.0]], [[1.0]], [[0.5]]]))
        zero = cat.soft_dones(dones, torch.zeros_like(delta), values, last)
        torch.testing.assert_close(zero, dones.float())


class MonitorRules(unittest.TestCase):
    def test_healthy_run_does_not_stop(self):
        lines = [x for it in range(1200) for x in block(it, progress=5.0 + it / 1000)]
        self.assertIsNone(run(Monitor(), lines))

    def test_episode_length_collapse(self):
        lines = [x for it in range(300) for x in block(it, ep_len=600 if it < 200 else 100)]
        self.assertEqual(run(Monitor(), lines), "collapse")

    def test_speed_regression_after_a_peak(self):
        lines = [x for it in range(1400) for x in block(it, progress=6.0 if it < 800 else 4.0)]
        self.assertEqual(run(Monitor(), lines), "speed_regression")

    def test_std_growth(self):
        lines = [x for it in range(100) for x in block(it, std=0.9)]
        self.assertEqual(run(Monitor(), lines), "std_growth")

    def test_nan(self):
        self.assertEqual(run(Monitor(), ["[nan_guard] iter 3 hit"] * 20), "nan")

    def test_converged_needs_clean_cat_lines(self):
        lines = []
        for it in range(3200):
            lines += [f"[cat] it={it} p=0.25 calf_over_vlim=0 calf_past_stop=0"] + block(it)
        self.assertEqual(run(Monitor(), lines), "converged")
        lines = []
        for it in range(3200):
            lines += [f"[cat] it={it} p=0.25 calf_over_vlim=0.01 calf_past_stop=0"] + block(it)
        self.assertIsNone(run(Monitor(), lines))

    def test_eval_regression(self):
        import json, os, tempfile
        from iterations.it15_cat.monitor import eval_verdict
        with tempfile.TemporaryDirectory() as d:
            def put(tag, t):
                json.dump({"t100": {"0kg": t}}, open(os.path.join(d, f"eval_{tag}.json"), "w"))
            put("ref", 17.6)
            for n, t in ((500, 30.0), (1000, 18.0), (1250, 19.0)):
                put(n, t)
            self.assertIsNone(eval_verdict(d))          # it 500 does not count; 1000 is within margin
            put(1500, None)
            self.assertIsNone(eval_verdict(d))          # 1000 still in the last three
            put(1750, 18.9)
            self.assertEqual(eval_verdict(d), "eval_regression")
            put(2000, 18.1)
            self.assertIsNone(eval_verdict(d))

    def test_std_threshold_is_configurable(self):
        lines = [x for it in range(100) for x in block(it, std=0.9)]
        self.assertIsNone(run(Monitor(std_max=0.95), lines))


if __name__ == "__main__":
    unittest.main()
