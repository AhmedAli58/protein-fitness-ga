# Random-mutation analysis

`analyze_random_mutations.py` analyzes saved populations only. It never constructs
an oracle or generates a new GA population. It uses the repository's existing
NumPy and matplotlib installations; no dependency or runtime changes are needed.

The 2026-09-08 batch uses the unchanged reproducible branch at `f2ca6e9`:

```bash
.venv/bin/python -u experiments/run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 1 --output-dir results/reproducible_mutations_20260908/raw/mutation1
.venv/bin/python -u experiments/run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 3 --output-dir results/reproducible_mutations_20260908/raw/mutation3
.venv/bin/python analysis_tools/analyze_random_mutations.py --input-dir results/reproducible_mutations_20260908 --output-dir results/reproducible_mutations_20260908/analysis
```

Output directories must be new. The batch execution manifest preserves the
pre-execution checksums of all historical CSVs and original root Python sources.
Each raw run contains `config.json`, `summary.csv`, `populations.csv`, and a
`completed.json` checksum manifest.

## Definitions

Metrics are calculated **within each seed's actual 100-member population**,
including the elite and generation 0:

- Maximum fitness: maximum of the 100 saved oracle fitness values.
- Population mean fitness: Python sum of the 100 saved values divided by 100,
  preserving the original population order and calculation.
- Novelty: sum of Hamming distances from the configured WT divided by 100.
- Diversity: sum of Hamming distances for all `i < j` divided by
  `100 * 99 / 2 = 4,950`. Self-pairs are excluded. An independent per-position
  residue-count identity verifies every population's pairwise distance total.

Distances count mismatching amino acids; they are **not normalized** by sequence
length. Pab1 and AMIE lengths differ, so raw distances should not be interpreted
as length-adjusted comparisons across proteins. Novelty here measures distance
from WT, not whether a sequence was previously evaluated.

Each task/mutation/generation is aggregated across seeds 1, 2 and 3 using the
arithmetic mean and descriptive SD `sqrt(sum((x - mean)^2) / 3)` (`ddof=0`).
The 300 sequences across seeds are not pooled for diversity or fitness SD.
SDs describe between-seed variation, not uncertainty intervals or significance.

## Outputs

- `per_run_generation_metrics.csv`: 132 task/mutation/seed/generation rows.
- `generation_summary.csv`: 44 generation-wise rows with mean and descriptive SD
  for all four metrics and `n_seeds=3`.
- `final_generation_summary.csv`: four rows for generation 10.
- `novelty_diversity.csv`: the 44-row distance-metric subset.
- `historical_comparison.csv`: all 264 max/mean scalar comparisons, with original
  file paths, historical/new values, signed and absolute deltas, exact numerical
  equality, WT fitness and whether the best sequence matches.
- `historical_differences.csv`: every unequal cell, with no tolerance filter.
- `historical_comparison_by_run.csv`: differing generation indices, first
  difference, maximum absolute difference and final delta for all 24 trajectories.
- `historical_aggregate_comparison.csv`: historical/new seed means and SDs for
  max/mean fitness at all generations (88 rows).
- `initial_selection_boundary_diagnostics.csv`: generation-0 WT threshold,
  batched WT fitness, eligibility and parent count for all 12 runs.
- `fitness_trajectories.{png,pdf}`: new seed means/SDs with historical mean overlays.
- `novelty_diversity.{png,pdf}`: new seed means/SDs for both distance metrics.
- `validation.json`: data-completeness, checksum, configuration and consistency
  checks, the analysis command and analysis source checksum.

Historical mutation 1 is mapped to `results/{task}_reference_seed{seed}.csv`;
mutation 3 is mapped to `results/{task}_mutation3_seed{seed}.csv`. No historical
file is moved or replaced. CSV numbers retain full round-trip precision.

## Historical attribution limits

Historical GA code already used explicit local seeds for genetic operators and
put the oracle in evaluation mode. Missing global seeding alone is therefore
not evidence that a historical trajectory difference came from random mutation
draws or active dropout. Current checkpoints load with no missing weights.

The historical workflow lacked a deterministic execution policy and saved neither
full populations nor environment/checkpoint provenance. Numerical implementation
differences can plausibly change fitness values, eligibility at the exact WT
threshold, or rankings near ties, which can amplify into trajectory differences.
The new run's WT threshold diagnostics provide evidence of this sensitivity,
but cannot recover the unsaved historical WT-in-batch scores or parent pools.
Consequently, the particular historical stochastic/numerical source cannot be
proved from the old summary CSVs alone. No threshold tolerance, rounding, operator,
model, or GA parameter is changed to force historical agreement.
