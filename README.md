# Reproducible genetic algorithms for protein fitness

This project asks how mutation strategy, crossover, and parent selection affect a
**genetic algorithm (GA)** searching for protein sequences with higher predicted
fitness. It compares **Pab1**, a poly(A)-binding protein involved in RNA regulation,
and **AMIE (AmiE)**, an aliphatic amidase enzyme that breaks down amides. These are
two distinct protein fitness tasks, allowing the same search strategies to be
compared in different sequence spaces. Background: [Pab1](https://www.uniprot.org/uniprot/P04147)
and [AmiE](https://www.ncbi.nlm.nih.gov/protein/P11436).

**WT** means wild type: the reference sequence supplied for each experiment.
This repository uses the **provided experimental WT constructs**: 75 residues
for Pab1 and 341 for AMIE, not necessarily full canonical proteins. The exact
[WT FASTA](inputs/wildtype_sequences.fasta) matches the runner constants and all
72 saved run configurations. Use these sequences for reproduction; the Pab1
sequence bundled with the oracle differs from the provided experimental WT.

A **fitness oracle** is a fixed prediction model that scores a sequence. Here it
is a pretrained TAPE model fine-tuned for each task. Fitness is its raw predicted
output; higher is better within that task. Scores should **not be compared
directly between Pab1 and AMIE**, and predicted gains are not measured biological
gains. **ESM** (Evolutionary Scale Modeling) is a protein language model used to
suggest mutations; TAPE remains the fitness scorer for both mutation strategies.

Random mutation samples distinct positions and replaces each residue uniformly
from the other 19 amino acids. ESM mutation uses the same random position
selection, then sequential masked **top-1** replacement with
`facebook/esm2_t30_150M_UR50D` on CPU, excluding the current residue.

## How the GA works

1. **Generation 0:** initialize 100 sequences: the experimental WT and 99 unique
   single-residue mutants, using the run seed. Initialization is the same for
   Random and ESM runs, even when subsequent mutation counts are 5 or 10.
2. **Scoring and WT threshold:** score the population with the fixed oracle;
   candidates with fitness at least the WT score are eligible to become parents.
3. **Parent selection:** sort eligible candidates by descending fitness and keep
   the top 50% (or 20% in the selection comparison), rounding up and keeping at
   least one. Sample parents uniformly from this selected set.
4. **Elitism and crossover:** carry the best individual unchanged into the next
   generation. When crossover is ON and more than one parent exists, combine two
   distinct parents at one uniformly sampled internal cut; otherwise copy one.
5. **Mutation and duplicate rejection:** apply Random or ESM mutation to the
   proposed child. Reject sequences previously evaluated in that run and duplicate
   children within the generation. Continue until 99 new children are accepted.
6. **Score children and advance:** score the children and combine them with the
   elite to form the next 100-member population. Repeat for ten generation
   updates, saving generations 0–10, full populations, fitness summaries,
   configuration, seed, provenance, and ESM mutation logs where applicable.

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

### Fresh-clone setup — no model weights required

Use **Python 3.12.12**, Git, and a terminal with a POSIX shell (macOS/Linux;
Windows users can use WSL). The pinned software environment was validated on
macOS ARM64; other operating systems and hardware have not been validated for
bit-identical results. Install Python 3.12.12 first and ensure `python3.12` is on
your PATH. All commands below run from the repository root.

Use a full Git clone: tests and provenance verification read historical commits.
A source ZIP or a shallow clone missing those commits is insufficient.

```sh
git clone https://github.com/AhmedAli58/protein-fitness-ga.git
cd protein-fitness-ga
python3.12 --version  # expected: Python 3.12.12
python3.12 -m venv .venv
.venv/bin/python -B -m pip install -r requirements.txt
.venv/bin/python -B -m pip check
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B analysis_tools/final_results_audit.py --saved-data-only
```

[requirements.txt](requirements.txt) pins the validated environment, including
NumPy, PyTorch, TAPE (`tape-proteins`), Transformers, Hugging Face Hub, matplotlib,
and their dependencies. Installing PyTorch downloads software, **not pretrained
model weights**. Lightweight tests use synthetic fitness, mocks, and saved files;
neither tests nor `--saved-data-only` require oracle/ESM checkpoints or run GA
experiments. Use normal Python execution: verification refuses `-O`/`PYTHONOPTIMIZE`
because the audit uses assertions.

### Choose the verification scope

| Command | Requires model files? | What it checks |
|---|---|---|
| `.venv/bin/python -B -m unittest discover -s tests -v` | No | Synthetic operator/reproducibility tests, paths, imports, and verification safeguards. |
| `.venv/bin/python -B analysis_tools/final_results_audit.py --saved-data-only` | No | Saved configs, hashes, full populations, ESM event logs, approved figures/tables, comparison matching, and Git provenance. |
| `.venv/bin/python -B analysis_tools/final_results_audit.py --check-only` | Yes: both TAPE oracles and ESM | All saved-data checks **plus** SHA-256 verification of the local checkpoint files. |

Both audit modes are read-only and block GA/model execution. A successful
model-free verification ends with `status: PASS`,
`verification_scope: saved_data_only`, `model_files_verified: false`, 72 physical
runs, 66 canonical runs, 79,200 population rows, 107,698 mutation events, 28 tables,
58 approved artifacts, zero files written, and zero model inferences. It verifies
the **recorded** model identity, not the presence or integrity of local weights.
The strict mode reports `verification_scope: full_audit_with_model_files` and
`model_files_verified: true`; missing or changed weights remain errors.

To inspect entry points and imports without running experiments:

```sh
.venv/bin/python -B -c 'import ga, oracle, esm_mutation, experiment, reproducibility; import experiments.run_mutation3, experiments.esm_experiments, experiments.operator_experiments; import analysis_tools.analyze_mutation_5_10'
.venv/bin/python -B experiments/run_mutation3.py --help
.venv/bin/python -B experiments/esm_experiments.py --help
.venv/bin/python -B experiments/operator_experiments.py --help
.venv/bin/python -B analysis_tools/analyze_mutation_5_10.py --help
.venv/bin/python -B -m analysis_tools.analyze_mutation_5_10 --help
.venv/bin/python -B validation_tools/verify_model_files.py --help
bash inputs/setup_oracles.sh --help
```

Root `check_reproducibility.py` launches two real GA runs. It is **not** the
lightweight saved-data check.

### Optional model setup for CPU experiments

Skip this section if you only want to inspect and verify the approved results.
**These are large downloads.** Keep all weights in the ignored locations below;
do not add them to Git. Run the saved-data verification first to verify the
tracked manifests used as the source of checkpoint hashes.

**TAPE oracles.** Install `curl` if it is unavailable. The
[Zenodo oracle archive](https://zenodo.org/records/20025380) is
2,985,642,272 bytes (about 2.99 GB). The setup helper verifies the archive checksum,
extracts only Pab1 and AMIE, verifies each extracted file against the saved
SHA-256 records, and removes its temporary archive. Allow at least 4 GB free
space during installation. Each task's weight file is 369,505,703 bytes; the two
installed oracles together occupy about 739 MB.

```sh
bash inputs/setup_oracles.sh
.venv/bin/python -B validation_tools/verify_model_files.py --oracles
```

The helper refuses to overwrite an existing `objectives/oracles` directory. If
you already obtained the weights, run the verification command directly. It
must report `PASS` with four model files verified. Expected layout:

```text
objectives/oracles/
  Pab1/
    config.json
    pytorch_model.bin
  AMIE/
    config.json
    pytorch_model.bin
```

**ESM-2.** Download only the pinned CPU experiment checkpoint:
`facebook/esm2_t30_150M_UR50D`, revision
`a695f6045e2e32885fa60af20c13cb35398ce30c`. The safetensors file is
595,257,706 bytes (about 595 MB); the four configuration/tokenizer files are
small. Use the repository-local cache, not another machine's cache path:

```sh
HF_HOME="$PWD/.cache/huggingface" HF_HUB_DISABLE_TELEMETRY=1 \
.venv/bin/python -B - <<'PYMODEL'
from huggingface_hub import snapshot_download
snapshot_download(
    'facebook/esm2_t30_150M_UR50D',
    revision='a695f6045e2e32885fa60af20c13cb35398ce30c',
    allow_patterns=[
        'config.json', 'model.safetensors', 'tokenizer_config.json',
        'special_tokens_map.json', 'vocab.txt',
    ],
)
PYMODEL
.venv/bin/python -B validation_tools/verify_model_files.py --esm
.venv/bin/python -B analysis_tools/final_results_audit.py --check-only
```

ESM verification must report `PASS` with five model files verified. The exact
snapshot directory is
`.cache/huggingface/hub/models--facebook--esm2_t30_150M_UR50D/snapshots/a695f6045e2e32885fa60af20c13cb35398ce30c/`.
The [checkpoint manifest](esm_validation/esm2_150m_20260908/checkpoint.json)
records the expected filenames, byte sizes, and SHA-256 hashes. Model verification
only reads and hashes files; it does not load a model or perform inference.

Experiments use **CPU**, including ESM. No Apple MPS device is required. The
[archived validation commands](esm_validation/esm2_150m_20260908/COMMANDS.md),
`inputs/download_oracles.sh`, and `inputs/oracle_usecase.docx` preserve historical
setup evidence; use the fresh instructions above. The archived validation driver
runs CPU **and Apple MPS** inference and is optional, not a setup requirement.
On a supported Apple machine, repeat that validation only with a new output path:

```sh
.venv/bin/python -B validation_tools/validate_esm2.py \
  --checkpoint esm_validation/esm2_150m_20260908/checkpoint.json \
  --output results/local/esm_cpu_mps_validation
```

### Reproducing experiments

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
without running the GA, use the following command **after installing both sets
of model files**. Rebuilding performs the strict checkpoint verification but no
inference:

```sh
.venv/bin/python -B analysis_tools/final_results_audit.py --output-dir results/local/rebuilt_audit
```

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
