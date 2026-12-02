#!/usr/bin/env bash
# Runs ON the Pi, detached. Confirmation run with oneDNN (mkldnn) OFF, original vs optimized policy.
cd "$(dirname "$0")"; PY="$HOME/policy_bench/.venv/bin/python"
st() { echo "$1 $(date +%T)" > STAGE; }
{ uname -a; cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor; vcgencmd measure_temp get_throttled 2>/dev/null; uptime; } > env.txt
st orig_off;  PROF_N=600 MKLDNN=0 $PY profile_policy.py final.pt prof_orig_off.json 1 > prof_orig_off.log 2>&1
st opt_off;   PROF_N=600 MKLDNN=0 $PY profile_policy.py final_low_latency.pt prof_opt_off.json 1 > prof_opt_off.log 2>&1
st strace;    (command -v strace >/dev/null && MKLDNN=0 PROF_N=300 strace -f -c -o strace_summary.txt $PY profile_policy.py final_low_latency.pt /dev/null 1 >/dev/null 2>&1) || echo 'no strace' > strace_summary.txt
st perf;      (command -v perf >/dev/null && MKLDNN=0 PROF_N=300 perf stat -e task-clock,context-switches,cpu-migrations,page-faults -o perf_stat.txt $PY profile_policy.py final_low_latency.pt /dev/null 1 >/dev/null 2>&1) || echo 'no perf' > perf_stat.txt
st done; touch DONE
