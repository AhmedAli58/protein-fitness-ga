# Final reproducible results summary

Generation 10; mean ± descriptive SD over seeds 1–3 (`ddof=0`). Fitness is raw oracle output. All values below trace to the canonical reproducible populations listed in run_inventory.csv. Six identical reference reruns are counted once; historical runs are excluded.

| Protein | Mutation / crossover / selection | Random max ± SD | ESM max ± SD | Random population mean ± SD | ESM population mean ± SD |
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

Mutation-range rows use crossover ON and selection 50%. Crossover and selection comparisons use mutation 1. Random mutation 3 is audited and retained in canonical_final_summary.csv; no ESM mutation-3 experiment exists, so no matched ESM value is implied.

## Best tested configuration by mean final maximum

| Protein | Strategy | Mutation | Crossover | Selection | Maximum mean ± SD | Worst-seed maximum |
|---|---|---:|---|---:|---:|---:|
| Pab1 | Random | 1 | ON | 20% | 1.381882 ± 0.146606 | 1.197348 |
| Pab1 | ESM | 1 | ON | 20% | 1.447789 ± 0.072167 | 1.353761 |
| AMIE | Random | 1 | ON | 20% | 0.256573 ± 0.002944 | 0.252442 |
| AMIE | ESM | 1 | ON | 20% | 0.263689 ± 0.002645 | 0.260127 |

## Highest individual across all audited configurations

This scope includes Random mutation 3, unlike the restricted Random-vs-ESM mutation-1/5/10 comparison.

| Protein | Strategy | Score | Mutation | Crossover | Selection | Seed | First generation |
|---|---|---:|---:|---|---:|---:|---:|
| Pab1 | Random | 1.744896 | 3 | ON | 50% | 2 | 8 |
| Pab1 | ESM | 1.529170 | 1 | ON | 20% | 3 | 10 |
| AMIE | Random | 0.259094 | 1 | ON | 20% | 3 | 10 |
| AMIE | ESM | 0.266457 | 1 | ON | 20% | 2 | 10 |

## Concise interpretation

- Mutation 1 gives the largest average final maximum among 1/5/10 for each protein and strategy under the original ON/50% controls. ESM has higher aggregate max and population-mean fitness in all ten matched settings in the table.
- Crossover ON beats OFF in all six matched Random seeds for final maximum. ESM is mixed: OFF slightly raises the Pab1 mean maximum with higher SD, while AMIE favors ON on average.
- Selection 20% increases average final maximum in all four protein/strategy groups, but decreases diversity in all four. Population mean improves for Pab1 and slightly declines for AMIE.
- The best tested configuration by average final maximum is mutation 1 / ON / 20% for both strategies and proteins. This does not imply that it is optimal outside the tested settings.
- Highest individual and strongest average are different criteria: Random Pab1 mutation 3 seed 2 reaches 1.744896, while its three-seed mean is 1.271315 ± 0.336009. The restricted 1/5/10-plus-operators maximum is 1.556005 at mutation 1 / ON / 20%, seed 2.

These are descriptive results from three seeds, not significance tests or measured biological function. Mutation 5/10 interactions with crossover OFF or selection 20% were not tested. Novelty/diversity use unnormalized residue counts and should not be compared directly between proteins of different lengths.

Full precision, per-seed maxima, highest sequences, generation-wise metrics, novelty/diversity and worst-seed scores are in the canonical CSVs. Use only the approved artifacts listed in recommended_sources.json for final reporting.
