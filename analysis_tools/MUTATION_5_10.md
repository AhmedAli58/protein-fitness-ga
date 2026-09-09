# Reproducible random mutation 5/10 baseline

The existing experiment CLI accepts mutation counts 1, 3, 5 and 10. Counts 5/10
use the same `experiment.run_experiment` body and `ga.py` operators as counts 1/3.
The only pipeline edit for this batch is the CLI choice list in commit `f967cc2`.

Commands used, from the repository root:

```bash
.venv/bin/python -u experiments/run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 5 --output-dir results/reproducible_mutations5_10_20260908/raw/mutation5
.venv/bin/python -u experiments/run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 10 --output-dir results/reproducible_mutations5_10_20260908/raw/mutation10
.venv/bin/python analysis_tools/analyze_mutation_5_10.py --input-dir results/reproducible_mutations5_10_20260908 --output-dir results/reproducible_mutations5_10_20260908/analysis --historical-dir results
```

Output directories must be new. Despite its original filename, `experiments/run_mutation3.py`
accepts the mutation count explicitly and supplies the unchanged Pab1/AMIE WTs
and other experiment constants to the shared runner.

Fixed settings: population 100, generations 0–10, top 50% of WT-or-better
candidates (ceil), one-point crossover enabled, one elite, zero medium survivors,
same WT sequences/checkpoints/random mutation operator, same CPU scoring and
deterministic settings. Generation 0 remains WT plus 99 unique single mutants.
The requested count applies to reproduction in generations 1–10.

## Files

Each raw run has `config.json`, `populations.csv`, `summary.csv`, `completed.json`
and the analysis-derived `metrics.csv`. The latter contains generation, seed,
maximum fitness, mean fitness, novelty and diversity for all 11 generations.
It is checksummed in the future baseline registry. The original completion
manifest continues to checksum the raw configuration, population and summary.

The `analysis/` directory contains:

- `REPORT.md`: results, validation, historical comparison status and commands.
- `per_run_generation_metrics.csv`: 132 run/generation rows.
- `generation_summary.csv`: 44 protein/mutation/generation rows, mean and SD.
- `final_generation_summary.csv`: four generation-10 rows.
- `novelty_diversity.csv`: all 44 aggregated distance-metric rows.
- `historical_comparison.csv`: 264 potential historical max/mean comparisons.
- `historical_comparison_status.csv`: availability and status for the 12 runs.
- `future_random_baseline.json`: designated future random baseline paths and
  checksums for all 12 runs, including the per-run metrics files.
- `validation.json`: source, checksum, configuration and analysis validation.
- Pab1/AMIE trajectory figures in PNG and PDF.

Novelty is mean Hamming distance to WT across all 100 members. Diversity is the
mean Hamming distance over 4,950 unordered non-self pairs, independently verified
with per-position residue counts. Distances are raw residue counts. Metrics are
calculated per seed, then summarized with mean and descriptive SD (`ddof=0`).

All configurations, oracle/runtime metadata and initial populations are checked
against the corresponding prior reproducible mutation-1 runs. Every previously
existing result/artifact file is protected by a pre-execution SHA-256 manifest.

## Historical availability

No historical mutation-5/10 outputs were found in the current repository or its
available Git history at the start of this batch. The expected naming convention
is `{task}_mutation{5|10}_seed{1|2|3}.csv`, inside `--historical-dir`.

When a file is absent, comparisons are explicitly marked
`historical_file_missing`; historical values, equality and deltas remain blank.
Absence is never treated as a zero difference or successful historical match.
Mutation-1/3 historical files are not substituted for missing 5/10 files.

If the historical files later become available inside this repository, analysis
can run again in a new output directory with `--historical-dir` pointing to them.
This reads existing raw runs and does not launch experiments. Existing per-run
metrics are verified rather than rewritten.

These new reproducible runs are the designated future random baselines regardless
of historical availability. This batch does not implement or run ESM.
