# Final reproducible results

Generation 10; mean ± descriptive SD across seeds 1–3 (`ddof=0`). Fitness is raw oracle prediction. Historical runs, duplicate controls and supplementary mutation 3 are excluded.

| Protein | Mutation / crossover / selection | Random maximum ± SD | ESM maximum ± SD | Random population mean ± SD | ESM population mean ± SD |
|---|---|---:|---:|---:|---:|
| Pab1 | 1 / ON / 50% | 1.271734 ± 0.084090 | 1.288240 ± 0.042301 | 0.805327 ± 0.032422 | 0.995280 ± 0.016996 |
| Pab1 | 5 / ON / 50% | 0.977614 ± 0.031836 | 1.153801 ± 0.081446 | 0.328321 ± 0.131707 | 0.755933 ± 0.029281 |
| Pab1 | 10 / ON / 50% | 0.948457 ± 0.022396 | 1.059802 ± 0.047984 | 0.151201 ± 0.016062 | 0.650722 ± 0.049056 |
| Pab1 | 1 / OFF / 50% | 1.155272 ± 0.047113 | 1.297371 ± 0.087380 | 0.815732 ± 0.036315 | 0.989149 ± 0.023304 |
| Pab1 | 1 / ON / 20% | 1.381882 ± 0.146606 | 1.447789 ± 0.072167 | 0.905753 ± 0.052137 | 1.094333 ± 0.053876 |
| AMIE | 1 / ON / 50% | 0.250816 ± 0.004077 | 0.256466 ± 0.003956 | -0.151193 ± 0.080645 | 0.016559 ± 0.104877 |
| AMIE | 5 / ON / 50% | 0.238037 ± 0.002871 | 0.250677 ± 0.006496 | -1.402590 ± 0.172359 | -0.705100 ± 0.078585 |
| AMIE | 10 / ON / 50% | 0.231696 ± 0.001398 | 0.234610 ± 0.002728 | -3.013434 ± 0.089926 | -1.920954 ± 0.115239 |
| AMIE | 1 / OFF / 50% | 0.245769 ± 0.001495 | 0.252051 ± 0.001872 | -0.090975 ± 0.078687 | -0.011040 ± 0.082065 |
| AMIE | 1 / ON / 20% | 0.256573 ± 0.002944 | 0.263689 ± 0.002645 | -0.167932 ± 0.113994 | 0.004196 ± 0.072148 |

## Files

- `canonical_final_summary.csv`: 20 settings, all four metrics, seed maxima and worst-seed values.
- `canonical_generation_summary.csv`: the same settings across generations 0–10 (220 rows).
- `per_seed_metrics.csv`: 60 unique runs × 11 generations (660 rows), including WT and original run identity.
- `random_vs_esm.csv`: compact matched comparison above; `crossover.csv` and `selection.csv`: operator comparisons.
- `novelty_diversity.csv`: final Hamming-distance metrics; `highest_individuals.csv`: exact highest sequences within the final comparison.
- `provenance.json`: final-file and figure hashes, original approved paths/hashes, saved configurations, runtime inventories and archived raw-run hashes.

Novelty is mean raw Hamming distance from WT; diversity is mean over 4,950 unordered non-self pairs within each 100-member population. Seed SD is not an uncertainty interval. Full precision is retained in CSVs.

## Provenance and scope

The original approved data and full raw populations/event logs remain in Git commit `4bdbbb4b4410edd934d0eb9758f1c434c8d59900`. The compact CSVs retain the exact approved field strings; only out-of-scope rows/columns were removed. No numeric values were recomputed when packaging them.

To recover any original file from a full Git clone, use its path from `provenance.json`:

```sh
git show 4bdbbb4b4410edd934d0eb9758f1c434c8d59900:results/final_audit_20260909/recommended_sources.json
```

Normal result verification and figure generation need neither Git history nor model weights. Full raw-population or ESM-event re-auditing requires recovering the archived files; this compact bundle checks approved per-seed metrics, not raw pairwise distances or model inference.

The best tested setting by average final maximum is mutation 1 / ON / 20% for both proteins and strategies. The highest individual is a different criterion: Random Pab1 reaches 1.5560046434402466 within this final scope; the larger supplementary mutation-3 record is outside it.

Random and ESM have exactly matched generation-0 populations and scientific settings. Random used an unset `PYTHONHASHSEED`, ESM used 1; some earlier Random runs predate seven ESM dependencies. The saved environments are retained in the provenance mapping. Exact bit repeatability is scoped to the recorded hardware/software and batch sizes.

Pab1 WT scored alone is 0.842862606048584; in its initial population batch it is 0.8428624868392944. The saved singleton score remains the selection threshold and figure reference. AMIE WT is 0.22420266270637512.
