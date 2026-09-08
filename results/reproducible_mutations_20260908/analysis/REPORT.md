# Reproducible random-mutation experiments — 2026-09-08

All 12 requested runs completed: Pab1 and AMIE, mutation 1 and 3, seeds 1–3. Every run retains all 100 population members for generations 0–10 (13,200 records total). GA code and parameters were unchanged from the reproducible branch at `f2ca6e9`. No ESM was run.

## Final generation (10)

Values are the mean ± descriptive SD across three seeds (`ddof=0`). Fitness is in raw oracle units; Hamming distances count residues.

| Protein | Mutation count | Maximum fitness | Population mean fitness | Novelty | Diversity |
| --- | ---: | ---: | ---: | ---: | ---: |
| AMIE | 1 | 0.250816 ± 0.004077 | -0.151193 ± 0.080645 | 10.633333 ± 1.037893 | 13.893603 ± 1.529389 |
| AMIE | 3 | 0.241205 ± 0.003853 | -0.875141 ± 0.096110 | 19.210000 ± 5.325041 | 13.369966 ± 1.321276 |
| Pab1 | 1 | 1.271734 ± 0.084090 | 0.805327 ± 0.032422 | 8.810000 ± 0.657622 | 11.311582 ± 1.133576 |
| Pab1 | 3 | 1.271315 ± 0.336009 | 0.544032 ± 0.030895 | 15.653333 ± 1.315582 | 16.916498 ± 2.535095 |

These are descriptive comparisons from three runs per setting, not significance tests.

- Pab1, mutation 3 minus mutation 1 at generation 10: max fitness -0.000419, mean fitness -0.261295, novelty +6.843333, diversity +5.604916.
- AMIE, mutation 3 minus mutation 1 at generation 10: max fitness -0.009611, mean fitness -0.723948, novelty +8.576667, diversity -0.523636.

![Fitness trajectories](fitness_trajectories.png)

![Novelty and diversity](novelty_diversity.png)

## Historical comparison

248 of 264 max/mean fitness cells differ exactly. No tolerance, rounding or filtering is used to declare equality. All 30 original historical CSVs remain byte-for-byte unchanged.

The following table gives every differing generation for each trajectory. Deltas are reproducible minus historical; the complete old/new scalar values are in [historical_differences.csv](historical_differences.csv).

| Protein | Mutation | Seed | Metric | Differing generations | Maximum absolute delta | Generation-10 delta |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| AMIE | 1 | 1 | max_fitness | 0;2;3;4;5;6;8;9;10 | 1.7881393432617188e-07 | -7.4505805969238281e-08 |
| AMIE | 1 | 1 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 8.4191560743851479e-08 | 5.8636069305562089e-08 |
| AMIE | 1 | 2 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 1.6391277313232422e-07 | -2.9802322387695312e-08 |
| AMIE | 1 | 2 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 1.039542257830206e-07 | 2.0638108250148335e-08 |
| AMIE | 1 | 3 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 2.2351741790771484e-07 | -1.1920928955078125e-07 |
| AMIE | 1 | 3 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 1.3507902621445744e-07 | -3.0435621738156282e-08 |
| AMIE | 3 | 1 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 1.0430812835693359e-07 | -4.4703483581542969e-08 |
| AMIE | 3 | 1 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 2.0228326313986855e-07 | 5.908310407587436e-08 |
| AMIE | 3 | 2 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 1.9371509552001953e-07 | 5.9604644775390625e-08 |
| AMIE | 3 | 2 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 2.3726373910015752e-07 | 2.3726373910015752e-07 |
| AMIE | 3 | 3 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 2.0861625671386719e-07 | 5.9604644775390625e-08 |
| AMIE | 3 | 3 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 2.9588118199974645e-07 | -2.5723129404298106e-08 |
| Pab1 | 1 | 1 | max_fitness | 0;1;4;5 | 2.384185791015625e-07 | 0 |
| Pab1 | 1 | 1 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 2.112239594342924e-08 | 1.7061829504783077e-08 |
| Pab1 | 1 | 2 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 0.16101789474487305 | 0.14883148670196533 |
| Pab1 | 1 | 2 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 0.071923100315034461 | -0.024322377853095545 |
| Pab1 | 1 | 3 | max_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 0.37420356273651123 | -0.37420356273651123 |
| Pab1 | 1 | 3 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 0.18818826042115688 | -0.13815054997801779 |
| Pab1 | 3 | 1 | max_fitness | 0;1;2;3;4;5;6;7;8 | 1.1920928955078125e-07 | 0 |
| Pab1 | 3 | 1 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 1.7695128917694092e-08 | 1.6093254062710116e-08 |
| Pab1 | 3 | 2 | max_fitness | 0;1;2;3;4;5;6;7 | 1.1920928955078125e-07 | 0 |
| Pab1 | 3 | 2 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 0.025990546345710741 | 1.862645149230957e-08 |
| Pab1 | 3 | 3 | max_fitness | 0;1;2;3;6;7;8;9;10 | 1.7881393432617188e-07 | -1.1920928955078125e-07 |
| Pab1 | 3 | 3 | mean_fitness | 0;1;2;3;4;5;6;7;8;9;10 | 0.0045611810870468394 | 1.0058283095304432e-09 |

Best-sequence trajectory differences (independent of small score differences):

- AMIE, mutation 1, seed 1: generations none.
- AMIE, mutation 1, seed 2: generations none.
- AMIE, mutation 1, seed 3: generations none.
- AMIE, mutation 3, seed 1: generations none.
- AMIE, mutation 3, seed 2: generations none.
- AMIE, mutation 3, seed 3: generations none.
- Pab1, mutation 1, seed 1: generations none.
- Pab1, mutation 1, seed 2: generations 1;2;3;4;5;6;7;8;9;10.
- Pab1, mutation 1, seed 3: generations 1;2;3;4;5;6;7;8;9;10.
- Pab1, mutation 3, seed 1: generations none.
- Pab1, mutation 3, seed 2: generations none.
- Pab1, mutation 3, seed 3: generations none.

### Can the old nondeterministic implementation explain the differences?

It provides a plausible numerical explanation, but not a proven attribution. The old GA already explicitly seeded initialization, parent sampling, crossover and mutation, and used `eval()` for the oracle. Missing global seeds alone do not establish that random genetic operations or dropout caused these differences. The currently used checkpoints have no missing weights; their random construction is overwritten by loaded parameters.

The old workflow lacked strict deterministic settings and saved no full populations, runtime versions, thread configuration or checkpoint hashes. Changes in numerical kernels or environment can produce small fitness differences. Exact WT eligibility and rank-based selection can then amplify small score differences into different parent pools and trajectories. The historical summaries alone cannot distinguish these causes from an unrecorded historical configuration or code difference.

A concrete sensitivity is present in the new Pab1 generation 0: the WT-in-population score is `0.8428624868392944`, versus a standalone WT threshold of `0.842862606048584` (difference `-1.1920928955078125e-7`). WT is therefore ineligible under the unchanged comparison. Seeds 2 and 3 have six eligible candidates, selecting three parents; if the WT's historical batched score had crossed the threshold, seven candidates would select four parents. Seed 1 has seven eligible candidates, so adding WT would retain four parents. This is consistent with a possible early divergence mechanism, but the historical WT-in-batch scores were not saved, so it is not verified. See [the boundary diagnostics](initial_selection_boundary_diagnostics.csv). No eligibility tolerance or fitness adjustment was introduced.

## Methods and validation

- Fixed configuration: population 100; generations 0–10; top 50% of WT-or-better candidates using ceil; one-point crossover on; one elite; zero medium survivors. The original WT sequences, local checkpoints, single-mutant initialization, mutation operator, generation seed schedule, CPU/float32 scoring and batch size 32 are unchanged.
- Novelty: mean raw Hamming distance to configured WT over 100 population members.
- Diversity: mean raw Hamming distance over all 4,950 unordered distinct-member pairs. An independent residue-count calculation verifies every pairwise distance sum.
- Seed aggregation: arithmetic mean and descriptive SD with `ddof=0` for each metric within each protein/mutation/generation. Populations are not pooled across seeds. Distances are not normalized for protein length.
- All run completion checksums, configuration settings, checkpoint hashes, sequence lengths, population sizes, generation indices, finite scores and recomputed fitness summaries passed. Initial populations and fitness match between mutation 1 and 3 for each protein/seed.
- The new Pab1 mutation-1 seed-1 summary and full population CSVs are byte-identical to the earlier two-run reproducibility check. No extra experiments were needed for analysis.
- Historical full populations were never saved, so historical novelty/diversity and full-population sequence differences cannot be calculated. New novelty/diversity is fully recoverable.
- Exact reproducibility remains scoped to this source, checkpoints, hardware and software. No run-to-run nondeterminism was observed in the prior check or its seed-1 replay here. The other 11 configurations were each run once as requested.

## Files and commands

- [Raw runs](../raw/), each with configuration, summary, population and completion files.
- [Generation-wise summary](generation_summary.csv) and [per-seed metrics](per_run_generation_metrics.csv).
- [Final-generation CSV](final_generation_summary.csv) and [novelty/diversity CSV](novelty_diversity.csv).
- [All historical comparisons](historical_comparison.csv), [per-run comparison summary](historical_comparison_by_run.csv), and [historical/new seed aggregates](historical_aggregate_comparison.csv).
- [Validation](validation.json) and [execution manifest](../execution_manifest.json).
- Plots are also available as PDF: [fitness](fitness_trajectories.pdf), [novelty/diversity](novelty_diversity.pdf).

Commands executed from the repository root (existing output directories cannot be reused):

```bash
.venv/bin/python -u run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 1 --output-dir results/reproducible_mutations_20260908/raw/mutation1
.venv/bin/python -u run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 3 --output-dir results/reproducible_mutations_20260908/raw/mutation3
.venv/bin/python analysis_tools/analyze_random_mutations.py --input-dir results/reproducible_mutations_20260908 --output-dir results/reproducible_mutations_20260908/analysis
```
