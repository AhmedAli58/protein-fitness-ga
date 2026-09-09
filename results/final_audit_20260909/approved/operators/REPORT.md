# Reproducible GA operator comparisons

Both batches are complete. Mutation count is 1 throughout: crossover ON/OFF at selection 50%, and selection 50%/20% with one-point crossover ON. All populations contain 100 members at generations 0–10.

Six current-environment Random references were rerun once and shared by both comparisons. Six existing ESM references were reused. The Random package inventory had gained seven ESM dependencies; the saved ESM runtime matched exactly. Every actual comparison matches all experiment, oracle, runtime, mutation metadata and schema fields except its requested factor. Command/commit/source inventory are recorded provenance, not experimental parameters.

## Final generation

Mean ± descriptive SD across seeds 1–3 (`ddof=0`). Novelty/diversity are raw residue counts: mean Hamming distance from WT / mean over 4,950 unordered non-self pairs.

| Comparison | Protein | Method | Setting | Maximum fitness | Population mean | Novelty | Diversity |
|---|---|---|---|---:|---:|---:|---:|
| crossover | Pab1 | Random | ON | 1.271734 ± 0.084090 | 0.805327 ± 0.032422 | 8.810000 ± 0.657622 | 11.311582 ± 1.133576 |
| crossover | Pab1 | Random | OFF | 1.155272 ± 0.047113 | 0.815732 ± 0.036315 | 9.590000 ± 0.306920 | 12.107811 ± 1.504817 |
| crossover | Pab1 | ESM | ON | 1.288240 ± 0.042301 | 0.995280 ± 0.016996 | 9.963333 ± 1.185196 | 12.058519 ± 1.309513 |
| crossover | Pab1 | ESM | OFF | 1.297371 ± 0.087380 | 0.989149 ± 0.023304 | 9.586667 ± 0.295785 | 10.707542 ± 0.907224 |
| crossover | AMIE | Random | ON | 0.250816 ± 0.004077 | -0.151193 ± 0.080645 | 10.633333 ± 1.037893 | 13.893603 ± 1.529389 |
| crossover | AMIE | Random | OFF | 0.245769 ± 0.001495 | -0.090975 ± 0.078687 | 9.306667 ± 0.788092 | 11.293603 ± 1.356638 |
| crossover | AMIE | ESM | ON | 0.256466 ± 0.003956 | 0.016559 ± 0.104877 | 12.756667 ± 0.659512 | 15.919865 ± 1.105203 |
| crossover | AMIE | ESM | OFF | 0.252051 ± 0.001872 | -0.011040 ± 0.082065 | 9.596667 ± 0.443120 | 13.083704 ± 0.428632 |
| selection | Pab1 | Random | 50% | 1.271734 ± 0.084090 | 0.805327 ± 0.032422 | 8.810000 ± 0.657622 | 11.311582 ± 1.133576 |
| selection | Pab1 | Random | 20% | 1.381882 ± 0.146606 | 0.905753 ± 0.052137 | 9.380000 ± 0.822841 | 8.235758 ± 0.703666 |
| selection | Pab1 | ESM | 50% | 1.288240 ± 0.042301 | 0.995280 ± 0.016996 | 9.963333 ± 1.185196 | 12.058519 ± 1.309513 |
| selection | Pab1 | ESM | 20% | 1.447789 ± 0.072167 | 1.094333 ± 0.053876 | 10.493333 ± 0.804667 | 8.825791 ± 0.994618 |
| selection | AMIE | Random | 50% | 0.250816 ± 0.004077 | -0.151193 ± 0.080645 | 10.633333 ± 1.037893 | 13.893603 ± 1.529389 |
| selection | AMIE | Random | 20% | 0.256573 ± 0.002944 | -0.167932 ± 0.113994 | 12.043333 ± 1.095820 | 10.744377 ± 1.624411 |
| selection | AMIE | ESM | 50% | 0.256466 ± 0.003956 | 0.016559 ± 0.104877 | 12.756667 ± 0.659512 | 15.919865 ± 1.105203 |
| selection | AMIE | ESM | 20% | 0.263689 ± 0.002645 | 0.004196 ± 0.072148 | 14.566667 ± 1.076176 | 12.083502 ± 1.429218 |

## Per-seed maxima and robustness

Strict unrounded > defines improvement over generation 0 and beating WT. Highest individual covers every saved member and generation.

| Comparison | Protein | Method | Setting | Seed 1 | Seed 2 | Seed 3 | Improve G0 | Beat WT | Worst max | Highest (seed) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| crossover | Pab1 | Random | ON | 1.201155 | 1.389914 | 1.224135 | 3/3 | 3/3 | 1.201155 | 1.389914 (2) |
| crossover | Pab1 | Random | OFF | 1.099566 | 1.151470 | 1.214781 | 3/3 | 3/3 | 1.099566 | 1.214781 (3) |
| crossover | Pab1 | ESM | ON | 1.298894 | 1.231933 | 1.333892 | 3/3 | 3/3 | 1.231933 | 1.333892 (3) |
| crossover | Pab1 | ESM | OFF | 1.332825 | 1.177125 | 1.382163 | 3/3 | 3/3 | 1.177125 | 1.382163 (3) |
| crossover | AMIE | Random | ON | 0.249355 | 0.256377 | 0.246715 | 3/3 | 3/3 | 0.246715 | 0.256377 (2) |
| crossover | AMIE | Random | OFF | 0.245936 | 0.247511 | 0.243861 | 3/3 | 3/3 | 0.243861 | 0.247511 (2) |
| crossover | AMIE | ESM | ON | 0.260440 | 0.257889 | 0.251068 | 3/3 | 3/3 | 0.251068 | 0.260440 (1) |
| crossover | AMIE | ESM | OFF | 0.250890 | 0.250570 | 0.254693 | 3/3 | 3/3 | 0.250570 | 0.254693 (3) |
| selection | Pab1 | Random | 50% | 1.201155 | 1.389914 | 1.224135 | 3/3 | 3/3 | 1.201155 | 1.389914 (2) |
| selection | Pab1 | Random | 20% | 1.392292 | 1.556005 | 1.197348 | 3/3 | 3/3 | 1.197348 | 1.556005 (2) |
| selection | Pab1 | ESM | 50% | 1.298894 | 1.231933 | 1.333892 | 3/3 | 3/3 | 1.231933 | 1.333892 (3) |
| selection | Pab1 | ESM | 20% | 1.353761 | 1.460437 | 1.529170 | 3/3 | 3/3 | 1.353761 | 1.529170 (3) |
| selection | AMIE | Random | 50% | 0.249355 | 0.256377 | 0.246715 | 3/3 | 3/3 | 0.246715 | 0.256377 (2) |
| selection | AMIE | Random | 20% | 0.252442 | 0.258182 | 0.259094 | 3/3 | 3/3 | 0.252442 | 0.259094 (3) |
| selection | AMIE | ESM | 50% | 0.260440 | 0.257889 | 0.251068 | 3/3 | 3/3 | 0.251068 | 0.260440 (1) |
| selection | AMIE | ESM | 20% | 0.264482 | 0.266457 | 0.260127 | 3/3 | 3/3 | 0.260127 | 0.266457 (2) |

## Factor effects

Differences are OFF minus ON or 20% minus 50%.

| Comparison | Protein | Method | Δ final max | Δ population mean | Δ novelty | Δ diversity | Matched max wins/ties/losses |
|---|---|---|---:|---:|---:|---:|---|
| crossover | Pab1 | Random | -0.116462 | +0.010406 | +0.780000 | +0.796229 | 0/0/3 |
| crossover | Pab1 | ESM | +0.009131 | -0.006130 | -0.376667 | -1.350976 | 2/0/1 |
| crossover | AMIE | Random | -0.005046 | +0.060218 | -1.326667 | -2.600000 | 0/0/3 |
| crossover | AMIE | ESM | -0.004415 | -0.027599 | -3.160000 | -2.836162 | 1/0/2 |
| selection | Pab1 | Random | +0.110147 | +0.100426 | +0.570000 | -3.075825 | 2/0/1 |
| selection | Pab1 | ESM | +0.159550 | +0.099053 | +0.530000 | -3.232727 | 3/0/0 |
| selection | AMIE | Random | +0.005757 | -0.016739 | +1.410000 | -3.149226 | 3/0/0 |
| selection | AMIE | ESM | +0.007223 | -0.012363 | +1.810000 | -3.836364 | 3/0/0 |

## Crossover: maximum fitness

![crossover](crossover_max_fitness.png)

### Pab1: compact population mean

| Generation | Random ON | Random OFF | ESM ON | ESM OFF |
|---:|---:|---:|---:|---:|
| 0 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 |
| 1 | 0.588164 ± 0.019993 | 0.594477 ± 0.019295 | 0.738863 ± 0.009949 | 0.731256 ± 0.002916 |
| 2 | 0.602329 ± 0.016872 | 0.630358 ± 0.012877 | 0.785477 ± 0.012428 | 0.798271 ± 0.006877 |
| 3 | 0.656586 ± 0.025583 | 0.665576 ± 0.041890 | 0.816119 ± 0.012540 | 0.816448 ± 0.029146 |
| 4 | 0.679358 ± 0.042575 | 0.682534 ± 0.023488 | 0.862181 ± 0.023172 | 0.887391 ± 0.009695 |
| 5 | 0.698462 ± 0.036333 | 0.698233 ± 0.009795 | 0.871320 ± 0.004357 | 0.886145 ± 0.018768 |
| 6 | 0.731051 ± 0.039721 | 0.718034 ± 0.011573 | 0.907879 ± 0.020580 | 0.922001 ± 0.037945 |
| 7 | 0.728733 ± 0.045923 | 0.730061 ± 0.026024 | 0.932655 ± 0.022811 | 0.925024 ± 0.027477 |
| 8 | 0.773777 ± 0.040909 | 0.761407 ± 0.014952 | 0.980214 ± 0.021439 | 0.961409 ± 0.026262 |
| 9 | 0.778077 ± 0.029934 | 0.765508 ± 0.011535 | 0.977972 ± 0.027372 | 0.982946 ± 0.020251 |
| 10 | 0.805327 ± 0.032422 | 0.815732 ± 0.036315 | 0.995280 ± 0.016996 | 0.989149 ± 0.023304 |
### AMIE: compact population mean

| Generation | Random ON | Random OFF | ESM ON | ESM OFF |
|---:|---:|---:|---:|---:|
| 0 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 |
| 1 | -0.193641 ± 0.044517 | -0.124762 ± 0.063307 | 0.014535 ± 0.118984 | 0.033832 ± 0.075677 |
| 2 | -0.206257 ± 0.047260 | -0.086369 ± 0.076955 | 0.072673 ± 0.037489 | 0.053930 ± 0.023170 |
| 3 | -0.086487 ± 0.068225 | -0.198215 ± 0.019174 | 0.067473 ± 0.034493 | 0.062128 ± 0.018503 |
| 4 | -0.092913 ± 0.070425 | -0.085350 ± 0.059925 | 0.087437 ± 0.018817 | 0.025643 ± 0.041903 |
| 5 | -0.064166 ± 0.092825 | -0.064962 ± 0.036849 | 0.071449 ± 0.072363 | 0.044623 ± 0.032547 |
| 6 | -0.062760 ± 0.039498 | -0.098136 ± 0.040524 | 0.022951 ± 0.067679 | 0.094872 ± 0.059106 |
| 7 | -0.145091 ± 0.068785 | -0.120159 ± 0.059021 | 0.110775 ± 0.038733 | 0.041383 ± 0.101710 |
| 8 | -0.068047 ± 0.105086 | -0.089383 ± 0.016413 | 0.022289 ± 0.058770 | 0.103982 ± 0.059594 |
| 9 | -0.193700 ± 0.091702 | -0.141175 ± 0.122603 | 0.110447 ± 0.070640 | 0.070970 ± 0.016830 |
| 10 | -0.151193 ± 0.080645 | -0.090975 ± 0.078687 | 0.016559 ± 0.104877 | -0.011040 ± 0.082065 |

## Selection: maximum fitness

![selection](selection_max_fitness.png)

### Pab1: compact population mean

| Generation | Random 50% | Random 20% | ESM 50% | ESM 20% |
|---:|---:|---:|---:|---:|
| 0 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 | 0.576979 ± 0.037360 |
| 1 | 0.588164 ± 0.019993 | 0.619139 ± 0.010461 | 0.738863 ± 0.009949 | 0.734319 ± 0.012259 |
| 2 | 0.602329 ± 0.016872 | 0.654208 ± 0.041918 | 0.785477 ± 0.012428 | 0.799655 ± 0.026836 |
| 3 | 0.656586 ± 0.025583 | 0.664873 ± 0.022554 | 0.816119 ± 0.012540 | 0.836153 ± 0.014466 |
| 4 | 0.679358 ± 0.042575 | 0.685992 ± 0.029600 | 0.862181 ± 0.023172 | 0.921612 ± 0.052844 |
| 5 | 0.698462 ± 0.036333 | 0.725059 ± 0.018964 | 0.871320 ± 0.004357 | 0.942169 ± 0.017397 |
| 6 | 0.731051 ± 0.039721 | 0.782642 ± 0.004862 | 0.907879 ± 0.020580 | 0.999118 ± 0.043115 |
| 7 | 0.728733 ± 0.045923 | 0.805495 ± 0.031093 | 0.932655 ± 0.022811 | 1.024443 ± 0.072784 |
| 8 | 0.773777 ± 0.040909 | 0.842559 ± 0.075504 | 0.980214 ± 0.021439 | 1.071436 ± 0.067404 |
| 9 | 0.778077 ± 0.029934 | 0.860491 ± 0.025062 | 0.977972 ± 0.027372 | 1.089619 ± 0.062214 |
| 10 | 0.805327 ± 0.032422 | 0.905753 ± 0.052137 | 0.995280 ± 0.016996 | 1.094333 ± 0.053876 |
### AMIE: compact population mean

| Generation | Random 50% | Random 20% | ESM 50% | ESM 20% |
|---:|---:|---:|---:|---:|
| 0 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 | -0.110289 ± 0.070396 |
| 1 | -0.193641 ± 0.044517 | -0.100694 ± 0.018822 | 0.014535 ± 0.118984 | 0.016500 ± 0.063753 |
| 2 | -0.206257 ± 0.047260 | -0.077668 ± 0.016183 | 0.072673 ± 0.037489 | 0.037397 ± 0.042079 |
| 3 | -0.086487 ± 0.068225 | -0.127611 ± 0.033855 | 0.067473 ± 0.034493 | 0.130502 ± 0.019649 |
| 4 | -0.092913 ± 0.070425 | -0.084638 ± 0.031974 | 0.087437 ± 0.018817 | 0.068604 ± 0.079247 |
| 5 | -0.064166 ± 0.092825 | -0.074130 ± 0.032731 | 0.071449 ± 0.072363 | 0.107424 ± 0.054627 |
| 6 | -0.062760 ± 0.039498 | -0.068235 ± 0.034814 | 0.022951 ± 0.067679 | 0.060274 ± 0.039628 |
| 7 | -0.145091 ± 0.068785 | -0.032579 ± 0.089117 | 0.110775 ± 0.038733 | 0.109494 ± 0.055515 |
| 8 | -0.068047 ± 0.105086 | -0.014080 ± 0.080444 | 0.022289 ± 0.058770 | 0.078539 ± 0.003488 |
| 9 | -0.193700 ± 0.091702 | -0.141305 ± 0.074512 | 0.110447 ± 0.070640 | 0.133085 ± 0.032322 |
| 10 | -0.151193 ± 0.080645 | -0.167932 ± 0.113994 | 0.016559 ± 0.104877 | 0.004196 ± 0.072148 |

## Combined mutation / crossover / selection summary

The mutation-range rows retain the completed prior Random-vs-ESM study; mutation count varies with crossover ON and selection 50%. The two new ablations vary one factor at mutation 1. These are not a full factorial design, so interactions with mutation 5/10 are untested.

| Protein | Setting | Random max ± SD | ESM max ± SD | ESM−Random max | Random population mean | ESM population mean |
|---|---|---:|---:|---:|---:|---:|
| Pab1 | mutation 1 / ON / 50% | 1.271734 ± 0.084090 | 1.288240 ± 0.042301 | +0.016505 | 0.805327 ± 0.032422 | 0.995280 ± 0.016996 |
| Pab1 | mutation 5 / ON / 50% | 0.977614 ± 0.031836 | 1.153801 ± 0.081446 | +0.176187 | 0.328321 ± 0.131707 | 0.755933 ± 0.029281 |
| Pab1 | mutation 10 / ON / 50% | 0.948457 ± 0.022396 | 1.059802 ± 0.047984 | +0.111346 | 0.151201 ± 0.016062 | 0.650722 ± 0.049056 |
| Pab1 | mutation 1 / OFF / 50% | 1.155272 ± 0.047113 | 1.297371 ± 0.087380 | +0.142099 | 0.815732 ± 0.036315 | 0.989149 ± 0.023304 |
| Pab1 | mutation 1 / ON / 20% | 1.381882 ± 0.146606 | 1.447789 ± 0.072167 | +0.065908 | 0.905753 ± 0.052137 | 1.094333 ± 0.053876 |
| AMIE | mutation 1 / ON / 50% | 0.250816 ± 0.004077 | 0.256466 ± 0.003956 | +0.005650 | -0.151193 ± 0.080645 | 0.016559 ± 0.104877 |
| AMIE | mutation 5 / ON / 50% | 0.238037 ± 0.002871 | 0.250677 ± 0.006496 | +0.012640 | -1.402590 ± 0.172359 | -0.705100 ± 0.078585 |
| AMIE | mutation 10 / ON / 50% | 0.231696 ± 0.001398 | 0.234610 ± 0.002728 | +0.002914 | -3.013434 ± 0.089926 | -1.920954 ± 0.115239 |
| AMIE | mutation 1 / OFF / 50% | 0.245769 ± 0.001495 | 0.252051 ± 0.001872 | +0.006282 | -0.090975 ± 0.078687 | -0.011040 ± 0.082065 |
| AMIE | mutation 1 / ON / 20% | 0.256573 ± 0.002944 | 0.263689 ± 0.002645 | +0.007116 | -0.167932 ± 0.113994 | 0.004196 ± 0.072148 |

Three seeds provide descriptive evidence, not statistical significance or experimentally measured function. Raw fitness scales and unnormalized Hamming distances should not be compared directly across proteins. The same numeric seed does not guarantee the same downstream random draws after crossover or parent-pool changes.

## Validation and provenance

- Every full population, ordered summary, checkpoint hash and comparison configuration passed validation.
- All 36 unique runs replayed exactly through the unchanged GA using saved oracle values; ESM events also verify position sampling, exclusion, top-1 logits and duplicate rejection.
- Generation-0 sequences and fitness match exactly within every matched comparison.
- Novelty/diversity were recalculated from full populations; an independent column-count identity checks each pairwise sum.
- Random reference reruns versus their previous saved results: all population and summary CSVs match byte-for-byte.
- Both validated mutation operators, GA, initialization, WT, oracle and seeding code are unchanged. No uniform crossover or additional factor combinations were run.
- Random retains its unset PYTHONHASHSEED and ESM retains PYTHONHASHSEED=1; within each strategy both comparison sides have identical runtime configurations.
- Historical outputs are hash-protected. All new outputs are in a new directory. No merge was performed.

## Commands

```sh
caffeinate -i .venv/bin/python -B operator_experiments.py --output-dir results/reproducible_operators_20260909
.venv/bin/python -B analysis_tools/analyze_operators.py --input-dir results/reproducible_operators_20260909 --output-dir results/final_audit_20260909/approved/operators
```

Exact worker commands, reference reuse decisions and source hashes are in ../execution_manifest.json. All CSVs retain full precision; figures are also saved as PDF.


This is a data-only rebuild of the completed batch report. Experiment commands above are provenance, not instructions needed to regenerate these tables. Source logs, configurations and execution manifest remain in the [original batch directory](../../../reproducible_operators_20260909). Use `analysis_tools/final_results_audit.py --output-dir results/final_audit_NEW_DIRECTORY` with the project Python to rebuild without running the GA.
