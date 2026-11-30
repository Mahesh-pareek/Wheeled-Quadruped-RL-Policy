#!/bin/bash
# The arms, the nets and the curriculum, as knobs. Sourced by stage.sh; `bash arms.sh <arm> <net> <stage>` prints one line.
#
# nets:   gallop (gallop chain stage 13)   slow (slow_net_sideways 07)   sprint (gallop_sprint 02)   robust (Stride robust)
# stages: S14 method in, the net's own last training env
#         S15 + terrain mix (slopes to 20 deg, waves, Perlin ground, stairs to 12 cm, 3-10 cm obstacles, rough; ledges to
#             0.5 m on the chain nets) + one ground material per reset on 60 % of resets (pavement, wood, dirt, grass,
#             gravel, sand, wet grass, mud, wet marble: iterations/stability/surfaces.py)
#         S16 + harder conditions: velocity kicks to 2.0 m/s, 35 % low-grip resets, motors down to 0.8 (chain nets);
#             kicks to 2.0 m/s and 200-400 N force shoves (Stride nets)
# Every arm runs the same three stages on the same net; only the arm's own knobs differ (K = none).
ARMS="K IDH RMA CAT KIM SHIN TAO WTW MIRROR LCP CAPS FU JI TAN PPL C1 C2 C3 C4 C5"
NETS="gallop slow sprint robust"
STAGES="S14 S15 S16"

tree_of() { case "$1" in gallop) echo gallop ;; slow) echo slow ;; sprint|robust) echo stride ;; esac; }
chain() { case "$1" in gallop|slow) return 0 ;; *) return 1 ;; esac; }

# iterations per stage (each net's own fine-tune scale: gallop stages ran 2400, the slow net 400-800, the sprint 2000 at
# 1024 envs, the robust net 400 at 512 envs) and envs
iters_of() {   # net stage
  case "$1:$2" in
    gallop:S14) echo 1200 ;; gallop:*) echo 2400 ;;
    slow:S14) echo 400 ;; slow:*) echo 800 ;;
    sprint:S14) echo 600 ;; sprint:*) echo 1200 ;;
    robust:S14) echo 400 ;; robust:*) echo 400 ;;
  esac
}
envs_of() { case "$1" in gallop|slow) echo 4096 ;; sprint) echo 1024 ;; robust) echo 512 ;; esac; }

stage_knobs() {   # net stage
  local n=$1 s=$2 k=""
  case "$s" in S15|S16) k="STAB_TERRAIN=1 STAB_SURFACES=0.6" ;; esac
  if chain "$n"; then
    case "$s" in S15) k="$k +XTH_DROP=0.05+XTH_DROP_MAX=0.5" ;;
                 S16) k="$k +XTH_DROP=0.05+XTH_DROP_MAX=0.5+XT_PUSH_XY=2.0+XTH_LOWGRIP=0.35+XTH_MOTOR_MIN=0.8" ;; esac
  else
    case "$s" in S16) k="$k STRIDE_PUSH_MAX=2.0 STRIDE_FORCE_SHOVE=200:400" ;; esac
  fi
  [ "$n:$s" = robust:S14 ] && k="$k STAB_CRITIC_WARMUP=200"
  echo "$k"
}

# One method's knobs on one net. "+K=V" items go into the chain driver's EXTRA_KNOBS (they must come after its own
# defaults, last wins); plain K=V items are environment variables.
method_knobs() {   # method net stage
  local m=$1 n=$2 s=$3
  case "$m" in
    K) echo "" ;;
    IDH) echo "XT_IDH=1 XT_IDH_RHO=0.02" ;;
    RMA) echo "STAB_RMA=0.1" ;;
    CAT) echo "STAB_CAT=1" ;;
    CATJ) echo "STAB_CAT=1 STAB_CAT_RULES=self:h:0,jspeed:s:1.1,calfstop:s:0" ;;
    KIM) echo "STAB_KIM=1" ;;
    SHIN) if chain "$n"; then echo "STAB_BENCH=1 STAB_ACS=2.0"; else echo "STAB_BENCH=1 STRIDE_ACS=1 STRIDE_ACS_DV=2.0"; fi ;;
    TAO)
      local post=""
      if chain "$n"; then
        case "$s" in S14) post="STAB_W_FLAT=-5" ;; *) post="STAB_W_FLAT=-100 STAB_REW_SCALE=tilt_over=20,base_height=2" ;; esac
        echo "STAB_BENCH=1 STAB_BENCH_TMIN=0.85 STAB_ACS=1.0 $post"
      else
        case "$s" in S14) post="" ;; *) post="STAB_REW_SCALE=flat_orientation=20,base_height=2" ;; esac
        echo "STAB_BENCH=1 STAB_BENCH_TMIN=0.85 STRIDE_ACS=1 STRIDE_ACS_DV=1.0 $post"
      fi ;;
    WTW) echo "STAB_W_STANCE=-0.2 STAB_W_RAIBERT=-0.2" ;;
    MIRROR) if chain "$n"; then echo "+XT10_SYM_AUG=1"; else echo "STAB_MIRROR_AUG=1"; fi ;;
    LCP) echo "STAB_LCP=auto:0.1" ;;
    CAPS) echo "STAB_CAPS_T=0.01 STAB_CAPS_S=0.01" ;;
    CAPSS) echo "STAB_CAPS_S=0.01" ;;
    FU) if chain "$n"; then echo "STAB_REW=feet_air_time=0,joint_power=0 STAB_W_LEGPOWER=-0.02 STAB_W_WHEELPOWER=-0.002"
        else echo "STAB_W_LEGPOWER=-0.02 STAB_W_WHEELPOWER=-0.002"; fi ;;
    JI) echo "STAB_EST=0.1" ;;
    TAN) if chain "$n"; then
           local imu=""; [ "$n" = gallop ] && imu="+XTI_LAG_MAX=1+XTI_GBIAS=0.05+XTI_GGAIN=0.05+XTI_PBIAS=0.02"
           echo "STAB_ACT_DELAY=8 STAB_KP_RANGE=0.85:1.15 STAB_NOISE_SCALE=1.5 $imu"
         else echo "STRIDE_TRAIN_DELAY=8 STAB_KP_RANGE=0.85:1.15 STAB_NOISE_SCALE=1.5"; fi ;;
    PPL) if chain "$n"; then echo "CLEAR_KNOBS=XTC_W=-2.0 +XTC_D0=0.05+XTC_SCALE=0.01+XTC_W_VIOL=-1.0"
         else echo "XTC_W=-2.0 XTC_D0=0.05 XTC_SCALE=0.01 XTC_W_VIOL=-1.0"; fi ;;
    *) echo "UNKNOWN_METHOD_$m"; return 1 ;;
  esac
}

# combinations: methods that attack the same failure (PR37_STABILITY_PLAN.md, section 2)
members() {
  case "$1" in
    C1) echo "CAT PPL" ;;                          # collision-proof: contact ends the episode + 5 cm graded margin
    C2) echo "TAN RMA CAPSS" ;;                    # delay-robust: train with delays, infer them, be noise-insensitive
    C3) echo "SHIN CATJ FU" ;;                     # motor-honest: measured curve + joint-speed rule + energy
    C4) echo "LCP MIRROR JI" ;;                    # smooth and symmetric
    C5) echo "CAT PPL TAN RMA CAPSS SHIN FU LCP MIRROR" ;;   # C1 + C2 + C3 + LCP + mirror augmentation
    *) echo "$1" ;;
  esac
}

arm_knobs() {   # arm net stage -> "env K=V ... +EXTRA+ITEMS"
  local env="" extra="" m kv
  for m in $(members "$1"); do
    for kv in $(method_knobs "$m" "$2" "$3"); do
      case "$kv" in +*) extra="$extra$kv" ;; *) env="$env $kv" ;; esac
    done
  done
  for kv in $(stage_knobs "$2" "$3"); do
    case "$kv" in +*) extra="$kv$extra" ;; *) env="$env $kv" ;; esac
  done
  # two methods that both set STAB_CAT_RULES / STAB_REW_SCALE: CAT's full rule list wins over CATJ's subset
  echo "$env" "$extra"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then arm_knobs "$@"; fi
