# Submission-readiness audit

**READY TO SUBMIT**

Audit updated **2026-09-17** after fixing R1–R5 and completing a second fresh-clone simulation. This verdict applies to implementation commit **`cc651856bc1cafa1da14b92b75a237868c5ca302`** on local branch **`fix/submission-readiness`**, plus this audit document. The original audited `main` was `52ed741f6450591a484d495690045f5156d2de65`. No push, tag, or merge into `main` was performed; GitHub will receive these changes only when publication is authorized.

All five readiness issues are resolved within the requested scope. No GA algorithms, scientific parameters, approved results, historical records, or recorded hashes were changed. No scientific GA experiment, model inference, or large model download was performed.

## R1–R5 resolution

| Issue | Result | Implemented change |
|---|---|---|
| R1: incomplete environment setup | **PASS** | Root [requirements.txt](requirements.txt) contains all 45 validated package pins. README documents Python 3.12.12 and copy-paste clone, venv, install, dependency-check, test, and verification commands. |
| R2: lightweight audit required weights | **PASS** | `analysis_tools/final_results_audit.py --saved-data-only` verifies saved results without opening model files. Existing `--check-only` remains the strict mode requiring local checkpoints. Output identifies the verification scope explicitly. |
| R3: missing protein context and workflow | **PASS** | README defines Pab1, AMIE, WT, GA, ESM, and fitness oracle; identifies the supplied experimental constructs; explains the complete generation loop and within-task interpretation of predicted fitness. |
| R4: incomplete model setup | **PASS** | README provides the new verified oracle setup command, expected folders, large-download/storage information, pinned ESM revision/cache, hash verification, and CPU versus optional MPS distinction. Historical setup files remain unchanged. |
| R5: analysis helper import failure | **PASS** | `analysis_tools.analyze_mutation_5_10` supports package import, module invocation, and direct-script invocation. All function syntax trees are unchanged. |

## Submission checklist

| Requirement | Result | Evidence |
|---|---|---|
| README explains project objective | PASS | Compare mutation, crossover, and selection strategies for predicted protein fitness. |
| README explains Pab1 and AMIE | PASS | Plain-language identities, links, supplied 75-/341-residue constructs, and WT sequence provenance. |
| README explains the complete GA loop | PASS | Generation 0, scoring, WT threshold, parent selection, elite, crossover, mutation, duplicate rejection, scoring children, and replacement. |
| Random and ESM mutation strategies | PASS | Distinct random positions; uniform alternative amino acids versus sequential masked top-1 ESM replacement. |
| Population, generations, seeds, selection, elitism, crossover | PASS | Population 100; generation 0 plus ten updates; seeds 1/2/3; 50%/20% selection with rounding; one elite; one-point crossover and fallback. |
| Experimental comparisons and main findings | PASS | Mutation 1/5/10, crossover ON/OFF, selection 50%/20%, and supplementary Random mutation 3; findings agree with approved results. |
| Scientific interpretation | PASS | Raw oracle predictions, descriptive three-seed summaries, no biological-validation claim, and no direct cross-protein score comparison. |
| Repository structure and approved results location | PASS | Current directories, final summary, final audit, and approved-source allowlist linked. |
| Python version and complete dependencies | PASS | Python 3.12.12; all 45 pins installed exactly into the new venv. |
| Fresh-clone setup and `pip check` | PASS | Root dependency installation succeeded; `No broken requirements found.` |
| Lightweight tests without model files | PASS | **22 tests passed in 26.776 seconds** in the new environment. |
| Model-free saved-result verification | PASS | Full saved-data verification passed with both model directories absent. |
| Strict full audit remains separate | PASS | Passed with existing local model files; correctly failed in the model-free clone. |
| Current experiment paths and CLI options | PASS | Seven experiment entry-point help checks passed in the test suite; README commands use `experiments/`. No experiments were launched. |
| Documented imports and help commands | PASS | All eight commands in the README inspection block passed, including the repaired analysis module. |
| Oracle setup instructions | PASS | New helper verifies archive checksum, extracts only Pab1/AMIE, verifies four files against saved SHA-256 records, and refuses overwrite. |
| ESM setup instructions | PASS | Exact pinned revision, five allowed files, repository cache location, and verification command documented. Download-call arguments match the saved manifest. |
| Weights outside Git; CPU/MPS distinction | PASS | Existing ignore rules cover both model locations; CPU experiments require no MPS device; optional MPS inference is labeled separately. |
| Approved results trace to reproducible runs | PASS | 72 physical runs, 66 canonical runs, matching comparisons and canonical summaries; duplicate controls counted once. |
| Legacy outputs clearly labeled | PASS | README and existing legacy/exclusion documentation identify historical outputs and archived setup commands. |
| Final audit and hashes preserved | PASS | Final audit bundle, approved manifest, exact-file inventory, configurations, and all recorded hashes remain byte-identical. |
| No new tracked credentials, local machine dependencies, environments, caches, or weights | PASS | Changed-file review and tracked-path scan; active paths resolve relative to the repository. Historical machine paths remain provenance only. |
| README links and shell syntax | PASS | All 12 local links resolve; three external links point to the protein/Zenodo sources checked during the audit. All seven shell blocks parse. |
| Repository size/hygiene | PASS | No large generated files added. The largest baseline tracked file remains a 2,690,496-byte compressed scientific event log. |
| Scientific and historical data unchanged | PASS | All **825 baseline files outside the three intended existing-file edits** are byte-identical. This includes every result, historical file, model manifest, experimental runner, WT FASTA, and core scientific implementation. |

## Second fresh-clone simulation

A full independent local clone of the implementation commit was created in a temporary directory named `protein-readiness-fix-cjr572vh/protein-fitness-ga`. The sole substitution in the README bootstrap was cloning the local branch rather than the GitHub URL, because pushing was explicitly excluded. No source `.venv`, model directory, or model cache was copied or linked into the clone. `git rev-parse --is-shallow-repository` returned `false`.

The commands followed after cloning were exactly the README setup sequence:

```sh
python3.12 --version
python3.12 -m venv .venv
.venv/bin/python -B -m pip install -r requirements.txt
.venv/bin/python -B -m pip check
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B analysis_tools/final_results_audit.py --saved-data-only
```

Observed results:

- Python reported **3.12.12** on macOS ARM64.
- All **45** requirements matched their installed versions exactly. No manually discovered or extra package installation was needed.
- `pip check`: **No broken requirements found.**
- Unittest: **Ran 22 tests in 26.776s — OK.** The existing 18 tests remain; four setup/verification regression tests were added.
- Saved-data verification: **PASS**, with the exact result below.
- All eight documented import/help commands passed. Tests additionally cover all seven active experiment entry points and module invocation of `experiments.run_ga`.
- `objectives/` and `.cache/huggingface/` remained absent, and the clone's tracked working tree remained clean after all checks and restoration of temporary negative-test fixtures.

```json
{
  "status": "PASS",
  "verification_scope": "saved_data_only",
  "model_files_verified": false,
  "physical_runs": 72,
  "canonical_runs": 66,
  "population_rows": 79200,
  "mutation_events": 107698,
  "tables": 28,
  "approved_artifacts": 58,
  "files_written": 0,
  "model_inferences": 0
}
```

The verifier reuses the established audit's configuration checks, recorded-source verification, population/summary reconciliation, ESM event validation, metric calculations, paired comparison checks, table validation, approved artifact checksums, and preservation checks. The new mode omits only opening/hashing the local oracle and ESM model files. It still validates their recorded identity within the unchanged saved configurations. It reports that local weights were **not verified**, and never describes this scope as the strict full audit.

## Safeguards and negative checks

- A regression test runs the complete model-free verifier with a Python audit hook that rejects reads under `objectives/` and `.cache/huggingface/`, plus network connection/name-resolution attempts. It passes. Existing guards also prohibit GA/model execution.
- Corruption tests in the temporary clone changed a saved config, a population CSV, and an approved canonical table. Every verification failed on the checksum mismatch. A missing population file also failed. Each fixture was restored byte-for-byte; the original checkout's data was never modified.
- `--check-only` in the fresh clone failed for the missing oracle checkpoint, confirming the strict mode was not weakened. In the original checkout, with already-existing weights, it passed all the same counts and reported `verification_scope: full_audit_with_model_files` and `model_files_verified: true`.
- `-O` execution is rejected so assertions cannot be silently disabled. The two read-only scopes and rebuild mode are mutually exclusive CLI options.
- The model-file verifier passed against all **nine** existing local oracle/ESM files without inference. Unit tests verify rejection of altered and missing synthetic model files.
- The oracle installer passed Bash syntax checking and synthetic archive tests for successful installation from another working directory, refusing an existing destination, download failure, archive checksum mismatch, extracted-file checksum mismatch, and temporary-directory cleanup. Synthetic fixtures used a test archive digest in a temporary script copy; the committed helper retains the published archive digest. No real model archive was downloaded.
- The README ESM Python snippet was executed with `snapshot_download` mocked: model ID, immutable revision, and all five allowed filenames match the saved checkpoint manifest. No network request or model download was made by that check.

## Preservation and scope

The only existing tracked files changed by the implementation are [README.md](README.md), [analysis_tools/final_results_audit.py](analysis_tools/final_results_audit.py), and [analysis_tools/analyze_mutation_5_10.py](analysis_tools/analyze_mutation_5_10.py). The latter's calculation functions are identical as syntax trees; only its import/bootstrap changed. The audit adds an explicit verification scope and rejects disabled assertions; existing numerical checks and strict checkpoint requirements remain.

New files are [requirements.txt](requirements.txt), [inputs/setup_oracles.sh](inputs/setup_oracles.sh), [validation_tools/verify_model_files.py](validation_tools/verify_model_files.py), [tests/test_submission_setup.py](tests/test_submission_setup.py), and this report. The historical `inputs/download_oracles.sh`, Word use case, dated installation records, scientific source files, result bundles, and hashes are preserved.

Final reporting sources remain [FINAL_RESULTS_SUMMARY.md](results/final_audit_20260909/FINAL_RESULTS_SUMMARY.md), [recommended_sources.json](results/final_audit_20260909/recommended_sources.json), and [FINAL_AUDIT_REPORT.md](results/final_audit_20260909/FINAL_AUDIT_REPORT.md). No new scientific conclusions were produced.

The tested environment is macOS ARM64 with Python 3.12.12. Linux/Windows installation and cross-platform bit identity were not independently validated. Large model downloads, optional MPS inference, figure regeneration, and scientific experiment reruns were outside the requested second simulation. These limits are documented and do not prevent installation, lightweight tests, or saved-result verification on the tested fresh environment.

## Remaining issues and submission decision

**Remaining R1–R5 issues: none.** No further scientific changes or experiment reruns are required for this submission-readiness scope. The fixes are committed locally; publication remains unperformed as requested.

**READY TO SUBMIT**
