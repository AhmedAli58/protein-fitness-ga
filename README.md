# Reproducible genetic algorithms for protein fitness

This project compares genetic-algorithm strategies for **Pab1** and **AMIE** using
fixed TAPE fitness oracles. The GA combines WT-or-better parent selection,
one-point crossover, elitism and either Random or ESM-guided mutation.

Random mutation samples distinct positions and replaces each residue uniformly
from the other 19 amino acids. ESM mutation uses the same random position
selection, then sequential masked **top-1** replacement with
`facebook/esm2_t30_150M_UR50D` on CPU, excluding the current residue.

## Completed comparisons

- **Mutation strategy:** Random vs ESM, mutation counts **1, 5 and 10**.
- **Crossover:** ON vs OFF, at mutation 1 and selection 50%.
- **Selection:** 50% vs 20% of WT-or-better candidates, at mutation 1 with crossover ON.

Runs use population 100, generations 0–10, one elite, seeds 1/2/3, and the same
WT sequences and oracle checkpoints. Novelty is mean Hamming distance from WT;
diversity is mean pairwise Hamming distance over the 4,950 non-self population
pairs. Seed summaries report mean ± descriptive SD (`ddof=0`).

**Main result:** ESM improved average final maximum and population-mean fitness
across all six matched protein × mutation-count settings. Mutation 1 + crossover
ON + selection 20% was the best tested configuration by average final maximum
for both proteins and both strategies. These are descriptive results from only
three seeds, using oracle-predicted fitness rather than experimentally measured
biological fitness; they do not establish statistical significance or biological
improvement.

## Approved results

- [Compact final results](results/final_audit_20260909/FINAL_RESULTS_SUMMARY.md)
- [Final reproducibility and results audit](results/final_audit_20260909/FINAL_AUDIT_REPORT.md)
- [Exact approved sources and hashes](results/final_audit_20260909/recommended_sources.json)
- [Random vs ESM figures and tables](results/final_audit_20260909/approved/esm/)
- [Crossover and selection figures and tables](results/final_audit_20260909/approved/operators/)

The dated bundles retain full populations, configurations, manifests and ESM
mutation logs. Supplementary reproducible Random mutation-3 results are also
preserved. Historical `results/*.csv` and archived plots are excluded from final
comparisons. Use the approved-source manifest when preparing reports.

## Reproducibility and use

Every run seeds Python, NumPy and PyTorch before model construction or population
initialization. Oracles stay in evaluation mode and deterministic PyTorch settings
are enabled. Configurations record seeds, environment details, checkpoint hashes
and source provenance. Exact repeatability is scoped to the recorded software,
hardware and weights; cross-platform bit identity is not guaranteed.

Use the validated project `.venv`, oracle checkpoints under `objectives/oracles/`,
and the locally cached ESM checkpoint. Environment/checkpoint records are in
[esm_validation/](esm_validation/) and each run's `config.json`. The
[recorded ESM setup](esm_validation/esm2_150m_20260908/COMMANDS.md) documents the
installation used. A new machine must recreate that environment and obtain the
recorded weights. The oracle download helper is
[inputs/download_oracles.sh](inputs/download_oracles.sh).

From the repository root, run lightweight tests and read-only saved-result checks:

```sh
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B analysis_tools/final_results_audit.py --check-only
```

To reproduce experiments, choose **new output directories**. The following
commands run scientific experiments, separately from the checks above:

```sh
# Random mutation 1; repeat with count 5 or 10 and a new output directory.
.venv/bin/python -B experiments/run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 1 --output-dir results/local/random_m1

# All 18 CPU ESM runs: both proteins, mutation 1/5/10, seeds 1/2/3.
.venv/bin/python -B experiments/esm_experiments.py --output-dir results/local/esm

# Crossover OFF and selection 20% batches with checked matched references.
.venv/bin/python -B experiments/operator_experiments.py --output-dir results/local/operators
```

Existing directories are refused. To rebuild final figures from saved data
without running the GA, use `analysis_tools/final_results_audit.py` with
`--output-dir results/local/rebuilt_audit` instead of `--check-only`.

## Repository structure

```text
ga.py, oracle.py, esm_mutation.py     Core implementations
experiment.py, reproducibility.py    Shared execution and reproducibility
experiments/                        Active experiment entry points
tests/                              Lightweight tests and guarded diagnostics
analysis_tools/                     Saved-data metrics, figures and final audit
validation_tools/                   Explicit model/operator validation tools
inputs/                             Verified WT FASTA and oracle setup material
results/                            Preserved scientific bundles and final audit
reproducibility_tests/, esm_validation/  Saved validation evidence
docs/legacy/                        Historical scripts and figures
```

See [path compatibility and the FASTA correction](docs/REPOSITORY_LAYOUT.md),
[legacy provenance](docs/legacy/README.md), and the
[initial randomness audit](REPRODUCIBILITY.md). Saved historical commands retain
their original paths; current experiment commands use `experiments/`.
