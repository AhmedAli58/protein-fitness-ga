# Reproducible Random vs ESM mutation comparison

18 CPU ESM runs completed: Pab1 and AMIE, mutation counts 1/5/10, seeds 1–3. Each retains 100 population members at every generation 0–10 (19,800 rows total). The matching 18 reproducible random runs were read from their existing directories and not rerun or overwritten.

## Final generation (10)

Mean ± descriptive SD across seeds 1–3 (ddof=0). Fitness is raw oracle output. Novelty is mean Hamming distance to WT; diversity is mean Hamming distance over the 4,950 unordered non-self population pairs. Distances are residue counts.

| Protein | Mutations | Method | Maximum fitness | Population mean | Novelty | Diversity |
|---|---:|---|---:|---:|---:|---:|
| Pab1 | 1 | Random | 1.271734 ± 0.084090 | 0.805327 ± 0.032422 | 8.810000 ± 0.657622 | 11.311582 ± 1.133576 |
| Pab1 | 1 | ESM | 1.288240 ± 0.042301 | 0.995280 ± 0.016996 | 9.963333 ± 1.185196 | 12.058519 ± 1.309513 |
| Pab1 | 5 | Random | 0.977614 ± 0.031836 | 0.328321 ± 0.131707 | 13.916667 ± 8.340761 | 13.471111 ± 5.540718 |
| Pab1 | 5 | ESM | 1.153801 ± 0.081446 | 0.755933 ± 0.029281 | 29.080000 ± 3.024577 | 30.643434 ± 3.590129 |
| Pab1 | 10 | Random | 0.948457 ± 0.022396 | 0.151201 ± 0.016062 | 10.756667 ± 0.026247 | 18.437710 ± 0.015423 |
| Pab1 | 10 | ESM | 1.059802 ± 0.047984 | 0.650722 ± 0.049056 | 35.773333 ± 2.600081 | 32.254007 ± 2.935253 |
| AMIE | 1 | Random | 0.250816 ± 0.004077 | -0.151193 ± 0.080645 | 10.633333 ± 1.037893 | 13.893603 ± 1.529389 |
| AMIE | 1 | ESM | 0.256466 ± 0.003956 | 0.016559 ± 0.104877 | 12.756667 ± 0.659512 | 15.919865 ± 1.105203 |
| AMIE | 5 | Random | 0.238037 ± 0.002871 | -1.402590 ± 0.172359 | 15.320000 ± 2.244207 | 12.370370 ± 0.250509 |
| AMIE | 5 | ESM | 0.250677 ± 0.006496 | -0.705100 ± 0.078585 | 30.956667 ± 5.052592 | 26.449697 ± 6.873898 |
| AMIE | 10 | Random | 0.231696 ± 0.001398 | -3.013434 ± 0.089926 | 10.883333 ± 0.004714 | 19.500337 ± 0.006334 |
| AMIE | 10 | ESM | 0.234610 ± 0.002728 | -1.920954 ± 0.115239 | 14.113333 ± 4.579711 | 19.261751 ± 0.010888 |

## Per-seed robustness

Pab1 WT fitness: 0.84286260604858398, AMIE WT fitness: 0.22420266270637512.
Counts use strict > comparisons on unrounded values. Improvement means generation-10 maximum exceeds that seed's generation-0 maximum.

| Protein | Mutations | Method | Seed 1 max | Seed 2 max | Seed 3 max | Beat WT | Improve G0 | Worst max | Highest score (seed) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| Pab1 | 1 | Random | 1.201155 | 1.389914 | 1.224135 | 3/3 | 3/3 | 1.201155 | 1.389914 (2) |
| Pab1 | 1 | ESM | 1.298894 | 1.231933 | 1.333892 | 3/3 | 3/3 | 1.231933 | 1.333892 (3) |
| Pab1 | 5 | Random | 0.998708 | 1.001513 | 0.932621 | 3/3 | 2/3 | 0.932621 | 1.001513 (2) |
| Pab1 | 5 | ESM | 1.130878 | 1.067506 | 1.263018 | 3/3 | 3/3 | 1.067506 | 1.263018 (3) |
| Pab1 | 10 | Random | 0.980129 | 0.932621 | 0.932621 | 3/3 | 0/3 | 0.932621 | 0.980129 (1) |
| Pab1 | 10 | ESM | 1.061302 | 1.000298 | 1.117807 | 3/3 | 3/3 | 1.000298 | 1.117807 (3) |
| AMIE | 1 | Random | 0.249355 | 0.256377 | 0.246715 | 3/3 | 3/3 | 0.246715 | 0.256377 (2) |
| AMIE | 1 | ESM | 0.260440 | 0.257889 | 0.251068 | 3/3 | 3/3 | 0.251068 | 0.260440 (1) |
| AMIE | 5 | Random | 0.238804 | 0.241107 | 0.234201 | 3/3 | 3/3 | 0.234201 | 0.241107 (2) |
| AMIE | 5 | ESM | 0.252838 | 0.257329 | 0.241864 | 3/3 | 3/3 | 0.241864 | 0.257329 (2) |
| AMIE | 10 | Random | 0.232804 | 0.232560 | 0.229723 | 3/3 | 0/3 | 0.229723 | 0.232804 (1) |
| AMIE | 10 | ESM | 0.232804 | 0.232560 | 0.238466 | 3/3 | 1/3 | 0.232560 | 0.238466 (3) |

Highest scores were searched over every saved population member and generation. [Per-run highest individuals](highest_individual_per_run.csv) includes sequences and the first generation observed.

## Direct final comparisons

- Pab1, mutation 1, ESM minus Random: max fitness +0.016505, mean fitness +0.189953, novelty +1.153333, diversity +0.746936.
- Pab1, mutation 5, ESM minus Random: max fitness +0.176187, mean fitness +0.427612, novelty +15.163333, diversity +17.172323.
- Pab1, mutation 10, ESM minus Random: max fitness +0.111346, mean fitness +0.499521, novelty +25.016667, diversity +13.816296.
- AMIE, mutation 1, ESM minus Random: max fitness +0.005650, mean fitness +0.167752, novelty +2.123333, diversity +2.026263.
- AMIE, mutation 5, ESM minus Random: max fitness +0.012640, mean fitness +0.697490, novelty +15.636667, diversity +14.079327.
- AMIE, mutation 10, ESM minus Random: max fitness +0.002914, mean fitness +1.092480, novelty +3.230000, diversity -0.238586.

These are descriptive comparisons of three seeds per setting, not significance tests.

## Pab1: compact population-mean fitness table

Entries are mean ± descriptive SD across seeds. Full precision is retained in the CSVs.

| Generation | Random 1 | ESM 1 | Random 5 | ESM 5 | Random 10 | ESM 10 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 |
| 1 | 0.588164 ± 0.019993 | 0.738863 ± 0.009949 | 0.246412 ± 0.007067 | 0.524960 ± 0.019307 | 0.157091 ± 0.006468 | 0.403216 ± 0.007201 |
| 2 | 0.602329 ± 0.016872 | 0.785477 ± 0.012428 | 0.267163 ± 0.007511 | 0.627749 ± 0.019338 | 0.160323 ± 0.018753 | 0.477836 ± 0.004003 |
| 3 | 0.656586 ± 0.025583 | 0.816119 ± 0.012540 | 0.255480 ± 0.013549 | 0.679309 ± 0.039279 | 0.148336 ± 0.010034 | 0.468990 ± 0.069558 |
| 4 | 0.679358 ± 0.042575 | 0.862181 ± 0.023172 | 0.286003 ± 0.045225 | 0.695929 ± 0.019609 | 0.156620 ± 0.013995 | 0.527338 ± 0.075723 |
| 5 | 0.698462 ± 0.036333 | 0.871320 ± 0.004357 | 0.272545 ± 0.055571 | 0.681297 ± 0.051312 | 0.147964 ± 0.007408 | 0.530896 ± 0.073291 |
| 6 | 0.731051 ± 0.039721 | 0.907879 ± 0.020580 | 0.311882 ± 0.068993 | 0.736227 ± 0.031875 | 0.146117 ± 0.010213 | 0.553519 ± 0.087573 |
| 7 | 0.728733 ± 0.045923 | 0.932655 ± 0.022811 | 0.296390 ± 0.073685 | 0.754997 ± 0.005280 | 0.142595 ± 0.013844 | 0.596610 ± 0.060606 |
| 8 | 0.773777 ± 0.040909 | 0.980214 ± 0.021439 | 0.327035 ± 0.075815 | 0.772608 ± 0.037423 | 0.150115 ± 0.009688 | 0.608444 ± 0.045841 |
| 9 | 0.778077 ± 0.029934 | 0.977972 ± 0.027372 | 0.310154 ± 0.096806 | 0.747703 ± 0.025456 | 0.140729 ± 0.014519 | 0.621011 ± 0.038230 |
| 10 | 0.805327 ± 0.032422 | 0.995280 ± 0.016996 | 0.328321 ± 0.131707 | 0.755933 ± 0.029281 | 0.151201 ± 0.016062 | 0.650722 ± 0.049056 |

## Pab1: comparison plots

![Pab1 mutation 1](Pab1_mutation1_random_vs_esm.png)

![Pab1 mutation 5](Pab1_mutation5_random_vs_esm.png)

![Pab1 mutation 10](Pab1_mutation10_random_vs_esm.png)

## AMIE: compact population-mean fitness table

Entries are mean ± descriptive SD across seeds. Full precision is retained in the CSVs.

| Generation | Random 1 | ESM 1 | Random 5 | ESM 5 | Random 10 | ESM 10 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 |
| 1 | -0.193641 ± 0.044517 | 0.014535 ± 0.118984 | -1.472482 ± 0.067756 | -0.732227 ± 0.054038 | -2.903879 ± 0.089811 | -1.692154 ± 0.105772 |
| 2 | -0.206257 ± 0.047260 | 0.072673 ± 0.037489 | -1.398639 ± 0.133725 | -0.747810 ± 0.117322 | -2.859963 ± 0.055874 | -1.832234 ± 0.099351 |
| 3 | -0.086487 ± 0.068225 | 0.067473 ± 0.034493 | -1.436549 ± 0.098739 | -0.584363 ± 0.126636 | -2.728717 ± 0.143970 | -1.663727 ± 0.077701 |
| 4 | -0.092913 ± 0.070425 | 0.087437 ± 0.018817 | -1.520064 ± 0.218522 | -0.649426 ± 0.025492 | -3.026296 ± 0.213800 | -1.768484 ± 0.177144 |
| 5 | -0.064166 ± 0.092825 | 0.071449 ± 0.072363 | -1.425398 ± 0.083856 | -0.680165 ± 0.153795 | -2.825958 ± 0.084952 | -1.606657 ± 0.115483 |
| 6 | -0.062760 ± 0.039498 | 0.022951 ± 0.067679 | -1.400321 ± 0.152609 | -0.776766 ± 0.034419 | -2.943645 ± 0.336654 | -1.539348 ± 0.034001 |
| 7 | -0.145091 ± 0.068785 | 0.110775 ± 0.038733 | -1.336542 ± 0.069449 | -0.803574 ± 0.065359 | -2.721110 ± 0.027656 | -1.689435 ± 0.103879 |
| 8 | -0.068047 ± 0.105086 | 0.022289 ± 0.058770 | -1.420507 ± 0.039081 | -0.895450 ± 0.136732 | -2.979045 ± 0.149703 | -1.817247 ± 0.206994 |
| 9 | -0.193700 ± 0.091702 | 0.110447 ± 0.070640 | -1.283752 ± 0.126170 | -0.634284 ± 0.057622 | -2.659719 ± 0.284465 | -1.526659 ± 0.042575 |
| 10 | -0.151193 ± 0.080645 | 0.016559 ± 0.104877 | -1.402590 ± 0.172359 | -0.705100 ± 0.078585 | -3.013434 ± 0.089926 | -1.920954 ± 0.115239 |

## AMIE: comparison plots

![AMIE mutation 1](AMIE_mutation1_random_vs_esm.png)

![AMIE mutation 5](AMIE_mutation5_random_vs_esm.png)

![AMIE mutation 10](AMIE_mutation10_random_vs_esm.png)

## Configuration and validation

The validated `esm_mutation.py` is byte-for-byte unchanged. Checkpoint `facebook/esm2_t30_150M_UR50D`, revision `a695f6045e2e32885fa60af20c13cb35398ce30c`, runs on CPU in float32/eager/eval/inference mode with deterministic settings. Mutation positions use the original random sampling; replacements are sequential eligible top-1 predictions excluding the current residue.

Each requested GA configuration was run once. Repeatability evidence includes the previous independent-process ESM operator validation, the current deterministic execution configuration and the complete saved-transition replay. Nine prelaunch tests passed, including an exact check that forwarding random mutation through the optional hook preserves generation output.

Generation 0 retains the original random initialization and matches its paired random baseline exactly in ordered sequences and fitness. All oracle configurations/checkpoint hashes and GA parameters match except the offspring replacement operator: population 100, generations 0–10, 50% selection among WT-or-better candidates, elitism 1, one-point crossover ON, unchanged WT and seed formulas.

All ESM runs use identical source hashes and runtime settings. Existing dependency versions, Torch thread counts and deterministic flags match the random baseline. The seven ESM dependencies installed during validation are additions. One recorded startup difference is `PYTHONHASHSEED=1` for the ESM workers, as in the validated operator tests; the saved random runs left it unset. The GA's sets serve only membership checks; sampling and population order come from seeded RNGs and ordered lists. All paired generation-0 populations and fitness values match exactly.

Audited 18,010 attempted children and 95,230 mutation events, including rejected duplicates. Every saved transition replayed exactly through the GA using logged mutations and saved fitness, verifying sampling, crossover, rejection, selection order and elitism without new inference.

Logs are `raw/<protein>_mutation<count>_seed<seed>/esm_mutations.jsonl.gz`. Each event retains selected position, original residue, context, ESM top eligible prediction, logit, probability over 19 allowed residues, raw vocabulary probability, and final replacement. Each run also stores configuration, full populations, summary, metrics and completion hashes.

## Commands

```sh
.venv/bin/python -B -m unittest test_reproducibility test_esm_mutation test_esm_integration
.venv/bin/python -B esm_experiments.py --output-dir results/reproducible_esm_20260908
.venv/bin/python -B analysis_tools/analyze_random_vs_esm.py --esm-root results/reproducible_esm_20260908 --output /Users/ahmedali/Documents/Internship/protein-fitness-ga/results/final_audit_20260909/approved/esm
```

The runner uses fresh sequential worker processes; exact worker commands and environment settings are in `execution_manifest.json`. Commands refuse existing output directories. Historical and random baseline outputs are preserved. No crossover or selection experiments were run.


This is a data-only rebuild of the completed batch report. Experiment commands above are provenance, not instructions needed to regenerate these tables. Source logs, configurations and execution manifest remain in the [original batch directory](../../../reproducible_esm_20260908). Use `analysis_tools/final_results_audit.py --output-dir results/final_audit_NEW_DIRECTORY` with the project Python to rebuild without running the GA.
