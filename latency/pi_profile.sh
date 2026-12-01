#!/usr/bin/env bash
# ./pi_profile.sh start [policy.pt]  : join m2_n11, upload, launch DETACHED run on the Pi, switch back to campus wifi.
# ./pi_profile.sh fetch              : join m2_n11 briefly, copy partial results to ./results_pi/, print stage, switch back.
# Never touches the motors. Always returns to IITD_Secure_GUEST on exit.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; MODE="${1:-start}"; DOG_WIFI="m2_n11"; HOME_WIFI="IITD_Secure_GUEST"
PI="xterra@192.168.4.63"; KEY="$HOME/.ssh/id_ed25519_dog"; STATE="$HERE/.remote_dir"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8 -o IdentityAgent=none)
SCP=(scp -q -i "$KEY" -o IdentityAgent=none)
back() { nmcli connection up "$HOME_WIFI" >/dev/null 2>&1 && echo ">> back on $HOME_WIFI" || echo "!! run: nmcli connection up $HOME_WIFI"; }
trap back EXIT
nmcli connection up "$DOG_WIFI" >/dev/null 2>&1 || { echo "!! could not join $DOG_WIFI"; exit 1; }
for i in $(seq 1 20); do ping -c1 -W1 192.168.4.63 >/dev/null 2>&1 && break; sleep 1; done
"${SSH[@]}" "$PI" true || { echo "!! ssh failed"; exit 1; }
case "$MODE" in
start)
  POLICY="${2:-$HERE/final_fast.pt}"; P="$(basename "$POLICY")"
  "${SSH[@]}" "$PI" 'pkill -f "/pi_prof\." ; true'   # stop leftovers of an earlier run of mine so they cannot skew timings
  DIR="$("${SSH[@]}" "$PI" 'mktemp -d "$HOME/pi_prof.XXXXXX"')"; echo "$DIR" > "$STATE"
  "${SCP[@]}" "$HERE"/{profile_policy.py,exp.py,exp2.py,stackprof.py,remote_runner.sh} "$POLICY" "$PI:$DIR/" || exit 1
  "${SSH[@]}" "$PI" "cd '$DIR' && chmod +x remote_runner.sh && nohup setsid ./remote_runner.sh '$P' >runner.log 2>&1 </dev/null & echo started"
  ;;
start2)
  "${SSH[@]}" "$PI" 'pkill -f remote_runner; pkill -f profile_policy; pkill -f exp2.py; pkill -f exp.py; true'
  DIR="$("${SSH[@]}" "$PI" 'mktemp -d "$HOME/pi_prof.XXXXXX"')"; echo "$DIR" > "$STATE"
  "${SCP[@]}" "$HERE"/{profile_policy.py,remote_runner2.sh,final_fast.pt} "$HERE/../submission/final.pt" "$PI:$DIR/" || exit 1
  "${SSH[@]}" -n "$PI" "cd '$DIR' && chmod +x remote_runner2.sh && (nohup setsid ./remote_runner2.sh >runner.log 2>&1 </dev/null &) ; echo started"
  ;;
fetch)
  DIR="$(cat "$STATE")"; mkdir -p "$HERE/results_pi"
  "${SCP[@]}" "$PI:$DIR/*" "$HERE/results_pi/" 2>/dev/null
  echo ">> stage: $(cat "$HERE/results_pi/STAGE" 2>/dev/null)  done: $([ -e "$HERE/results_pi/DONE" ] && echo yes || echo no)"
  ;;
esac
