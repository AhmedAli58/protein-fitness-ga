# protein-fitness-ga
Genetic algorithm for protein fitness optimization

All six experiment scripts use `experiment.run_experiment`, which calls
`reproducibility.set_seed(seed)` before constructing the oracle or population.
The original experiment constants and explicit GA seed schedule are preserved.
Use the existing `.venv/bin/python` and local `objectives/oracles` checkpoints.

Every invocation now requires a **new** `--output-dir` inside this repository.
Existing directories are refused. Historical `results/*.csv` remain untouched.
Each task/seed gets its own directory containing:

- `config.json`: seed, complete GA settings and WT sequence, generation seeds,
  oracle configuration/checksums, tokenizer, batch size, device/dtype, package
  versions, threading/determinism settings, command, Git revision and source hashes.
- `summary.csv`: unrounded best/mean fitness, best sequence and WT fitness for
  generations 0 through 10.
- `populations.csv`: all 100 sequences and fitness values per generation,
  including generation 0, with ordered individual indices and seed (1,100 rows).
- `completed.json`: completion marker and checksums. An interrupted run retains
  completed generations but has no completion marker; retry in a new directory.

Run the narrowly scoped reproducibility check (two fresh processes, only
Pab1 / mutation 1 / seed 1 / population 100 / 10 generations):

```bash
.venv/bin/python check_reproducibility.py --output-dir reproducibility_tests/pab1_mutation1_seed1_repeat
```

It compares ordered sequences, individual fitness, maximum and mean fitness at
every generation without a tolerance, checks matching configurations/source,
recomputes summaries from saved populations, and writes `comparison.json`.
Use another new directory name for any later check.

Commands for **later** mutation 1/3 reruns, both existing tasks and seeds 1/2/3:

```bash
.venv/bin/python run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 1 --output-dir results/reproducible_mutation1
.venv/bin/python run_mutation3.py --tasks Pab1 AMIE --seeds 1 2 3 --mutation-count 3 --output-dir results/reproducible_mutation3
```

`--mutation-count` selects the requested mutation experiment; all other preset
constants stay as defined in the original scripts. Restrict `--tasks` to `Pab1`
for Pab1-only reruns. Existing plot scripts still read historical CSV paths;
new runs are stored in the directory structure described above.

Fast validation without real model experiments:

```bash
.venv/bin/python -m unittest test_reproducibility -v
```

See [the randomness audit](REPRODUCIBILITY.md) for scope and remaining limits.

Random mutation counts 5 and 10 use the same reproducible runner. The designated
future random baselines are recorded in
[the 5/10 baseline registry](results/reproducible_mutations5_10_20260908/analysis/future_random_baseline.json).
See [the batch report](results/reproducible_mutations5_10_20260908/analysis/REPORT.md)
and [5/10 commands and methods](analysis_tools/MUTATION_5_10.md). Historical 5/10
files were not present in this repository when the batch started; comparison
availability is reported explicitly. ESM has not been implemented or run.
