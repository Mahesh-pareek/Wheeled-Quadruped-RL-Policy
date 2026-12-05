#!/usr/bin/env bash
# Runs ON the Pi, detached. Stages in order of value; each writes its own file; STAGE shows progress, DONE when finished.
cd "$(dirname "$0")"; PY="$HOME/policy_bench/.venv/bin/python"; P="$1"
st() { echo "$1 $(date +%T)" > STAGE; }
{ uname -a; nproc; cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor; vcgencmd measure_temp get_throttled 2>/dev/null; uptime; ps -eo pcpu,comm --sort=-pcpu | head -6; } > env.txt
st exp2;      $PY exp2.py "$P" 500 > exp2.log 2>&1
st profile;   $PY profile_policy.py "$P" prof_t1.json 1 > prof_t1.log 2>&1
st stackprof; $PY stackprof.py "$P" > stackprof.log 2>&1
st strace;    (command -v strace >/dev/null && PROF_N=600 strace -f -c -o strace_summary.txt $PY profile_policy.py "$P" /dev/null 1 >/dev/null 2>&1) || echo 'no strace' > strace_summary.txt
st perf;      (command -v perf >/dev/null && PROF_N=600 perf stat -e task-clock,context-switches,cpu-migrations,page-faults -o perf_stat.txt $PY profile_policy.py "$P" /dev/null 1 >/dev/null 2>&1) || echo 'no perf' > perf_stat.txt
st exp;       $PY exp.py "$P" 400 > exp.log 2>&1
st done; touch DONE
