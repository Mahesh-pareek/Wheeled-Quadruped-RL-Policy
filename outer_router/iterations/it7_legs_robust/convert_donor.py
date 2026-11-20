"""Make legs_v5lim warm-startable in our wheeled env without changing its behaviour.

Two mismatches between the donor's training env and ours:

* Wheels. The donor trained with wheel action scale 0.0 (wheels always
  commanded to 0 rad/s, i.e. braked), so its four wheel outputs were never
  trained and sit at 5-8. Our env scales wheel actions by 5.0, which turns
  those into 25-40 rad/s and the robot spins and falls (checked in mjlab:
  5/32 survive at 2 m/s). Zeroing the wheel rows of the output layer makes
  the wheel target exactly 0 at step 0, as in the donor's training, while
  leaving the wheels free to be learned. The wheel exploration std starts at
  ``WHEEL_STD`` instead of the donor's ~2 (x5 = +-10 rad/s of noise).
* Critic. Our runner normalises critic observations; the donor has no
  ``obs_normalizer.*`` keys. An identity normaliser (mean 0, var 1) keeps
  the donor critic's function at step 0.

    python iterations/it7_legs_robust/convert_donor.py <donor.pt> <out.pt>
"""

import sys

import torch

WHEEL_ACTIONS = (3, 7, 11, 15)  # deploy.yaml action_joint_order
WHEEL_STD = 0.3


def convert(ck):
    actor = dict(ck["actor_state_dict"])
    out_w, out_b = actor["mlp.6.weight"].clone(), actor["mlp.6.bias"].clone()
    out_w[list(WHEEL_ACTIONS)] = 0.0
    out_b[list(WHEEL_ACTIONS)] = 0.0
    actor["mlp.6.weight"], actor["mlp.6.bias"] = out_w, out_b
    std = actor["distribution.std_param"].clone()
    std[list(WHEEL_ACTIONS)] = WHEEL_STD
    actor["distribution.std_param"] = std

    critic = dict(ck["critic_state_dict"])
    if "obs_normalizer._mean" not in critic:
        width = critic["mlp.0.weight"].shape[1]
        critic["obs_normalizer._mean"] = torch.zeros(1, width)
        critic["obs_normalizer._var"] = torch.ones(1, width)
        critic["obs_normalizer._std"] = torch.ones(1, width)
        critic["obs_normalizer.count"] = torch.tensor(1, dtype=torch.long)
    return {"actor_state_dict": actor, "critic_state_dict": critic, "iter": ck.get("iter", 0)}


def main(src, dst):
    ck = torch.load(src, map_location="cpu", weights_only=False)
    out = convert(ck)
    out["infos"] = {"donor": src, "wheel_rows_zeroed": list(WHEEL_ACTIONS), "wheel_std": WHEEL_STD}
    torch.save(out, dst)
    print(f"wrote {dst}: wheel outputs {list(WHEEL_ACTIONS)} zeroed, wheel std {WHEEL_STD}, "
          f"critic width {out['critic_state_dict']['mlp.0.weight'].shape[1]}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
