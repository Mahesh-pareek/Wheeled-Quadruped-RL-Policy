"""All knobs of the stability arms. Every knob is off by default, so a trainer that imports this package and sets
none of them trains exactly what it trained before (checked by scripts/stability/local_check.sh).

Environment side (env_hooks.augment_env):
  STAB_TERRAIN=1            terrain mix of stage S15/S16 instead of the stage's flat + random-rough generator
  STAB_SURFACES=<share>     share of resets that draw one ground material (surfaces.MATERIALS) for all four wheels;
                            the other resets keep the stage's own friction draws (stock 0.04-1.5 and low grip)
  STAB_ACT_DELAY=<n>        actuator command delay, uniform 0..n physics steps per env (2.5 ms each: 8 = 20 ms,
                            the G2 hard profile's 10 ms action + 5 ms observation delay with margin)
  STAB_KP_RANGE=a:b         PD gain scale U(a, b) per env at reset (stiffness and damping together)
  STAB_NOISE_SCALE=<x>      multiply the actor observation noise ranges by x
  STAB_BENCH=<share>        share of worlds whose leg actuators use the measured P50 curve (bench_motor.py), braking
                            mirrored; STAB_BENCH_TMIN=<s> scales each world's envelope by U(s, 1)
  STAB_ACS=<dv>             adaptive command scheduling: a new forward-speed command stays within +-dv m/s of the
                            robot's current speed (STAB_ACS_FRAC share of resamples, default 0.75)
  STAB_REW=name=w,...       set the weight of existing reward terms (unknown names fail)
  STAB_REW_SCALE=name=x,... multiply the weight of existing reward terms
  STAB_W_LEGPOWER=<w>       new term: sum over the 12 leg joints of |tau * qdot| / 100  (Fu et al.)
  STAB_W_WHEELPOWER=<w>     new term: sum over the 4 wheels of |tau * qdot| / 100   (Lee et al.: keep it small)
  STAB_W_STANCE=<w>         new term: (|y_wheel| - STAB_STANCE_Y)^2 summed over wheels, base frame (Walk These Ways)
  STAB_W_RAIBERT=<w>        new term: relu(x_target - x_front_wheel)^2, x_target = hip x + STAB_RAIBERT_D0
                            + STAB_RAIBERT_K * forward command (Raibert placement, front wheels)
  STAB_W_FLAT=<w>           new term: projected gravity x^2 + y^2 (continuous body tilt; Tao et al.'s orientation)
  STAB_SELF_SENSOR=1        add per-leg self-contact sensors stab_self_<i> (set automatically by CaT / Kim)

Learner side (learner.make_runner):
  STAB_CAT=1                Constraints as Terminations, rules in STAB_CAT_RULES (default below), soft p ramps
                            STAB_CAT_P0 -> STAB_CAT_P1 over STAB_CAT_RAMP iterations
  STAB_KIM=1                Kim et al.: log-barrier on per-constraint violation rates (STAB_KIM_*)
  STAB_LCP=<lambda>         LCP gradient penalty lambda * mean ||d log pi(a|s) / d s||^2
  STAB_CAPS_T=<l>, STAB_CAPS_S=<l>, STAB_CAPS_SIGMA=<s>   CAPS temporal and spatial smoothness
  STAB_EST=<alpha>          Ji et al. concurrent estimator: training-only head predicts body velocity, body height
                            over the wheels and wheel contacts from the actor's last hidden layer
  STAB_RMA=<alpha>          RMA, training-only form: head predicts the episode's world facts (wheel friction,
                            contact softness, payload mass, motor scale, actuator delay) from the same layer
  STAB_MIRROR_AUG=1         mirror data augmentation (Mittal et al.) for the Stride trainer; the gallop and slow
                            trainers use their own XT10_SYM_AUG=1
  STAB_CRITIC_WARMUP=<n>    the first n iterations of a run update the critic only (for a net started from exported
                            weights with a fresh critic: Stride's robust net)
  XT_IDH=1 ...              the Intrinsic Dynamics Head (idh.py, unchanged knobs)
"""
import os

E = os.environ.get


def f(name, default="0"):
    return float(E(name, default))


def pairs(name):
    out = {}
    for item in filter(None, E(name, "").replace("+", ",").split(",")):
        k, v = item.split("=")
        out[k.strip()] = float(v)
    return out


def rng(name, default=""):
    v = E(name, default)
    if not v:
        return None
    a, b = v.split(":")
    return float(a), float(b)


TERRAIN = E("STAB_TERRAIN", "0") == "1"
SURFACES = f("STAB_SURFACES")
ACT_DELAY = int(f("STAB_ACT_DELAY"))
KP_RANGE = rng("STAB_KP_RANGE")
NOISE_SCALE = f("STAB_NOISE_SCALE", "1")
BENCH = f("STAB_BENCH")
ACS = f("STAB_ACS")
ACS_FRAC = f("STAB_ACS_FRAC", "0.75")
REW = pairs("STAB_REW")
REW_SCALE = pairs("STAB_REW_SCALE")
W_LEGPOWER = f("STAB_W_LEGPOWER")
W_WHEELPOWER = f("STAB_W_WHEELPOWER")
W_STANCE = f("STAB_W_STANCE")
STANCE_Y = f("STAB_STANCE_Y", "0.198")      # hip 0.0535 + thigh 0.09815 + wheel 0.0460: wheel centre at zero hip angle
W_RAIBERT = f("STAB_W_RAIBERT")
W_FLAT = f("STAB_W_FLAT")
RAIBERT_D0 = f("STAB_RAIBERT_D0", "0.0")
RAIBERT_K = f("STAB_RAIBERT_K", "0.02")
HIP_X = 0.2235

CAT = E("STAB_CAT", "0") == "1"
# name:kind:limit   kind h = hard (p = 1), s = soft (p ramps). Units: rad, m, rad/s, ratio.
CAT_RULES = E("STAB_CAT_RULES", "self:h:0,low:s:0.05,roll:s:0.175,pitch:s:0.26,jspeed:s:1.1,calfstop:s:0")
CAT_P0 = f("STAB_CAT_P0", "0.05")
CAT_P1 = f("STAB_CAT_P1", "0.25")
CAT_RAMP = int(f("STAB_CAT_RAMP", "2000"))
CAT_TAU = f("STAB_CAT_TAU", "0.99")

KIM = E("STAB_KIM", "0") == "1"
# name:limit on the share of steps (or mean value for ortho / sym). "a<x>" = x times the value measured on the first
# rollout: Kim et al.'s walking limits (ortho 0.35, sym 0.1) are infeasible for a gallop (local check: ortho 2.0-2.3,
# mirror error 0.4-0.75, the transverse gallop has a lead leg), so those two are tightened by 20 % from where they start.
KIM_RULES = E("STAB_KIM_RULES", "posture:0.025,self:0.025,jrange:0.025,ortho:a0.8,sym:a0.8")
KIM_T = f("STAB_KIM_T", "20")          # barrier sharpness: loss = -(1/t) sum log(d - J)
KIM_W = f("STAB_KIM_W", "1.0")

# STAB_LCP=<lambda>, or auto:<x>: lambda fixed on the first minibatch so the penalty starts at x. The term scales with
# 1/sigma^2 (d log pi / ds = J^T (a - mu) / sigma^2), and the four nets train with different action std (local check:
# 1.5e3 on the gallop, 2.7e4 on the Stride nets), so one lambda would mean a different strength on each net.
_lcp = E("STAB_LCP", "0")
LCP_AUTO = float(_lcp.split(":")[1]) if _lcp.startswith("auto:") else 0.0
LCP = LCP_AUTO if LCP_AUTO else float(_lcp)
CAPS_T = f("STAB_CAPS_T")
CAPS_S = f("STAB_CAPS_S")
CAPS_SIGMA = f("STAB_CAPS_SIGMA", "0.05")
EST = f("STAB_EST")
RMA = f("STAB_RMA")
MIRROR_AUG = E("STAB_MIRROR_AUG", "0") == "1"
CALIB_ITERS = int(f("STAB_CALIB_ITERS", "5"))
CRITIC_WARMUP = int(f("STAB_CRITIC_WARMUP"))   # first N iterations of a run train the critic only (actor frozen)

SELF_SENSOR = E("STAB_SELF_SENSOR", "0") == "1" or CAT or KIM


def describe() -> dict:
    return {k: v for k, v in globals().items() if k.isupper() and not k.startswith("_")}


def any_env() -> bool:
    return bool(TERRAIN or SURFACES or ACT_DELAY or KP_RANGE or NOISE_SCALE != 1 or BENCH or ACS or REW or REW_SCALE
                or W_LEGPOWER or W_WHEELPOWER or W_STANCE or W_RAIBERT or W_FLAT or SELF_SENSOR or EST or RMA)


def any_learner() -> bool:
    return bool(CAT or KIM or LCP or CAPS_T or CAPS_S or EST or RMA or MIRROR_AUG or ACS or CRITIC_WARMUP)
