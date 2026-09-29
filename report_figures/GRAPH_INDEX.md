# Final report figures

Twelve maximum-fitness comparisons, each supplied as PNG (300 dpi) and vector PDF. The original validated image bytes are preserved.

All curves use `results/final/canonical_generation_summary.csv`; WT and seed checks use `results/final/per_seed_metrics.csv`. Final endpoints match `results/final/canonical_final_summary.csv`. Lines are the mean of three per-seed maxima; bands are ±1 descriptive SD (`ddof=0`). The grey dotted line is WT.

Pab1 plots share y-range 0.80–1.62; AMIE plots share 0.220–0.270. Axes intentionally do not start at zero. Fonts, generation axis and styling are consistent.

| File stem (PNG and PDF) | Comparison | Fixed controls |
|---|---|---|
| [01_Pab1_Random_Mutation.png](01_Pab1_Random_Mutation.png) · [PDF](01_Pab1_Random_Mutation.pdf) | Pab1 Random: mutation 1 / 5 / 10 | crossover ON; selection 50% |
| [02_AMIE_Random_Mutation.png](02_AMIE_Random_Mutation.png) · [PDF](02_AMIE_Random_Mutation.pdf) | AMIE Random: mutation 1 / 5 / 10 | crossover ON; selection 50% |
| [03_Pab1_ESM_Mutation.png](03_Pab1_ESM_Mutation.png) · [PDF](03_Pab1_ESM_Mutation.pdf) | Pab1 ESM: mutation 1 / 5 / 10 | crossover ON; selection 50% |
| [04_AMIE_ESM_Mutation.png](04_AMIE_ESM_Mutation.png) · [PDF](04_AMIE_ESM_Mutation.pdf) | AMIE ESM: mutation 1 / 5 / 10 | crossover ON; selection 50% |
| [05_Pab1_Random_Crossover.png](05_Pab1_Random_Crossover.png) · [PDF](05_Pab1_Random_Crossover.pdf) | Pab1 Random: ON / OFF | mutation 1; selection 50% |
| [06_AMIE_Random_Crossover.png](06_AMIE_Random_Crossover.png) · [PDF](06_AMIE_Random_Crossover.pdf) | AMIE Random: ON / OFF | mutation 1; selection 50% |
| [07_Pab1_ESM_Crossover.png](07_Pab1_ESM_Crossover.png) · [PDF](07_Pab1_ESM_Crossover.pdf) | Pab1 ESM: ON / OFF | mutation 1; selection 50% |
| [08_AMIE_ESM_Crossover.png](08_AMIE_ESM_Crossover.png) · [PDF](08_AMIE_ESM_Crossover.pdf) | AMIE ESM: ON / OFF | mutation 1; selection 50% |
| [09_Pab1_Random_Selection.png](09_Pab1_Random_Selection.png) · [PDF](09_Pab1_Random_Selection.pdf) | Pab1 Random: 50% / 20% | mutation 1; crossover ON |
| [10_AMIE_Random_Selection.png](10_AMIE_Random_Selection.png) · [PDF](10_AMIE_Random_Selection.pdf) | AMIE Random: 50% / 20% | mutation 1; crossover ON |
| [11_Pab1_ESM_Selection.png](11_Pab1_ESM_Selection.png) · [PDF](11_Pab1_ESM_Selection.pdf) | Pab1 ESM: 50% / 20% | mutation 1; crossover ON |
| [12_AMIE_ESM_Selection.png](12_AMIE_ESM_Selection.png) · [PDF](12_AMIE_ESM_Selection.pdf) | AMIE ESM: 50% / 20% | mutation 1; crossover ON |

From the repository root:

```sh
.venv/bin/python -B report_figures/figures.py --verify
.venv/bin/python -B report_figures/figures.py --output figures_reproduced
```

Use a new output directory outside `results/` and `report_figures/`. No models or experiments are involved. Verification checks all 308 plotted mean/SD points, seed aggregation, final tables, WT and published file hashes.

The images retain their original embedded source paths to preserve their bytes. Those paths now refer to the archived approved CSVs identified in `results/final/provenance.json`; the current filtered equivalents are the CSVs above. PNG reproduction is checked byte-for-byte in the pinned environment; PDF date metadata may differ.
