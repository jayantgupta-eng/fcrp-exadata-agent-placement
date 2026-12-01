"""Robustness check: rerun the scenario for a range of seeds and report min-max per policy and metric.
Usage: python sim/multiseed.py [first_seed] [last_seed]   (default 1 20; writes results/multiseed_summary.json)"""
import json, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parent / "results"; RES.mkdir(exist_ok=True)
src = (HERE / "fcrp_scenario.py").read_text().split("rows, summ = [], {}")[0]   # model only, no output
ns = {"__file__": str(HERE / "fcrp_scenario.py")}; exec(src, ns)
a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, 20)
pols = [("B1","B1"),("B2","B2"),("B3","B3"),("B4","B4"),("FCRP","FCRP"),("-cost","FCRP-cost"),("-rev","FCRP-rev"),("-budget","FCRP-budget"),("-cut","FCRP-cut")]
out = {n: [] for n, _ in pols}
for seed in range(a, b + 1):
    for n, p in pols:
        r = ns["run"](p, seed=seed)
        out[n].append({k: r[k] for k in ("violations","revocation_exposure","primary_cpu_pct","oltp_p99_ms","agent_p95_ms","rejected")})
summ = {"seeds": [a, b], **{n: {k: [min(x[k] for x in v), max(x[k] for x in v)] for k in v[0]} for n, v in out.items()}}
json.dump(summ, open(RES / "multiseed_summary.json", "w"), indent=1)
for n, v in summ.items(): print(n, v)
