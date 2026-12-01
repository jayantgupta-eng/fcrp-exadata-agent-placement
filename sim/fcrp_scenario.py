"""Simulated 60-minute FCRP scenario (16 agents, 40/45/15 R1/R2/R3) that produces Tables III-IV and Figs. 2-3 of the paper.
All values are synthetic outputs of the model below (seed 42). They are NOT measurements on physical hardware.
Usage: python sim/fcrp_scenario.py   (writes results/ ; then run sim/make_figures.py)"""
import numpy as np, csv, json
import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
RES.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)

T, RATE, BP = 3600, 16, 10.0          # 60 min, 16 agents x 1 step/s = 57,600 steps
LAM = {"R1": 2, "R2": 30, "R3": 900}
WAIT = {"R1": 2, "R2": 5, "R3": 60}
COST = {"R1": {"ADG": 1.0, "GG": 1.4, "PRI": 1.6},
        "R2": {"ADG": 1.0, "GG": 0.9, "PRI": 2.0},
        "R3": {"ADG": 1.1, "GG": 1.0, "PRI": 2.5}}
CPU = {"R1": 0.9, "R2": 3.75, "R3": 6.75}                 # % primary CPU-s per read
LAT = {"R1": {"PRI": 4, "ADG": 5, "GG": 8},                # base ms per read
       "R2": {"PRI": 40, "ADG": 25, "GG": 30},
       "R3": {"PRI": 300, "ADG": 200, "GG": 180}}
MIX = ["R1"] * 40 + ["R2"] * 45 + ["R3"] * 15
N_SCOPES, REVOC_RATE, MULTI_FRAC, EPS = 50, 0.2, 0.2, 5   # revocations/s; share of R2 steps reading 2 copies

def lag_series(rng, base, noise, events):
    lag, backlog = np.zeros(T), 0.0
    for i in range(T):
        inflow = sum(r for (s, e, r) in events if s <= i < e)
        backlog = max(0.0, backlog + inflow - 1.0 * (backlog > 0 or inflow > 0))
        lag[i] = base + backlog + abs(rng.normal(0, noise))
    return np.round(lag)

def run(policy, seed=42):
    # Independent random streams so every policy sees the identical workload, lag series, and revocations
    # (common random numbers); only the placement decision differs between policies.
    r_lag, r_rev, r_arr, r_oltp = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)]
    adg = lag_series(r_lag, 0.3, 0.3, [(960, 1740, 1.028)])     # redo burst 16-29 min
    gg = lag_series(r_lag, 3.0, 0.8, [(2160, 3060, 1.052)])     # Replicat slowdown 36-51 min
    revs = {}                                              # scope -> list of revocation times
    for i in range(T):
        for _ in range(r_rev.poisson(REVOC_RATE)):
            revs.setdefault(int(r_rev.integers(N_SCOPES)), []).append(i + r_rev.random())
    # arrivals: (t0, class, scope, two-copy flag, sub-second offset, latency noise), pre-drawn per second
    arrivals = [[(i, MIX[int(r_arr.integers(100))], int(r_arr.integers(N_SCOPES)), r_arr.random() < MULTI_FRAC,
                  r_arr.random(), r_arr.lognormal(0, 0.3)) for _ in range(r_arr.poisson(RATE))] for i in range(T)]
    oltp_noise = r_oltp.lognormal(0, 0.15, T)
    abl = policy.startswith("FCRP")
    no_cost, no_rev, no_bud, no_cut = (policy == "FCRP-cost", policy == "FCRP-rev",
                                       policy == "FCRP-budget", policy == "FCRP-cut")
    cpu_t, viol, expo, rejected, esc = np.zeros(T), 0, 0, 0, 0
    agent_lat, pending, tokens, trace = [], [], BP, []
    for i in range(T):
        tokens = min(BP, tokens + BP)
        lag = {"PRI": 0.0, "ADG": adg[i], "GG": gg[i]}
        new = arrivals[i]
        queue, pending = pending + new, []
        for (t0, k, scope, multi, off, z) in queue:
            now = i + off
            multi = multi and k == "R2"
            def exposed(c):                                # revocation committed but not yet applied on c
                return any(now - lag[c] < tr <= now for tr in revs.get(scope, []))
            if policy == "B1": choice = "PRI"
            elif policy == "B2": choice = "ADG"
            elif policy == "B3":                           # STANDBY_MAX_DATA_DELAY = strictest budget
                if lag["ADG"] > LAM["R1"]: rejected += 1; continue
                choice = "ADG"
            elif policy == "B4": choice = "ADG" if lag["ADG"] <= LAM["R1"] else "PRI"      # one threshold = strictest class
            elif policy == "B4L": choice = "ADG" if lag["ADG"] <= LAM["R2"] else "PRI"  # one threshold = R2 budget
            else:
                elig = [c for c in ("ADG", "GG", "PRI") if lag[c] <= LAM[k] and (no_rev or not exposed(c))]
                if multi: elig = [c for c in elig if c != "PRI"] or elig
                if "PRI" in elig and tokens < CPU[k] and not no_bud: elig.remove("PRI")
                if elig:
                    choice = min(elig, key=(lambda c: lag[c]) if no_cost else (lambda c: COST[k][c]))
                elif i - t0 < WAIT[k]:
                    pending.append((t0, k, scope, multi, off, z))
                    if i == t0: trace.append((i, k, "WAIT"))
                    continue
                else:
                    esc += 1; continue
            if choice == "PRI":
                cpu_t[i] += CPU[k]; tokens -= CPU[k]
            if lag[choice] > LAM[k]: viol += 1
            if exposed(choice): expo += 1
            if multi and abl:                              # second copy for a two-copy step
                other = "ADG" if choice == "GG" else "GG"
                if no_cut and abs(lag["ADG"] - lag["GG"]) > EPS: viol += 1   # mixed cut
            agent_lat.append((i, k, choice, (i - t0) * 1000, z)); trace.append((i, k, choice))
    # latency model: primary slows with total utilisation (OLTP base 45%)
    util = np.clip(0.45 + cpu_t / 100.0, 0, 0.95)
    infl = (1 - 0.45) / (1 - util)
    oltp = 12.0 * infl * oltp_noise
    lats = []
    for (i, k, c, w, z) in agent_lat:
        base = LAT[k][c] * (infl[i] if c == "PRI" else 1.0)
        lats.append(base * z + w)
    return {"violations": viol, "revocation_exposure": expo,
            "primary_cpu_pct": round(float(cpu_t.mean()), 1),
            "oltp_p99_ms": round(float(np.percentile(oltp, 99)), 1),
            "agent_p95_ms": round(float(np.percentile(lats, 95)), 1),
            "rejected": rejected, "escalated": esc, "steps": len(agent_lat) + rejected + esc,
            "waits": sum(1 for p in trace if p[2] == "WAIT"), "arrivals": sum(len(a) for a in arrivals), "_cpu": cpu_t, "_trace": trace, "_adg": adg, "_gg": gg}

rows, summ = [], {}
for name, pol in [("B1", "B1"), ("B2", "B2"), ("B3", "B3"), ("B4", "B4"), ("FCRP", "FCRP")]:
    r = run(pol); summ[name] = r
    rows.append(["III", name] + [r[k] for k in ("violations", "revocation_exposure", "primary_cpu_pct", "oltp_p99_ms", "agent_p95_ms")] + [r["rejected"] + r["escalated"]])
for name, pol in [("FCRP (full)", "FCRP"), ("− cost model", "FCRP-cost"), ("− revocation constraint", "FCRP-rev"),
                  ("− primary budget", "FCRP-budget"), ("− consistent cuts", "FCRP-cut")]:
    r = run(pol); summ[name] = r
    rows.append(["IV", name] + [r[k] for k in ("violations", "revocation_exposure", "primary_cpu_pct")] + ["", "", ""])
with open(RES / "fcrp_results_SIMULATED.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["table", "config", "violations", "revocation_exposure", "primary_cpu_pct", "oltp_p99_ms", "agent_p95_ms", "rejected_or_escalated"]); w.writerows(rows)
clean = {k: {a: b for a, b in v.items() if not a.startswith("_")} for k, v in summ.items()}
json.dump(clean, open(RES / "scenario_summary.json", "w"), indent=1)
print(json.dumps(clean, indent=1))
import pickle; pickle.dump({k: summ[k] for k in ("B1", "B4", "FCRP")}, open(RES / "scenario_runs.pkl", "wb"))
