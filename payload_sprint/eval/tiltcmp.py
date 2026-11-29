import csv,glob,os,sys,statistics as st
# usage: tiltcmp.py name:dir ... -> per run: safe, fails, 100 m (0 kg), mean/max tilt, mean roll over sprint cases
for spec in sys.argv[1:]:
    n,dd=spec.split(":")
    for p in ["real","hard"]:
        safe=m=0; tl=[]; rl=[]; t=[]; fails=[]
        for s in ["42","7"]:
            f=f"hyb/{dd}/{n}__{p}_M1_s{s}/summary.csv"
            if not os.path.isfile(f): continue
            rs=list(csv.DictReader(open(f))); safe+=sum(r['safety_pass']=='True' for r in rs); m+=len(rs)
            fails+=[s+":"+r['scenario_id'][12:] for r in rs if r['safety_pass']!='True']
            tl+=[float(r['max_tilt_deg']) for r in rs]; rl+=[float(r['max_roll_abs_deg']) for r in rs]
            t+=[float(r["finish_100m_s"]) for r in rs if "fullstick_dash_8.5_0kg" in r["scenario_id"] and r["finish_100m_s"] not in ("","nan")]
        if m: print(f"{n:8s} {p}  {safe}/{m} {fails}  100m {st.mean(t):.2f}  tilt mean {st.mean(tl):.1f} max {max(tl):.1f}  roll mean {st.mean(rl):.1f} max {max(rl):.1f}")
