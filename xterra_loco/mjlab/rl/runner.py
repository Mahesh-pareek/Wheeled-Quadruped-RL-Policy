"""Stock PPO actor-critic runner for the xTerra mjlab velocity tasks.

Replaces the former HIM / H-Infinity runners. PPO, the actor, the critic and
the rollout loop are all inherited unchanged from
``mjlab.rl.MjlabOnPolicyRunner`` -> ``rsl_rl.runners.OnPolicyRunner``. The
actor is rsl-rl's ``MLPModel`` and it consumes the env's ``actor`` obs group
verbatim: mjlab flattens each obs term's history buffer oldest->newest and
concatenates per term, so the 360-d input is TERM-MAJOR (6 frames of a 60-d
one-step obs, each term holding its own 6 frames contiguously). There is no
history permutation and no estimator.

Only three things are added on top of the stock runner:

1. ``params/deploy.yaml`` at construction, so the sim2sim driver and the eval
   suite read this run's true action, obs and gain contract instead of
   guessing it.
2. The curriculum state (the env's ``_xt_speed*`` attributes and each env's
   terrain level and type) is carried through save/load. The speed cap is
   derived from the fleet's mean terrain level, so without it a ``--resume``
   silently restarts the speed ramp at its floor while keeping a large
   ``common_step_counter``.
3. The organized console log block (``logging.OrganizedLogger``), a
   presentation-only class swap that leaves every TB/W&B tag untouched.

Checkpoints are written to a temporary file and renamed into place, so a job
killed mid-save never leaves a truncated ``model_N.pt``.
"""

from __future__ import annotations

import os

import torch
from rsl_rl.env import VecEnv

from mjlab.rl import MjlabOnPolicyRunner

from xterra_loco.deploy.mjlab_writer import dump_deploy_descriptor

# ``scripts/mjlab/train.py --warm_start <ckpt.pt>`` passes the path through this
# env var. mjlab builds runners as ``runner_cls(env, train_cfg, log_dir,
# device)`` with no route for extra arguments, so an env var is the only
# channel available.
_WARM_START_ENV = "XTERRA_WARM_START"

# Weights only: a fresh optimizer, iteration 0, and no curriculum state. This
# is what separates a warm start from a resume.
_WARM_START_LOAD_CFG = {
    "actor": True,
    "critic": True,
    "optimizer": False,
    "iteration": False,
    "rnd": False,
}

# Env attributes that hold curriculum state. ``curriculums.py`` names
# everything it persists with this prefix precisely so a checkpoint can
# round-trip it without enumeration.
_CURRICULUM_PREFIXES = ("_xt_speed",)


class XTerraOnPolicyRunner(MjlabOnPolicyRunner):
    """Stock actor-critic runner + deploy descriptor + curriculum persistence."""

    def __init__(
        self,
        env: VecEnv,
        train_cfg: dict,
        log_dir: str | None = None,
        device: str = "cpu",
        **kwargs,
    ) -> None:
        super().__init__(env, train_cfg, log_dir, device, **kwargs)

        # State-preserving class swap: construction stays upstream's and every
        # TensorBoard / W&B tag is unchanged (see logging.py).
        from xterra_loco.mjlab.rl.logging import OrganizedLogger

        self.logger.__class__ = OrganizedLogger

        # Deploy descriptor (shared deploy.yaml schema). Non-fatal: without it
        # the run simply has no deploy.yaml, and the eval suite says so.
        if log_dir is not None:
            try:
                _tc = train_cfg if isinstance(train_cfg, dict) else vars(train_cfg)
                dump_deploy_descriptor(
                    self.env.unwrapped,
                    log_dir,
                    num_one_step_obs=self._num_one_step_obs(),
                    raw_action_clip=_tc.get("clip_actions"),
                )
            except Exception as e:  # noqa: BLE001
                print(f"[WARN] deploy.yaml not written: {e}")

        # Warm start AFTER deploy.yaml: the descriptor must describe THIS run's
        # env, not the one the donor checkpoint came from.
        warm = os.environ.get(_WARM_START_ENV)
        if warm:
            self.warm_start(warm)

    # ----------------------------------------------------------- warm start
    def warm_start(self, path: str) -> None:
        """Transfer actor + critic weights from another run, then train fresh.

        A warm start is NOT a resume. Only the two networks cross over; the
        optimizer, the iteration counter, ``common_step_counter`` and the
        curriculum all begin at zero, so every schedule in the new task runs
        its full length against the donated policy.

        The point is staged training: converge something easy, then raise one
        difficulty at a time, each stage starting from a policy that already
        knows how to stand and roll. Each stage spends its gradient on the new
        difficulty instead of rediscovering locomotion.

        The donor must have the SAME observation and action widths. Loading is
        strict, so a mismatch raises here rather than silently half-loading a
        network -- a partially transferred policy is worse than a fresh one.
        """
        if not os.path.isfile(path):
            raise SystemExit(f"[ERROR] --warm_start: no such checkpoint: {path}")

        print(f"[INFO] warm start from {path}")
        try:
            # A stage that changes the rewards passes XTERRA_WARM_START_CRITIC=0: a
            # value function trained on another reward scale gives bad advantages.
            load_cfg = dict(_WARM_START_LOAD_CFG)
            load_cfg["critic"] = os.environ.get("XTERRA_WARM_START_CRITIC", "1") != "0"
            self.load(path, load_cfg=load_cfg, strict=True)
        except (RuntimeError, KeyError) as e:
            raise SystemExit(
                f"[ERROR] --warm_start: {path} does not fit this task's "
                f"networks.\n        {e}\n"
                "        Warm start requires identical observation and action "
                "widths. Check that the donor run used the same obs terms, "
                "history length and action space."
            ) from e

        # `MjlabOnPolicyRunner.load` restores `common_step_counter` from the
        # checkpoint's infos regardless of load_cfg, which is right for a
        # resume and wrong here: it would start every iteration-keyed schedule
        # mid-way through. Reset both counters so this run starts at zero.
        self.current_learning_iteration = 0
        uenv = getattr(self.env, "unwrapped", self.env)
        if hasattr(uenv, "common_step_counter"):
            uenv.common_step_counter = 0

        print(
            "[INFO] warm start: actor + critic transferred; optimizer, "
            "iteration counter and curriculum start fresh"
        )

    # ------------------------------------------------------------------ obs
    def _num_one_step_obs(self) -> int:
        """Width of ONE frame of the actor group (360 / 6 = 60 for dhav1w).

        Derived from the env rather than pinned, so an obs-term edit cannot
        leave deploy.yaml describing a stale frame width.
        """
        uenv = getattr(self.env, "unwrapped", self.env)
        group_cfg = uenv.cfg.observations["actor"]
        history = int(getattr(group_cfg, "history_length", None) or 1)
        total = 0
        for dims in uenv.observation_manager.group_obs_term_dim["actor"]:
            n = 1
            for d in dims if isinstance(dims, (tuple, list)) else (dims,):
                n *= int(d)
            total += n
        if total % history:
            raise RuntimeError(
                f"actor obs group dim {total} is not divisible by "
                f"history_length={history} — non-uniform history is unsupported."
            )
        return total // history

    # ----------------------------------------------------------- curriculum
    def _curriculum_state(self) -> dict:
        """The env's curriculum attributes, CPU-side and JSON/torch-saveable.

        Tensors with ndim > 2 are skipped. The widest thing a curriculum owns is
        the sprint task's per-cell table, which is 2-D.
        """
        uenv = getattr(self.env, "unwrapped", self.env)
        return {
            k: (v.detach().cpu() if torch.is_tensor(v) else v)
            for k, v in vars(uenv).items()
            if k.startswith(_CURRICULUM_PREFIXES)
            and (not torch.is_tensor(v) or v.ndim <= 2)
        }

    def _restore_curriculum(self, xt: dict) -> None:
        uenv = getattr(self.env, "unwrapped", self.env)
        skipped = []
        for k, v in xt.items():
            if torch.is_tensor(v) and v.ndim == 1:
                # Per-env buffer (e.g. ``_xt_speed_cap_vec_x``): only valid at
                # the same fleet size, so drop it when --num_envs changed.
                if v.shape[0] != uenv.num_envs:
                    skipped.append(k)
                    continue
                v = v.to(self.device)
            elif torch.is_tensor(v):
                v = v.to(self.device)
            setattr(uenv, k, v)
        shown = {
            k: (
                float(v)
                if torch.is_tensor(v) and v.ndim == 0
                else f"<tensor{tuple(v.shape)}>"
                if torch.is_tensor(v)
                else v
            )
            for k, v in xt.items()
            if k not in skipped
        }
        print(f"[INFO] restored speed-curriculum state: {shown}")
        if skipped:
            print(
                "[WARN] curriculum per-env buffers dropped (num_envs changed): "
                f"{skipped}"
            )

    def _terrain_state(self) -> dict:
        """Each env's terrain level and type, or empty without a terrain curriculum."""
        uenv = getattr(self.env, "unwrapped", self.env)
        terrain = uenv.scene.terrain
        levels = getattr(terrain, "terrain_levels", None)
        types = getattr(terrain, "terrain_types", None)
        if levels is None or types is None:
            return {}
        return {
            "terrain_levels": levels.detach().cpu(),
            "terrain_types": types.detach().cpu(),
        }

    def _restore_terrain(self, saved: dict) -> None:
        """Put every env back on its saved tile and re-spawn the fleet there."""
        uenv = getattr(self.env, "unwrapped", self.env)
        terrain = uenv.scene.terrain
        origins = getattr(terrain, "terrain_origins", None)
        levels, types = saved["terrain_levels"], saved["terrain_types"]
        if origins is None or levels.shape[0] != uenv.num_envs:
            print(
                "[WARN] terrain levels not restored (no terrain curriculum, or "
                f"num_envs changed: saved {levels.shape[0]}, now {uenv.num_envs})"
            )
            return
        if int(levels.max()) >= origins.shape[0] or int(types.max()) >= origins.shape[1]:
            print(
                "[WARN] terrain levels not restored: saved grid does not fit "
                f"the current {origins.shape[0]} x {origins.shape[1]} grid"
            )
            return
        terrain.terrain_levels[:] = levels.to(terrain.terrain_levels.device)
        terrain.terrain_types[:] = types.to(terrain.terrain_types.device)
        terrain.env_origins[:] = origins[terrain.terrain_levels, terrain.terrain_types]
        # The robots still stand on the tiles of the fresh env, so the next reset
        # would measure a huge "distance" to the restored origins and promote
        # every env. terrain_levels_vel freezes levels while the counter is 0, so
        # reset under that guard. This also re-derives the speed cap right away.
        step_counter = uenv.common_step_counter
        uenv.common_step_counter = 0
        try:
            uenv.reset()
        finally:
            uenv.common_step_counter = step_counter
        print(
            "[INFO] restored terrain levels: "
            f"mean {terrain.terrain_levels.float().mean():.2f}, "
            f"max {int(terrain.terrain_levels.max())}"
        )

    # ----------------------------------------------------------- checkpoint
    def save(self, path: str, infos=None) -> None:
        # Starts with ".tmp_" so neither mjlab's checkpoint regex nor a
        # model_*.pt glob can pick up a partial file left by a killed job.
        directory, name = os.path.split(path)
        tmp_path = os.path.join(directory, f".tmp_{name}")
        # The upload has to see the finished file, so hold it back until the rename.
        upload = self.cfg["upload_model"]
        self.cfg["upload_model"] = False
        try:
            super().save(tmp_path, infos)
        finally:
            self.cfg["upload_model"] = upload
        ckpt = torch.load(tmp_path, map_location="cpu", weights_only=False)
        xt = self._curriculum_state()
        if xt:
            ckpt["xt_curriculum"] = xt
        terrain = self._terrain_state()
        if terrain:
            ckpt["xt_terrain"] = terrain
        torch.save(ckpt, tmp_path)
        os.replace(tmp_path, path)
        if upload:
            self.logger.save_model(path, self.current_learning_iteration)

    def load(
        self,
        path: str,
        load_cfg: dict | None = None,
        strict: bool = True,
        map_location: str | None = None,
    ) -> dict:
        infos = super().load(path, load_cfg, strict, map_location)
        # Only a true resume restores the curriculum; a policy-only warm start
        # (``iteration`` off) must start the ramp from the cfg floor.
        if load_cfg is not None and not load_cfg.get("iteration", True):
            return infos
        loaded = torch.load(path, map_location="cpu", weights_only=False)
        xt = loaded.get("xt_curriculum") or {}
        if xt:
            self._restore_curriculum(xt)
        terrain = loaded.get("xt_terrain")
        if terrain:
            self._restore_terrain(terrain)
        return infos
