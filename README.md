# FCRP: Freshness-and-Cost-Aware Retrieval Placement for AI Agents on Exadata

Reference simulator, figures, and manuscript for the paper
**"Freshness-and-Cost-Aware Retrieval Placement for AI Agents on Exadata Maximum Availability Architectures"**
by Jayant Gupta.

> **WARNING: ALL RESULTS IN THIS REPOSITORY ARE SIMULATED.**
> Every number, table, and figure here is produced by a seeded discrete-time model.
> None of them are measurements on physical Exadata, Active Data Guard, or GoldenGate systems.
> Validation on real systems is future work.

## Contents

| Path | Description |
|---|---|
| `paper/` | Manuscript (IEEE format), DOCX and PDF |
| `sim/fcrp_scenario.py` | Seeded scenario model: baselines B1–B4, FCRP, and ablations |
| `sim/make_figures.py` | Regenerates Figure 2 (replica lag and placement) and Figure 3 (primary CPU) |
| `sim/multiseed.py` | Robustness run across seeds (default 1–20) |
| `results/` | Generated CSV/JSON outputs |
| `figures/` | Generated figures |

## Reproduce

```bash
pip install -r requirements.txt
python3 sim/fcrp_scenario.py     # results/fcrp_results_SIMULATED.csv, results/scenario_summary.json
python3 sim/make_figures.py      # figures/fig2_scenario.png, figures/fig3_scenario.png
python3 sim/multiseed.py 1 20    # results/multiseed_summary.json (takes a few minutes)
```

The default seed is 42. All policies see the same 57,832 agent read steps (common random numbers via independent `SeedSequence` streams).

## Key model outputs (seed 42)

| Policy | Freshness violations | Revocation exposures | Primary CPU | OLTP p99 (ms) | Agent p95 (ms) | Rejected steps |
|---|---|---|---|---|---|---|
| B1 primary-only | 0 | 0 | 49.2% | 179.8 | 3315.9 | 0 |
| B2 nearest replica | 4712 | 569 | 0.0% | 16.9 | 227.2 | 0 |
| B3 static lag threshold | 0 | 100 | 0.0% | 16.9 | 228.4 | 11818 |
| B4 lag-aware fallback | 0 | 100 | 10.0% | 159.3 | 491.1 | 0 |
| FCRP | 0 | 0 | 1.4% | 17.9 | 210.1 | 0 |

Across seeds 1–20, FCRP had zero violations, zero revocation exposures, and zero rejected steps on every seed, with primary CPU of 1.3–1.4%. See `results/multiseed_summary.json` for the full ranges.

## Citation

```bibtex
@misc{gupta2026fcrp,
  author = {Jayant Gupta},
  title  = {Freshness-and-Cost-Aware Retrieval Placement for AI Agents on Exadata Maximum Availability Architectures},
  year   = {2026},
  note   = {Manuscript and reference simulator},
  howpublished = {\url{https://github.com/jayantgupta-eng/fcrp-exadata-agent-placement}}
}
```

## License

MIT. See `LICENSE`.
