> This document records the initial 2026-09-08 reproducibility audit. Later ESM and operator results are linked from [README.md](README.md). Current paths and historical command compatibility are documented in [docs/REPOSITORY_LAYOUT.md](docs/REPOSITORY_LAYOUT.md).

# Randomness audit and reproducibility controls

Audit baseline: Git `93569d2` (the existing GA before this change).
No ESM implementation or new mutation experiments are part of this work.

| Source | Existing behavior | Control / finding |
| --- | --- | --- |
| Python global `random` | Never seeded by run scripts | `set_seed(seed)` now seeds it at every run's entry. |
| Initialization | Local `random.Random(seed)` draws integer child seeds; WT plus unique single mutants | Original generator and draw order retained. |
| Parent eligibility/selection | WT-or-better filter, stable fitness sort, top fraction with ceil | Deterministic; unchanged. |
| Parent sampling | Generation-local generator samples uniformly and retries identical second parent sequences | Original generator and draw order retained. |
| Crossover | Child-local generator samples a single cut in `[1, length - 1]` | Original explicitly seeded stream retained. |
| Mutation positions | Child-local generator uses `sample` without replacement | Original explicitly seeded stream retained. |
| Amino-acid replacement | Same child-local generator uses `choice`, excluding the current amino acid | Original alphabet order and explicitly seeded stream retained. |
| Unseeded helper calls | `mutate(seed=None)` and `one_point_crossover(seed=None)` constructed entropy-seeded `Random(None)` instances | Now use the seeded Python global generator when seed is omitted; experiment calls still pass their original explicit seeds. |
| Generation seeds | `seed * 1000 + generation + 1`, where generation starts at 0 | Unchanged; actual seeds saved in configuration. |
| NumPy | Token encoding, stacking and output conversion; no random sampling in current GA/oracle path | Seeded via `np.random.seed`; no `default_rng` or separate NumPy generators found. |
| PyTorch model construction | TAPE initializes model parameters randomly before loading checkpoint | Seeded before construction for each task/seed. Missing checkpoint weights now fail instead of leaving random parameters. |
| Model dropout | TAPE has embedding, attention, hidden-layer and prediction-head dropout modules; oracle already used `eval()` | Existing dropout probabilities retained; `eval()` also reasserted at every score call; `no_grad()` retained. |
| PyTorch kernels | No explicit deterministic policy | Strict deterministic algorithms, cuDNN deterministic mode and benchmarking off; cuBLAS deterministic workspace configured before CUDA use. CPU device, float32, batching, thread counts and fitness calculation unchanged. |
| Sets / hash randomization | Sets track membership only; never iterated to construct ordered populations | Hash order cannot affect the GA. `PYTHONHASHSEED` is recorded, not misleadingly assigned after interpreter startup. |
| Ties / elitism / survivors | List-order ties, stable sorts, deterministic max and greedy Hamming-distance survivor selection | Unchanged. |
| Workers / data loading | No DataLoader, shuffle, asynchronous scoring, multiprocessing RNG, or augmentation in experiment path | No additional worker RNGs to seed. Reproducibility check uses sequential fresh processes. |

All six original run scripts retain every original uppercase scientific constant,
including WT sequences, population size 100, generations 10, mutation settings,
selection fractions, crossover flags, seed lists, and diversity survivor count.
Their duplicated execution/persistence code delegates to one runner. Each
independent task/seed loads the same checkpoint after `set_seed`; model reuse no
longer ties a run to earlier work in the process.

`tests/test_population.py` and `check_oracles.py` also seed before their diagnostic
execution, and now have main guards so importing them cannot start a model run.

Each completed run saves configuration, full ordered populations, summaries and
checksums. No values are rounded when writing CSV. Generation 0 is included;
elite/survivor fitness is retained as before. With the diversity preset, rejected
children are remembered by the unchanged GA but are not population members;
the saved population file represents the actual surviving population.

Validation includes replaying the original `ga.py` against the modified GA using
synthetic fitness, checking that explicit-seed populations match; comparing all
preset constants to baseline; checking Python/NumPy/PyTorch repeatability; checking
that existing result directories are refused before model construction; and
checking that scoring reasserts evaluation mode. Synthetic checks do not run any
protein oracle experiment.

Exact reproducibility is scoped to the same source, weights, runtime and hardware.
Cross-version, cross-platform or CPU/GPU bit identity is not guaranteed by
[PyTorch](https://docs.pytorch.org/docs/2.14/notes/randomness.html). The current
oracle remains on CPU; CUDA settings are preventive and CUDA/MPS have not been
tested. Package versions, PyTorch build and thread counts are recorded to expose
environment changes. No new dependency installation or version changes were made.

The Pab1 checkpoint used for the requested check has no missing or unexpected
keys, all modules are in evaluation mode, and the parameter dtype is float32.
Its supervisor-provided WT is preserved; the different WT bundled with the
checkpoint is not substituted.

The requested check and its generation-by-generation comparison are stored under
`reproducibility_tests/pab1_mutation1_seed1_20260908/`. Historical result hashes
captured before execution are in
`reproducibility_tests/historical_results_before.json`.

## Result of the requested check (2026-09-08)

**PASS.** Two independent Pab1 / random mutation 1 / seed 1 processes completed
with the normal population of 100 and 10 generations. For every generation
0–10, all 100 ordered sequences, individual fitness values, maximum fitness and
mean fitness matched exactly. Both `populations.csv` and `summary.csv` are
byte-identical across runs; maximum absolute fitness difference is **0.0**.
Experiment, oracle, runtime configuration and source hashes also match.

The exact command executed was:

```bash
.venv/bin/python -u check_reproducibility.py --output-dir reproducibility_tests/pab1_mutation1_seed1_20260908
```

All five synthetic/unit validation checks passed. SHA-256 verification confirms
all 30 historical result files are unchanged, with no additions or removals in
`results/`; evidence is in
`reproducibility_tests/historical_results_verification.json`.

No remaining stochastic difference was observed on this CPU environment. The
only logged warning is TAPE's existing PyTorch `weight_norm` deprecation; it is
not a nondeterminism warning. Cross-environment limits above still apply.
Execution stopped after the two requested runs. Mutation-3 and full mutation
experiments were not run.

The existing batching behavior is also preserved: WT scored alone is
`0.842862606048584`, while WT scored in the initial population batch is
`0.8428624868392944` (difference about `1.19e-7`). These respective values repeat
exactly in both runs. This is batch-shape-dependent floating-point arithmetic,
not run-to-run randomness; the original single-WT selection threshold and
population batch size have not been changed to eliminate it.
