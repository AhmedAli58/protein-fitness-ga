# ESM-2 installation and inference validation

Validated 2026-09-08 on the existing `fix/ga-reproducibility` branch. No GA runs or mutation operator were implemented. All 206 protected GA source/result files and all pre-existing package versions are unchanged.

## Installation

`facebook/esm2_t30_150M_UR50D`, revision `a695f6045e2e32885fa60af20c13cb35398ce30c`, is cached in the project `.cache/huggingface/hub`. Only the safetensors weights and four configuration/tokenizer files were downloaded; no alternate checkpoint formats. The weights occupy 595,257,706 bytes. The loaded masked-language model has 148,140,154 parameters.

Installed into `.venv`: `PyYAML==6.0.3`, `hf-xet==1.6.0`, `huggingface_hub==0.36.2`, `regex==2026.9.3`, `safetensors==0.8.0`, `tokenizers==0.22.2`, `transformers==4.57.6`. Existing Torch 2.13.0, NumPy 2.5.2 and TAPE-proteins 0.5 were retained. `pip check` passed. Requirements, install plan/report, environment snapshots, file hashes and checkpoint hashes are stored alongside this report.

## Validation method

Apple M3 MacBook Air, 8 CPU cores, 8 GPU cores, 16 GiB unified memory, macOS 26.6.2. Python 3.12.12, CPU threads 4 and interop threads 8.

Fixed positions are 1-based within the repository WT inputs: Pab1 75 residues, AMIE 341 residues. Every input is the full unchanged WT with exactly one residue masked. No sequence is mutated for a subsequent input. Each device was tested twice in fresh Python processes with seed 1, float32, eager attention, `eval()`, `inference_mode()` and strict deterministic algorithms. MPS CPU fallback was disabled. No missing, unexpected or mismatched checkpoint keys were accepted.

The existing shared `set_seed(1)` seeds Python, NumPy and Torch (including MPS). `PYTHONHASHSEED=1` is set before each process starts. Ordinary dropout is inactive; the checkpoint’s `token_dropout=True` mask-rescaling behavior is preserved. CPU and MPS use identical CPU float32 softmax postprocessing.

Replacement probabilities below are conditional probabilities over the 19 canonical amino acids excluding the original residue. They are not renormalized over only the top three. Raw probabilities from the full 33-token vocabulary are also saved in `inference/predictions.csv` and the raw JSON files.

## CPU predictions

| Protein | Position | Original | Top 1 | Top 2 | Top 3 |
|---|---:|:---:|---|---|---|
| Pab1 | 10 | P | K (22.9996%) | Y (15.9605%) | F (15.6886%) |
| Pab1 | 40 | S | P (41.5863%) | C (25.5943%) | T (5.6904%) |
| Pab1 | 65 | L | E (25.2610%) | K (21.6309%) | D (7.9844%) |
| AMIE | 30 | E | D (22.5998%) | G (17.0647%) | Q (13.2236%) |
| AMIE | 170 | N | R (15.2968%) | L (8.1989%) | H (7.5025%) |
| AMIE | 300 | C | D (14.0039%) | N (11.6515%) | L (7.5184%) |

## Reproducibility and device comparison

Both CPU processes produced exactly equal masked-position logits (all 33 vocabulary entries), all 19 replacement probabilities, and top-three outputs at every tested position. Both MPS processes also matched exactly. Three timed repetitions per position matched exactly within every process.

CPU and MPS top-three rankings agreed at all six positions. Their numeric values were not bitwise equal across devices:

| Protein | Position | Largest absolute logit difference | Largest absolute replacement-probability difference |
|---|---:|---:|---:|
| Pab1 | 10 | 1.33514404e-05 | 1.22189522e-06 |
| Pab1 | 40 | 7.62939453e-06 | 3.57627869e-07 |
| Pab1 | 65 | 1.43051147e-05 | 6.55651093e-07 |
| AMIE | 30 | 1.33514404e-05 | 6.2584877e-07 |
| AMIE | 170 | 1.52587891e-05 | 1.63912773e-07 |
| AMIE | 300 | 4.76837158e-06 | 8.94069672e-08 |

These small, repeatable cross-device differences are consistent with float32 backend arithmetic differences; no individual kernel was isolated as their source. No nondeterminism was observed in these fixed tests. This does not establish identical rankings for every possible sequence/position, nor reproducibility across package, hardware or backend changes. GA execution remains on its existing CPU configuration.

## Timing

Median forward latency over 18 timed calls per protein/device (3 fixed positions × 3 repetitions × 2 independent processes). Batch size 1, one warmup per protein length/process, MPS synchronized around every timed call. Excludes model loading, tokenization, transfers for postprocessing and output serialization. These are small inference benchmarks, not end-to-end GA runtime measurements.

| Protein | CPU ms | MPS ms | CPU / MPS latency |
|---|---:|---:|---:|
| Pab1 | 55.54 | 29.28 | 1.90× |
| AMIE | 200.26 | 160.66 | 1.25× |

MPS was faster for these inputs, but no experiment device was switched.

## Files

- `../../validation_tools/validate_esm2.py`: standalone fixed-input validation, four sequential fresh processes, raw predictions and exact comparisons; imports WT constants and shared seeding without invoking GA execution.
- `checkpoint.json`: checkpoint identity, local snapshot path, sizes and SHA-256 hashes.
- `inference/{cpu,mps}_{1,2}.json` and `.txt`: full configuration, WTs, logits, probabilities, per-call timing and logs.
- `inference/predictions.csv`: all top-three predictions for both devices and repeats.
- `inference/comparison.json`: exact repeatability and cross-device comparisons, timing.
- `requirements-esm-validation.txt`, `constraints-existing.txt`, `install-plan.json`, `install-report.json`: package installation record.
- `environment_before.json`, `verification.json`, `hardware.json`: preservation and environment checks.
- `COMMANDS.md`: installation, pinned caching and offline validation commands.

Stopped after installation and inference validation. No GA experiment or full ESM mutation operator was run or added.
