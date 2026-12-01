"""Figs. 2-3 of the paper from the simulated scenario. Run sim/fcrp_scenario.py first (reads results/scenario_runs.pkl)."""
import pickle, numpy as np, matplotlib
import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
RES.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = pickle.load(open(RES / "scenario_runs.pkl", "rb"))
T = len(R["FCRP"]["_adg"]); tm = np.arange(T) / 60
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                     "axes.linewidth": 0.6, "lines.linewidth": 0.9})
STAMP = None
BANDS = [(16, 29, "redo burst"), (36, 51, "Replicat slowdown")]
def trail(x, w):
    c = np.cumsum(np.insert(x, 0, 0.0)); n = np.minimum(np.arange(1, len(x) + 1), w)
    return (c[1:] - c[np.arange(1, len(x) + 1) - n]) / n
fig, (a1, a2) = plt.subplots(2, 1, figsize=(3.5, 3.9), sharex=True, gridspec_kw={"height_ratios": [1.15, 1], "hspace": 0.12})
a1.plot(tm, R["FCRP"]["_adg"], color="#1f4e79", label="ADG standby apply lag")
a1.plot(tm, R["FCRP"]["_gg"], color="#c55a11", label="GoldenGate replica lag")
a1.axhline(2, color="k", ls=":", lw=0.8); a1.axhline(30, color="k", ls="--", lw=0.8)
a1.text(31, 31.5, "Λ(R2) = 30 s", fontsize=6.5, ha="right"); a1.text(59.5, 9.5, "Λ(R1) = 2 s", fontsize=6.5, ha="right")
for s, e, lab in BANDS:
    a1.axvspan(s, e, color="0.9", zorder=0); a1.text((s + e) / 2, 62, lab, ha="center", fontsize=6.5)
a1.set_ylim(0, 68); a1.set_ylabel("Lag (s)"); a1.legend(loc="upper left", bbox_to_anchor=(0, 0.86), fontsize=6.5, frameon=False)
rows = {"PRI": 4, "ADG": 3, "GG": 2, "WAIT": 1, "ESC": 0}; rng = np.random.default_rng(7)
for k, col, mk in (("R1", "#2e7d32", "o"), ("R2", "#6a1b9a", "^")):
    pts = [p for p in R["FCRP"]["_trace"] if p[1] == k and rng.random() < 0.02]
    a2.scatter([p[0] / 60 for p in pts], [rows[p[2]] + (0.15 if k == "R1" else -0.15) + rng.normal(0, 0.04) for p in pts],
               s=2.5, color=col, marker=mk, lw=0, label=k + " step")
for s, e, _ in BANDS: a2.axvspan(s, e, color="0.9", zorder=0)
a2.set_yticks(list(rows.values())); a2.set_yticklabels(["Primary", "ADG standby", "GG replica", "Wait", "Escalate"])
a2.set_ylim(-0.6, 4.6); a2.set_xlim(0, 60); a2.set_xlabel("Time (min)")
a2.legend(loc="lower right", fontsize=6.5, markerscale=3, ncol=2, borderpad=0.3)
fig.savefig(FIG / "fig2_scenario.png", dpi=300, bbox_inches="tight")
fig, ax = plt.subplots(figsize=(3.5, 2.3))
for p, col, lab in (("B1", "#7f7f7f", "B1 direct-to-primary"), ("B4", "#c55a11", "B4 lag-threshold routing (2 s)"), ("FCRP", "#1f4e79", "FCRP")):
    ax.plot(tm, trail(R[p]["_cpu"], 60), color=col, label=lab, lw=0.6 if p == "B1" else 0.9)
ax.axhline(10, color="k", ls="--", lw=0.8); ax.text(59.5, 11, "budget $B_p$ = 10%", ha="right", fontsize=6.5)
for s, e, _ in BANDS: ax.axvspan(s, e, color="0.9", zorder=0)
ax.set_xlim(0, 60); ax.set_ylim(0, 80); ax.set_xlabel("Time (min)"); ax.set_ylabel("Agent-induced primary CPU (%)")
ax.legend(loc="upper left", fontsize=6.5, frameon=False)
fig.savefig(FIG / "fig3_scenario.png", dpi=300, bbox_inches="tight")
