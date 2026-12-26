#!/usr/bin/env python3
"""Motor-usage gate (user rule, OBJECTIVES.md 1c): a candidate may not use the motors harder than the reference.
Paired on identical cases (same case id in both result dirs), per joint group (hip/thigh/calf/wheel), from each
case's analysis/metrics.json per_joint: tau_rms, mech_power_mean_abs, unmet_torque_mean within +3 % of the
reference; saturated_frac within +0.01.

    python -I motor_compare.py <results_root> <ref_label> <cand_label> <suite> [<suite> ...]
"""
import glob, json, os, sys
GROUPS = ("hip", "thigh", "calf", "wheel")
REL = ("tau_rms", "mech_power_mean_abs", "unmet_torque_mean")


def load(root, label, suite):
    out = {}
    for f in glob.glob(os.path.join(root, label, suite, "cases/*/analysis/metrics.json")):
        pj = json.load(open(f)).get("per_joint", {})
        g = {}
        for grp in GROUPS:
            js = [v for k, v in pj.items() if f"_{grp}_joint" in k]
            if js:
                g[grp] = {m: sum(float(j.get(m, 0) or 0) for j in js) / len(js) for m in REL + ("saturated_frac",)}
        out[f.split(os.sep)[-3]] = g
    return out


def main(root, ref, cand, suites):
    tot = {(grp, m): [0.0, 0.0] for grp in GROUPS for m in REL + ("saturated_frac",)}
    n = 0
    for s in suites:
        A, B = load(root, ref, s), load(root, cand, s)
        for cid in sorted(set(A) & set(B)):
            n += 1
            for grp in GROUPS:
                for m in REL + ("saturated_frac",):
                    if grp in A[cid] and grp in B[cid]:
                        tot[(grp, m)][0] += A[cid][grp][m]; tot[(grp, m)][1] += B[cid][grp][m]
    print(f"motor gate: {cand} vs {ref}, {n} paired cases, suites {','.join(suites)}")
    print("| group | metric | ref mean | cand mean | change | limit | pass |")
    print("|---|---|---|---|---|---|---|")
    ok_all = True
    for (grp, m), (a, b) in tot.items():
        if not n:
            break
        a, b = a / n, b / n
        if m == "saturated_frac":
            ch, lim, ok = b - a, "+0.01", b - a <= 0.01 + 1e-12
            chs = f"{ch:+.4f}"
        else:
            ch = (b / a - 1) if a > 0 else 0.0
            lim, ok = "+3 %", ch <= 0.03 + 1e-12
            chs = f"{100 * ch:+.1f} %"
        ok_all &= ok
        print(f"| {grp} | {m} | {a:.4g} | {b:.4g} | {chs} | {lim} | {'yes' if ok else '**NO**'} |")
    print(f"\nmotor gate overall: {'PASS' if ok_all and n else 'FAIL' if n else 'no paired cases'}")


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
