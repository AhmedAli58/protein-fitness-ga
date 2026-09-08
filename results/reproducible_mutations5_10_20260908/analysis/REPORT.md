# Reproducible random mutation 5 and 10

All 12 requested runs completed with population 100 and generations 0–10. Each run saves configuration, seed, all 1,100 population records, and generation-wise max/mean fitness, novelty and diversity in `metrics.csv`. These runs are designated as the future random baseline; no ESM was implemented or run.

The only pipeline change was adding 5 and 10 to accepted command-line mutation counts. The runner body, WT sequences, checkpoints, selection 50% of WT-or-better, crossover, one elite, mutation operator, seeding, CPU precision and batch sizes are unchanged. Initialization still uses WT plus 99 unique single mutants, as in the existing pipeline.

## Generation 10

Mean ± descriptive SD over seeds 1–3 (`ddof=0`). Novelty/diversity count amino-acid mismatches, without length normalization.

| Protein | Mutation | Maximum fitness | Population mean fitness | Novelty | Diversity |
| --- | ---: | ---: | ---: | ---: | ---: |
| AMIE | 5 | 0.238037 ± 0.002871 | -1.402590 ± 0.172359 | 15.320000 ± 2.244207 | 12.370370 ± 0.250509 |
| AMIE | 10 | 0.231696 ± 0.001398 | -3.013434 ± 0.089926 | 10.883333 ± 0.004714 | 19.500337 ± 0.006334 |
| Pab1 | 5 | 0.977614 ± 0.031836 | 0.328321 ± 0.131707 | 13.916667 ± 8.340761 | 13.471111 ± 5.540718 |
| Pab1 | 10 | 0.948457 ± 0.022396 | 0.151201 ± 0.016062 | 10.756667 ± 0.026247 | 18.437710 ± 0.015423 |

## Historical comparison

Historical files available: 0/12. Missing historical values and deltas remain blank in the comparison CSV, not zero or an equality claim.

**Historical 5/10 comparison could not be performed.** No historical mutation-5/10 files were found in the current repository or available Git history, and none were available in the supplied historical directory at analysis time. There is no basis to report agreement, numerical differences or their causes. Existing mutation-1/3 files were not substituted. The new baselines are valid independently of this unavailable comparison.

All 111 pre-existing result/artifact files were verified unchanged by SHA-256, including prior reproducible runs and historical CSVs.

## Validation and metric definitions

Every raw result checksum and complete generation was checked. Configurations, oracle metadata/checksums and runtime match the prior reproducible 1/3 framework; generation-0 sequences and fitness match the corresponding mutation-1 run exactly for all seeds.

Novelty is the mean distance to configured WT across 100 members. Diversity is the mean over all 4,950 unordered distinct-member pairs, independently checked using per-position residue counts. Each seed is calculated separately, then aggregated with ddof=0. These SDs are descriptive, not confidence intervals. The 12 configurations were each run once; this batch does not add repeatability tests or establish cross-platform bit identity.

## Deliverables

- [Raw runs](../raw/) with configuration, full populations, summary and per-run metrics.
- [Generation summary](generation_summary.csv), [per-seed metrics](per_run_generation_metrics.csv), [final table CSV](final_generation_summary.csv), [novelty/diversity](novelty_diversity.csv).
- [Historical comparison](historical_comparison.csv) and [availability status](historical_comparison_status.csv).
- [Future random baseline registry](future_random_baseline.json) with run paths and checksums.
- [Validation](validation.json) and [execution manifest](../execution_manifest.json).

![Pab1 trajectories](Pab1_trajectories.png)

![AMIE trajectories](AMIE_trajectories.png)

## Commands used

```bash
.venv/bin/python -u run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 5 --output-dir results/reproducible_mutations5_10_20260908/raw/mutation5
.venv/bin/python -u run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 10 --output-dir results/reproducible_mutations5_10_20260908/raw/mutation10
.venv/bin/python analysis_tools/analyze_mutation_5_10.py --input-dir results/reproducible_mutations5_10_20260908 --output-dir results/reproducible_mutations5_10_20260908/analysis --historical-dir results
```
