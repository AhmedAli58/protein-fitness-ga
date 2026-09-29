# Final maximum-fitness figures

Repository: `/Users/ahmedali/Documents/Internship/protein-fitness-ga`

These 12 new figures visualize existing approved reproducible data; no experiments or model inference were run. The new layouts are derived exports, not artifacts already listed in the original audit allowlist.

Approval authority: `results/final_audit_20260909/recommended_sources.json`. All 58 approved artifact hashes match. Historical data, excluded rebuilds, legacy figures and mutation 1/3 comparisons are excluded.

**Metric:** at each generation, take the maximum raw oracle fitness in each seed’s population, then average over seeds 1–3. Shading is ±1 descriptive population SD (`ddof=0`), not SEM or a confidence interval. WT is the saved wild-type oracle score.

**Style:** identical 8 × 5.6 inch layouts, DejaVu Sans fonts, generation ticks 0–10, line/marker encodings, and blue/orange/olive palette. The y-axis is fixed at 0.80–1.62 for all Pab1 figures and 0.220–0.270 for all AMIE figures. These focused scales do not start at zero. Protein-specific ranges preserve visibility without changing scales between comparisons for a protein.

**Chart contract:** 12 static line charts, each comparing trajectories over 11 saved generations. Each mutation figure has three series; each operator figure has two. Lines are appropriate throughout because every figure compares generation trajectories. PNG exports are 300 dpi; PDF exports retain vector lines and embedded fonts.

**Exact common sources:** mean and SD: `results/final_audit_20260909/canonical_generation_summary.csv`; per-seed validation and WT: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`; final-value cross-check: `results/final_audit_20260909/canonical_final_summary.csv`. `PLOTTED_VALUES.csv` records every source row, plotted bound, seed value and raw run.

**Reproduce into a fresh directory:**

```sh
.venv/bin/python -B report_figures/generate_figures.py --repo "/Users/ahmedali/Documents/Internship/protein-fitness-ga" --output /tmp/GA_report_figures_reproduced
```

The generator refuses existing output directories and outputs under `results/`.

## 01_Pab1_Random_Mutation

- Files: [01_Pab1_Random_Mutation.png](01_Pab1_Random_Mutation.png) · [01_Pab1_Random_Mutation.pdf](01_Pab1_Random_Mutation.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: Pab1, Random; Mutation range: 1 / 5 / 10; controls: Crossover ON · Selection 50%.
- Lines: Mutation 1 (#0072B2, - line, o marker); Mutation 5 (#D55E00, -- line, s marker); Mutation 10 (#8A7800, -. line, ^ marker); grey dotted WT = 0.84286260604858398.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Mutation 1: **1.271734 ± 0.084090**; Mutation 5: **0.977614 ± 0.031836**; Mutation 10: **0.948457 ± 0.022396**.
- Interpretation: Mutation 1 finishes with the highest average maximum fitness; mutation 5 and 10 finish lower. Mutation 10 shows no improvement in the mean maximum over these generations.

## 02_AMIE_Random_Mutation

- Files: [02_AMIE_Random_Mutation.png](02_AMIE_Random_Mutation.png) · [02_AMIE_Random_Mutation.pdf](02_AMIE_Random_Mutation.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: AMIE, Random; Mutation range: 1 / 5 / 10; controls: Crossover ON · Selection 50%.
- Lines: Mutation 1 (#0072B2, - line, o marker); Mutation 5 (#D55E00, -- line, s marker); Mutation 10 (#8A7800, -. line, ^ marker); grey dotted WT = 0.22420266270637512.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Mutation 1: **0.250816 ± 0.004077**; Mutation 5: **0.238037 ± 0.002871**; Mutation 10: **0.231696 ± 0.001398**.
- Interpretation: Mutation 1 finishes highest, followed by mutation 5 and mutation 10. Mutation 10 retains its initial mean maximum throughout the run.

## 03_Pab1_ESM_Mutation

- Files: [03_Pab1_ESM_Mutation.png](03_Pab1_ESM_Mutation.png) · [03_Pab1_ESM_Mutation.pdf](03_Pab1_ESM_Mutation.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: Pab1, ESM; Mutation range: 1 / 5 / 10; controls: Crossover ON · Selection 50%.
- Lines: Mutation 1 (#0072B2, - line, o marker); Mutation 5 (#D55E00, -- line, s marker); Mutation 10 (#8A7800, -. line, ^ marker); grey dotted WT = 0.84286260604858398.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Mutation 1: **1.288240 ± 0.042301**; Mutation 5: **1.153801 ± 0.081446**; Mutation 10: **1.059802 ± 0.047984**.
- Interpretation: Mutation 1 finishes with the highest average maximum fitness, followed by mutation 5 and mutation 10. Larger mutation counts produce lower final maxima in this comparison.

## 04_AMIE_ESM_Mutation

- Files: [04_AMIE_ESM_Mutation.png](04_AMIE_ESM_Mutation.png) · [04_AMIE_ESM_Mutation.pdf](04_AMIE_ESM_Mutation.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: AMIE, ESM; Mutation range: 1 / 5 / 10; controls: Crossover ON · Selection 50%.
- Lines: Mutation 1 (#0072B2, - line, o marker); Mutation 5 (#D55E00, -- line, s marker); Mutation 10 (#8A7800, -. line, ^ marker); grey dotted WT = 0.22420266270637512.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Mutation 1: **0.256466 ± 0.003956**; Mutation 5: **0.250677 ± 0.006496**; Mutation 10: **0.234610 ± 0.002728**.
- Interpretation: Mutation 1 finishes highest, followed by mutation 5 and mutation 10. The shaded bands describe variation across the three seeds; they are not confidence intervals.

## 05_Pab1_Random_Crossover

- Files: [05_Pab1_Random_Crossover.png](05_Pab1_Random_Crossover.png) · [05_Pab1_Random_Crossover.pdf](05_Pab1_Random_Crossover.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: Pab1, Random; Crossover: ON vs OFF; controls: Mutation 1 · Selection 50%.
- Lines: Crossover ON (#0072B2, - line, o marker); Crossover OFF (#D55E00, -- line, s marker); grey dotted WT = 0.84286260604858398.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Crossover ON: **1.271734 ± 0.084090**; Crossover OFF: **1.155272 ± 0.047113**.
- Interpretation: Crossover ON finishes with a higher average maximum fitness than OFF. The ON curve gains more during the later generations.

## 06_AMIE_Random_Crossover

- Files: [06_AMIE_Random_Crossover.png](06_AMIE_Random_Crossover.png) · [06_AMIE_Random_Crossover.pdf](06_AMIE_Random_Crossover.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: AMIE, Random; Crossover: ON vs OFF; controls: Mutation 1 · Selection 50%.
- Lines: Crossover ON (#0072B2, - line, o marker); Crossover OFF (#D55E00, -- line, s marker); grey dotted WT = 0.22420266270637512.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Crossover ON: **0.250816 ± 0.004077**; Crossover OFF: **0.245769 ± 0.001495**.
- Interpretation: Crossover ON finishes with a higher average maximum fitness than OFF. The advantage is modest in absolute oracle-fitness units.

## 07_Pab1_ESM_Crossover

- Files: [07_Pab1_ESM_Crossover.png](07_Pab1_ESM_Crossover.png) · [07_Pab1_ESM_Crossover.pdf](07_Pab1_ESM_Crossover.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: Pab1, ESM; Crossover: ON vs OFF; controls: Mutation 1 · Selection 50%.
- Lines: Crossover ON (#0072B2, - line, o marker); Crossover OFF (#D55E00, -- line, s marker); grey dotted WT = 0.84286260604858398.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Crossover ON: **1.288240 ± 0.042301**; Crossover OFF: **1.297371 ± 0.087380**.
- Interpretation: Crossover OFF finishes slightly higher on average than ON, with greater variation across seeds. The difference is descriptive and does not establish statistical significance.

## 08_AMIE_ESM_Crossover

- Files: [08_AMIE_ESM_Crossover.png](08_AMIE_ESM_Crossover.png) · [08_AMIE_ESM_Crossover.pdf](08_AMIE_ESM_Crossover.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: AMIE, ESM; Crossover: ON vs OFF; controls: Mutation 1 · Selection 50%.
- Lines: Crossover ON (#0072B2, - line, o marker); Crossover OFF (#D55E00, -- line, s marker); grey dotted WT = 0.22420266270637512.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Crossover ON: **0.256466 ± 0.003956**; Crossover OFF: **0.252051 ± 0.001872**.
- Interpretation: Crossover ON finishes with a higher average maximum fitness than OFF. Both settings improve over their initial mean maximum.

## 09_Pab1_Random_Selection

- Files: [09_Pab1_Random_Selection.png](09_Pab1_Random_Selection.png) · [09_Pab1_Random_Selection.pdf](09_Pab1_Random_Selection.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: Pab1, Random; Selection: 50% vs 20%; controls: Mutation 1 · Crossover ON.
- Lines: Selection 50% (#0072B2, - line, o marker); Selection 20% (#D55E00, -- line, s marker); grey dotted WT = 0.84286260604858398.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Selection 50%: **1.271734 ± 0.084090**; Selection 20%: **1.381882 ± 0.146606**.
- Interpretation: Selection 20% finishes with a higher average maximum fitness than 50%, with greater variation across seeds. The graph describes maximum fitness only, not population mean or diversity.

## 10_AMIE_Random_Selection

- Files: [10_AMIE_Random_Selection.png](10_AMIE_Random_Selection.png) · [10_AMIE_Random_Selection.pdf](10_AMIE_Random_Selection.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: AMIE, Random; Selection: 50% vs 20%; controls: Mutation 1 · Crossover ON.
- Lines: Selection 50% (#0072B2, - line, o marker); Selection 20% (#D55E00, -- line, s marker); grey dotted WT = 0.22420266270637512.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Selection 50%: **0.250816 ± 0.004077**; Selection 20%: **0.256573 ± 0.002944**.
- Interpretation: Selection 20% finishes with a higher average maximum fitness than 50%. This is a descriptive comparison of three seeds.

## 11_Pab1_ESM_Selection

- Files: [11_Pab1_ESM_Selection.png](11_Pab1_ESM_Selection.png) · [11_Pab1_ESM_Selection.pdf](11_Pab1_ESM_Selection.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: Pab1, ESM; Selection: 50% vs 20%; controls: Mutation 1 · Crossover ON.
- Lines: Selection 50% (#0072B2, - line, o marker); Selection 20% (#D55E00, -- line, s marker); grey dotted WT = 0.84286260604858398.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Selection 50%: **1.288240 ± 0.042301**; Selection 20%: **1.447789 ± 0.072167**.
- Interpretation: Selection 20% finishes with a higher average maximum fitness than 50%. The largest late improvement for selection 20% occurs at generation 10.

## 12_AMIE_ESM_Selection

- Files: [12_AMIE_ESM_Selection.png](12_AMIE_ESM_Selection.png) · [12_AMIE_ESM_Selection.pdf](12_AMIE_ESM_Selection.pdf)
- Exact plotted mean/SD source: `results/final_audit_20260909/canonical_generation_summary.csv`.
- Exact WT/per-seed source: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`.
- Exact final-value check source: `results/final_audit_20260909/canonical_final_summary.csv`.
- Comparison: AMIE, ESM; Selection: 50% vs 20%; controls: Mutation 1 · Crossover ON.
- Lines: Selection 50% (#0072B2, - line, o marker); Selection 20% (#D55E00, -- line, s marker); grey dotted WT = 0.22420266270637512.
- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).
- Generation 10: Selection 50%: **0.256466 ± 0.003956**; Selection 20%: **0.263689 ± 0.002645**.
- Interpretation: Selection 20% finishes with a higher average maximum fitness than 50%. Both curves improve during the run.
