# Overall project sanity check

**Verdict: scientific results PASS; current `main` handover/readiness FAIL.**

Audit date: 2026-09-29. The saved experiments, canonical numbers and locally generated report figures are scientifically consistent within the stated scope. The complete project cannot receive an unconditional readiness verdict because the fresh-clone/setup fixes are not on `main`, one analysis helper fails package import, and the 12 report figures are untracked and absent from `main`.

## Scope and branch identity

The requested branch is **`main` at `52ed741f6450591a484d495690045f5156d2de65`**. A read-only `git ls-remote origin refs/heads/main` against the original repository's GitHub remote returned this same commit. The original working checkout is actually `fix/submission-readiness` at `9ab11013fd34bc0216867092603552725c7c454f`. These are different revisions: eight tracked files differ. The newer README and submission-readiness claims must not be attributed to `main`.

To audit the right code without switching or disturbing the user's checkout, this check used a separate local clone of `main` with full local Git history, the existing Python environment, and links to already-present checkpoint files. No dependencies or weights were downloaded. The additional `report_figures/` files were inspected in the original checkout as explicitly identified **derived report exports outside `main`**.

No scientific GA experiment, oracle inference, ESM inference, graph regeneration, result edit, branch merge, commit or push was performed. Lightweight tests used synthetic fitness and mocks. Independent metric recalculation used saved CSVs only. This audit writes only this new Markdown report in the original project.

## Section verdicts

| Requested section | Verdict | Evidence / qualification |
|---|---|---|
| 1. Code implementation | **PASS** | GA workflow, initialization, selection, elite, crossover, mutation, duplicate handling and scoring agree with saved configurations; 18 lightweight tests pass. |
| 2. Exact experimental settings | **PASS** | All 72 physical configurations checked; 66 canonical runs after deduplicating six Random references. |
| 3. Random vs ESM fairness | **PASS, qualified** | Matched scientific settings, WT/oracles and exact ordered generation 0. Position-sampling algorithm is identical; later realized search paths need not match. Runtime inventories are not completely identical across strategies. |
| 4. Reproducibility | **PASS within recorded scope** | Saved independent Random repeat and ESM operator repeats match; deterministic controls and provenance pass. No new end-to-end repeat was run, and a complete independently repeated ESM GA matrix is not claimed. |
| 5. Metrics | **PASS** | Independently recalculated 2,904 per-run metric values and 1,936 aggregate means/SDs; `ddof=0`; no population pooling across seeds. |
| 6. Results | **PASS** | Canonical tables, best configurations, maxima and conclusions reconcile to saved populations. |
| 7. Biological interpretation | **PASS with stated limits** | Approved narrative is descriptive and prediction-based. The wording below avoids biological, causal and universal-optimum claims. |
| 8. Graphs and tables | **PASS scientifically; FAIL as a complete `main` delivery** | Approved artifacts and 308 plotted report values verify; labels/WT match. The 12 separate report figures exist locally but are absent from `main` and its README. |
| 9. README / handover | **FAIL on `main`** | Missing reproducible fresh-clone bootstrap, model-free audit and current setup helper; analysis module import fails. Fixes exist only on another local branch. |
| 10. Report/presentation consistency | **PASS for this source-of-truth summary** | Exact settings, numbers, source mapping, limitations and speaker wording are supplied below. No external slide deck or internship report draft was provided for line-by-line review. |

## Issues, risks and required actions

| Priority | Finding | Impact and action |
|---|---|---|
| High — handover | `main` lacks `requirements.txt`, a self-contained Python/venv bootstrap, and the newer verified oracle setup helper. Its README assumes a pre-existing `.venv`. | A fresh supervisor clone cannot follow one complete, validated setup sequence. Review and integrate the existing submission-readiness changes before describing `main` as ready. This audit does not merge them. |
| High — delivery | `report_figures/` is untracked and absent from `main`; no link to the 12-report-figure set exists in `main`'s README. | A clone will not contain the figures being presented. Add the reviewed derived exports, generator and source/validation index to the intended handover, with a README link. Do not rewrite the historical final-audit manifest. |
| Medium — tooling | On `main`, `import analysis_tools.analyze_mutation_5_10` and `python -m analysis_tools.analyze_mutation_5_10 --help` fail with `ModuleNotFoundError: No module named 'analyze_random_mutations'`. | Package/module use is broken. Direct-script `--help` works and the saved-data audit passes, so existing scientific calculations are not invalidated. The sibling-import fix exists on `fix/submission-readiness`. |
| Medium — verification setup | `main` has `--check-only`, which hashes local TAPE and ESM checkpoints; it has no `--saved-data-only` flag. | Reading and checking the saved results currently requires the local weights for the strict audit, despite no inference. Do not advertise the newer model-free command as available on current `main`. |
| Medium — audit robustness | Many `main` checks use Python assertions; `main` lacks the newer explicit rejection of optimized Python execution. | Run normal Python with `-B`, never `-O` or `PYTHONOPTIMIZE`, for this verifier. This audit used normal execution. |
| Interpretation limit | Three seeds; raw oracle predictions; no wet-lab validation, significance test or external generalization test. | Report observed averages and variability, not proven biological improvement or a universal ranking. |
| Interpretation limit | `PYTHONHASHSEED` is unset for Random and 1 for ESM; older Random environments lack seven later ESM dependencies. | Matched scientific controls pass; complete cross-strategy environment identity is not claimed. Sets only support membership tests in the relevant GA, so hash iteration does not determine population order. |
| Scope risk | Pab1 Random's all-audited individual record includes mutation 3, which is outside the final matched 1/5/10 comparison. | Always state the record's scope. Do not present mutation-3 figures as part of the final 12 or imply an ESM mutation-3 run exists. |
| Numerical detail | The Pab1 WT score differs slightly between scoring alone and within the generation-0 batch. | Preserve the saved singleton WT threshold/reference line, not the first batched WT row; details below. This repeats deterministically and is not contamination. |
| General implementation limit | Child rejection has no general finite attempt cap; deterministic top-1 mutation can exhaust a small proposal space. | All saved runs completed. Operator batches detect proven single-position exhaustion in finite parent-input cases; no general termination guarantee is implied for arbitrary new settings. |

## 1. Exact GA workflow

Evidence: `ga.py` (`mutate`, `create_initial_population`, `select_parents`, `one_point_crossover`, `create_next_generation`), `experiment.py:run_experiment`, `oracle.py:TapeOracle`, `reproducibility.py:set_seed`, and the saved `config.json` files. The scientific implementations are identical between audited `main` and the current working branch.

1. Seed Python, NumPy and PyTorch **before constructing the oracle**. Each run uses a fresh oracle instance. Enable strict deterministic Torch operations, deterministic cuDNN, disabled cuDNN benchmarking and the recorded cuBLAS workspace setting. CPU float32 is used for these experiments.
2. Score the exact experimental WT **alone** to obtain the fixed parent-eligibility threshold. The model is fixed throughout; neither model is trained during the GA.
3. Initialize generation 0 with the WT plus 99 **unique single-residue mutants of that WT**, using a local `random.Random(run_seed)` and child seeds drawn inclusively from 0 to 1,000,000. This remains single-mutation initialization for mutation-count 5 and 10 runs and for ESM runs. Score all 100 members and initialize the run-wide seen-sequence set.
4. For each update, use generation-local seed `run_seed * 1000 + previous_generation + 1`; thus seed 1 uses 1001–1010. Select the current highest-fitness individual as the single elite. Ties follow existing list order.
5. Keep candidates whose saved fitness is **at least the singleton WT score**. Sort descending with stable ties; retain `max(1, ceil(number_eligible * top_fraction))`. **20% and 50% refer to the eligible pool, not all 100 members.** Select parents uniformly from this retained set, not fitness-proportionally. No eligible parent raises an error; every saved population has at least one eligible candidate.
6. If crossover is ON and there are at least two retained parents, sample two distinct parent sequences and one uniformly sampled internal cut in `[1, length−1]`. The child is parent A's prefix plus parent B's suffix. This is one-point crossover, not uniform per-residue crossover. OFF or a one-parent pool copies parent A.
7. Mutate the proposed child using the requested count and a child-local seed. Both methods sample distinct positions without replacement. Random selects a uniformly random alternative from 19 amino acids; ESM selects the highest eligible masked-model logit, as detailed below.
8. Reject a child if its exact sequence was already evaluated during the run or accepted earlier in this generation. Rejection does not mean low fitness. Continue until **99 unique, previously unseen children** are accepted; then score them. Update the run-wide seen set.
9. Retain the elite with its stored score and add the 99 scored children, sorted by descending score. `medium_count=0` in all final runs, so no medium/diversity survivor is retained and all 99 children enter, including those below WT. This explains why population mean may fall while maximum fitness does not.
10. Save generation 0 and ten updates: **11 populations per run**, 1,100 saved rows, 100 members per population. The elite may legitimately reappear across generations; duplicate rejection applies to newly proposed children, not elite retention.

Independent saved-data checks verified 66 generation-0 populations, 660 elite transitions and 65,340 newly accepted children against the run-wide seen set. No cross-generation duplicate child violation was found. Maximum fitness is nondecreasing because an unchanged elite is retained; mean fitness, novelty and diversity need not be monotonic.

## 2. Exact parameter choices and model identity

| Parameter | Final setting |
|---|---|
| Proteins | Pab1 experimental construct, 75 residues; AMIE experimental construct, 341 residues |
| Population | 100 |
| Updates / recorded generations | 10 / 0–10 inclusive |
| Independent run seeds | 1, 2, 3 |
| Initialization | WT + 99 unique single mutants, identical across paired methods/settings |
| Mutation comparison | Counts 1, 5, 10; crossover ON; top fraction 0.50 |
| Crossover comparison | ON vs OFF; mutation count 1; top fraction 0.50 |
| Selection comparison | 0.50 vs 0.20 of WT-or-better candidates; mutation count 1; crossover ON |
| Elite / medium survivors | 1 / 0 |
| Accepted new children per update | 99 |
| Sequence alphabet | `ACDEFGHIKLMNPQRSTVWY` |
| Score | Raw, unnormalized TAPE oracle output; no new scoring in this audit |
| Oracle inference | CPU, float32, eval, no-grad; batch size 32, WT batch size 1 |
| ESM | `facebook/esm2_t30_150M_UR50D`, revision `a695f6045e2e32885fa60af20c13cb35398ce30c` |
| ESM inference | CPU, float32, eager attention, eval, inference mode; sequential single masks |
| Across-seed spread | Descriptive SD with denominator 3 (`ddof=0`) |

The final requested matrix has 60 unique runs: 36 mutation runs plus 12 crossover-OFF runs plus 12 selection-20% runs. ON/50% controls are reused. Six supplementary Random mutation-3 runs bring the canonical audited total to 66. Six exact Random mutation-1 reference reruns bring physical saved directories to 72; they are **not six additional replicates**.

Exact WT sequences are in [inputs/wildtype_sequences.fasta](inputs/wildtype_sequences.fasta). All 72 saved configurations match the runner constants and this FASTA. The experiment uses the provided Pab1 construct, not the different WT bundled with the oracle. Construct identity is verified; this is not a claim of full canonical protein identity or independent biological appropriateness.

The oracle class is `tape.ProteinBertForValuePrediction` with `TAPETokenizer(iupac)`. Saved loading records contain no missing keys, unexpected keys or loading errors. Existing checkpoint bytes were hash-verified without loading models:

| Protein | Weight file | SHA-256 |
|---|---|---|
| Pab1 | `objectives/oracles/Pab1/pytorch_model.bin` | `e5b43521c5fc3a093d58fb9b46bd7958b7d53683f9aa0dc1c948819e41e3849e` |
| AMIE | `objectives/oracles/AMIE/pytorch_model.bin` | `9951e20d804c5b2789cb1de93df080005c3ac6a5fb38861d0fedc69ba1e5a6f4` |

Both oracle `config.json` files have SHA-256 `2ad045b0eb10a80ce747a92ae7722f45be305be863deab66dcdcf74aee08b34e`. The complete ESM five-file identity is in [checkpoint.json](esm_validation/esm2_150m_20260908/checkpoint.json).

**WT plot lines and parent thresholds:** Pab1 **0.842862606048584**; AMIE **0.22420266270637512**. Pab1 WT in the initial population batch is 0.8428624868392944, approximately 1.19 × 10⁻⁷ lower. This known batch-shape floating-point difference is repeated exactly; WT itself can fall just below the singleton threshold in the initial batch. Do not silently change the threshold or substitute the batched value in final figures.

## 3. Random versus ESM fairness and exact ESM logic

For each matched protein/count/seed, ordered generation-0 sequences **and scores** are exactly equal. Population size, updates, elite, parent rules, crossover, duplicate rejection, WT and oracle match. Operator comparisons differ only in their requested crossover or top-fraction setting; within each mutation strategy their runtime configurations also match.

ESM does **not** choose mutation positions. Both operators call `rng.sample(range(sequence_length), mutation_count)` before replacement, using the same local-seed interface. For the same sequence length, mutation count and mutation seed, the selected positions and order match. After replacement and duplicate rejection, the evolving populations and later realized proposals can diverge; a shared run seed is not a guarantee of identical downstream parents, positions or attempts across methods.

At each sampled position, ESM masks that residue in the **current evolving child**, applies the pinned CPU model, removes the original residue and every noncanonical/special token from consideration, and chooses the largest eligible logit. Exact ties follow `ACDEFGHIKLMNPQRSTVWY` order. Later masks see earlier substitutions. There is no simultaneous multi-mask prediction, random replacement draw, beam search, residue-position optimization, oracle look-ahead or ESM fine-tuning.

Top-1 means **highest ESM logit among the 19 eligible amino acids**, not the amino acid giving the best oracle fitness. Logged replacement probabilities are softmax-renormalized over those 19; full-vocabulary probabilities are recorded separately. Neither is a calibrated probability of improved biological fitness.

Each selected site changes relative to the incoming child; the mutation count is not the resulting Hamming distance from WT. A replacement may restore a WT residue if the incoming child differs there. Crossover can also change WT distance. ESM preserves the caller's Torch CPU RNG state during construction and does not consume replacement RNG draws.

The final audit checked 107,698 saved mutation events for position sampling, sequential context, eligible logits, top-1 replacement and output sequence consistency. This verifies recorded predictions and decisions; it does not independently rerun ESM inference. Cross-strategy environment differences are disclosed above and in `FINAL_AUDIT_REPORT.md`.

## 4. Reproducibility evidence and boundaries

The recorded seeding policy is applied before model construction. Explicit GA-local streams retain their defined seeds; helpers without an explicit seed use the seeded global Python stream. Eval/no-grad settings prevent dropout and training updates in the oracle. ESM uses eval/inference mode. Membership-only sets do not reorder populations. Source hashes and historical Git versions establish the code provenance of saved runs despite later path-only repository cleanup.

Read-only evidence checked now:

- Previously completed independent Pab1 Random mutation-1 seed-1 runs have byte-identical `populations.csv` and `summary.csv` across generations 0–10. Location: `reproducibility_tests/pab1_mutation1_seed1_20260908/`.
- The two saved ESM operator repeat JSON files are exactly equal for 18 protein/count/seed cases. Location: `esm_validation/esm_operator_20260908/validation/`; 192 recorded residue events across the two repetitions.
- Six refreshed Random references match their earlier reproducible population and summary bytes and are counted once.
- The existing ESM/operator analysis validation records report exact GA replays using saved oracle values. These are prior saved-data replay evidence, not new experiments executed by this audit.
- Saved configs, completion hashes, local model hashes, all approved artifact hashes and all generation metrics passed the `main` read-only verifier.

This supports repeatability in the recorded source/weights/runtime/hardware conditions. It does **not** establish bit identity across platforms, package versions, devices or different batching. A complete fresh independently repeated ESM GA matrix was not performed here; no such claim should appear in the presentation. Historical summary-only runs do not supply evidence for final conclusions.

## 5. Metric definitions

For each seed and generation, let the 100 stored sequence scores be `f_i`, sequences `s_i`, and experimental WT `w`:

- **Maximum fitness:** `max_i f_i`, the maximum in that seed's current population. The plotted line is the average of three such maxima, not the single largest score across all seeds.
- **Population mean fitness:** `sum_i f_i / 100` in saved population order; includes the elite and all children, even children below WT.
- **Novelty:** `sum_i Hamming(s_i, w) / 100`; raw residue mismatch count, not normalized by length and not a count of previously unseen sequences.
- **Diversity:** `sum_(i<j) Hamming(s_i, s_j) / 4950`; all unordered non-self pairs within one actual population, including the elite.
- **Seed mean:** `(x_1 + x_2 + x_3) / 3` for any of the four per-seed metrics.
- **Descriptive seed SD:** `sqrt(sum_s (x_s − mean)^2 / 3)`; NumPy `std(ddof=0)` / `statistics.pstdev`. No Bessel correction, standard-error scaling, confidence interval or pooling of 300 sequences across seeds.
- **Shaded band:** mean minus SD to mean plus SD at each generation. Band overlap is not a statistical significance test.

The independent checker reproduced all 2,904 canonical per-run metric values exactly from saved populations (maximum absolute discrepancy 0), and verified 1,936 aggregate means/SDs using `statistics.mean/pstdev` within relative tolerance 1e-14 and absolute tolerance 1e-15. The repository audit additionally cross-checks diversity using direct pairwise comparisons and a per-column residue-count identity.

## 6. Final numbers for the report

All tables below describe **generation 10**, seeds 1–3, mean ± descriptive SD (`ddof=0`). Six decimals are the agreed presentation rounding, not additional measurement precision. The exact stored floating-point values are in [`canonical_final_summary.csv`](results/final_audit_20260909/canonical_final_summary.csv); all generation values are in [`canonical_generation_summary.csv`](results/final_audit_20260909/canonical_generation_summary.csv). Do not recalculate a difference from already-rounded table cells.

### Maximum and population mean fitness

| Protein | Method | Mutation | Crossover | Selection | Maximum mean ± SD | Population mean ± SD |
|---|---|---|---|---|---|---|
| Pab1 | Random | 1 | ON | 50% | 1.271734 ± 0.084090 | 0.805327 ± 0.032422 |
| Pab1 | Random | 5 | ON | 50% | 0.977614 ± 0.031836 | 0.328321 ± 0.131707 |
| Pab1 | Random | 10 | ON | 50% | 0.948457 ± 0.022396 | 0.151201 ± 0.016062 |
| Pab1 | Random | 1 | OFF | 50% | 1.155272 ± 0.047113 | 0.815732 ± 0.036315 |
| Pab1 | Random | 1 | ON | 20% | 1.381882 ± 0.146606 | 0.905753 ± 0.052137 |
| Pab1 | ESM | 1 | ON | 50% | 1.288240 ± 0.042301 | 0.995280 ± 0.016996 |
| Pab1 | ESM | 5 | ON | 50% | 1.153801 ± 0.081446 | 0.755933 ± 0.029281 |
| Pab1 | ESM | 10 | ON | 50% | 1.059802 ± 0.047984 | 0.650722 ± 0.049056 |
| Pab1 | ESM | 1 | OFF | 50% | 1.297371 ± 0.087380 | 0.989149 ± 0.023304 |
| Pab1 | ESM | 1 | ON | 20% | 1.447789 ± 0.072167 | 1.094333 ± 0.053876 |
| AMIE | Random | 1 | ON | 50% | 0.250816 ± 0.004077 | -0.151193 ± 0.080645 |
| AMIE | Random | 5 | ON | 50% | 0.238037 ± 0.002871 | -1.402590 ± 0.172359 |
| AMIE | Random | 10 | ON | 50% | 0.231696 ± 0.001398 | -3.013434 ± 0.089926 |
| AMIE | Random | 1 | OFF | 50% | 0.245769 ± 0.001495 | -0.090975 ± 0.078687 |
| AMIE | Random | 1 | ON | 20% | 0.256573 ± 0.002944 | -0.167932 ± 0.113994 |
| AMIE | ESM | 1 | ON | 50% | 0.256466 ± 0.003956 | 0.016559 ± 0.104877 |
| AMIE | ESM | 5 | ON | 50% | 0.250677 ± 0.006496 | -0.705100 ± 0.078585 |
| AMIE | ESM | 10 | ON | 50% | 0.234610 ± 0.002728 | -1.920954 ± 0.115239 |
| AMIE | ESM | 1 | OFF | 50% | 0.252051 ± 0.001872 | -0.011040 ± 0.082065 |
| AMIE | ESM | 1 | ON | 20% | 0.263689 ± 0.002645 | 0.004196 ± 0.072148 |

### Novelty and diversity for the same final settings

| Protein | Method | Mutation / crossover / selection | Novelty mean ± SD | Diversity mean ± SD |
|---|---|---|---|---|
| Pab1 | Random | 1 / ON / 50% | 8.810000 ± 0.657622 | 11.311582 ± 1.133576 |
| Pab1 | Random | 5 / ON / 50% | 13.916667 ± 8.340761 | 13.471111 ± 5.540718 |
| Pab1 | Random | 10 / ON / 50% | 10.756667 ± 0.026247 | 18.437710 ± 0.015423 |
| Pab1 | Random | 1 / OFF / 50% | 9.590000 ± 0.306920 | 12.107811 ± 1.504817 |
| Pab1 | Random | 1 / ON / 20% | 9.380000 ± 0.822841 | 8.235758 ± 0.703666 |
| Pab1 | ESM | 1 / ON / 50% | 9.963333 ± 1.185196 | 12.058519 ± 1.309513 |
| Pab1 | ESM | 5 / ON / 50% | 29.080000 ± 3.024577 | 30.643434 ± 3.590129 |
| Pab1 | ESM | 10 / ON / 50% | 35.773333 ± 2.600081 | 32.254007 ± 2.935253 |
| Pab1 | ESM | 1 / OFF / 50% | 9.586667 ± 0.295785 | 10.707542 ± 0.907224 |
| Pab1 | ESM | 1 / ON / 20% | 10.493333 ± 0.804667 | 8.825791 ± 0.994618 |
| AMIE | Random | 1 / ON / 50% | 10.633333 ± 1.037893 | 13.893603 ± 1.529389 |
| AMIE | Random | 5 / ON / 50% | 15.320000 ± 2.244207 | 12.370370 ± 0.250509 |
| AMIE | Random | 10 / ON / 50% | 10.883333 ± 0.004714 | 19.500337 ± 0.006334 |
| AMIE | Random | 1 / OFF / 50% | 9.306667 ± 0.788092 | 11.293603 ± 1.356638 |
| AMIE | Random | 1 / ON / 20% | 12.043333 ± 1.095820 | 10.744377 ± 1.624411 |
| AMIE | ESM | 1 / ON / 50% | 12.756667 ± 0.659512 | 15.919865 ± 1.105203 |
| AMIE | ESM | 5 / ON / 50% | 30.956667 ± 5.052592 | 26.449697 ± 6.873898 |
| AMIE | ESM | 10 / ON / 50% | 14.113333 ± 4.579711 | 19.261751 ± 0.010888 |
| AMIE | ESM | 1 / OFF / 50% | 9.596667 ± 0.443120 | 13.083704 ± 0.428632 |
| AMIE | ESM | 1 / ON / 20% | 14.566667 ± 1.076176 | 12.083502 ± 1.429218 |

### Matched differences and seed-level direction

Differences use full-precision means. Wins/ties/losses compare the three matching seeds, not independent significance tests.

| Experiment | Protein | Method | Direction | Δ maximum | Δ population mean | Δ diversity | Seed wins/ties/losses |
|---|---|---|---|---|---|---|---|
| Crossover | Pab1 | Random | ON minus OFF | +0.116462 | -0.010406 | -0.796229 | 3/0/0 |
| Selection | Pab1 | Random | 20% minus 50% | +0.110147 | +0.100426 | -3.075825 | 2/0/1 |
| Crossover | Pab1 | ESM | ON minus OFF | -0.009131 | +0.006130 | +1.350976 | 1/0/2 |
| Selection | Pab1 | ESM | 20% minus 50% | +0.159550 | +0.099053 | -3.232727 | 3/0/0 |
| Crossover | AMIE | Random | ON minus OFF | +0.005046 | -0.060218 | +2.600000 | 3/0/0 |
| Selection | AMIE | Random | 20% minus 50% | +0.005757 | -0.016739 | -3.149226 | 3/0/0 |
| Crossover | AMIE | ESM | ON minus OFF | +0.004415 | +0.027599 | +2.836162 | 2/0/1 |
| Selection | AMIE | ESM | 20% minus 50% | +0.007223 | -0.012363 | -3.836364 | 3/0/0 |

| Protein | Mutation | ESM − Random maximum | ESM − Random population mean | Seed max wins/ties/losses |
|---|---|---|---|---|
| Pab1 | 1 | +0.016505 | +0.189953 | 2/0/1 |
| Pab1 | 5 | +0.176187 | +0.427612 | 3/0/0 |
| Pab1 | 10 | +0.111346 | +0.499521 | 3/0/0 |
| AMIE | 1 | +0.005650 | +0.167752 | 3/0/0 |
| AMIE | 5 | +0.012640 | +0.697490 | 3/0/0 |
| AMIE | 10 | +0.002914 | +1.092480 | 1/2/0 |

### Best tested configuration

By **mean final maximum fitness**, mutation **1 / crossover ON / selection 20%** is best among all audited settings for each protein and strategy, including the supplementary Random mutation-3 setting. This is a result of the tested design, not an optimization guarantee or a full factorial search.

| Protein | Method | Mean maximum ± SD | Worst-seed final maximum |
|---|---|---|---|
| Pab1 | Random | 1.381882 ± 0.146606 | 1.197348 |
| Pab1 | ESM | 1.447789 ± 0.072167 | 1.353761 |
| AMIE | Random | 0.256573 ± 0.002944 | 0.252442 |
| AMIE | ESM | 0.263689 ± 0.002645 | 0.260127 |

### Highest individual scores — keep the scope explicit

These are individual scores, not means. The following values are transcribed at saved CSV precision.

| Scope | Protein | Method | Mutation / crossover / selection | Seed | First generation | Highest individual score |
|---|---|---|---|---|---|---|
| All audited incl. Random 3 | Pab1 | Random | 3 / ON / 50% | 2 | 8 | 1.744896411895752 |
| Final 1/5/10 + operators | Pab1 | Random | 1 / ON / 20% | 2 | 8 | 1.5560046434402466 |
| Final 1/5/10 + operators | Pab1 | ESM | 1 / ON / 20% | 3 | 10 | 1.5291699171066284 |
| Final 1/5/10 + operators | AMIE | Random | 1 / ON / 20% | 3 | 10 | 0.2590939998626709 |
| Final 1/5/10 + operators | AMIE | ESM | 1 / ON / 20% | 2 | 10 | 0.26645681262016296 |

Exact winning sequences and raw run paths are in [`highest_individuals_by_scope.csv`](results/final_audit_20260909/highest_individuals_by_scope.csv). AMIE Random, AMIE ESM and Pab1 ESM have the same highest individual in both scopes. Pab1 Random differs: 1.5560046434402466 within the final comparison, but 1.744896411895752 when supplementary mutation 3 is included. Consequently, **ESM's better average does not mean ESM produced the highest individual Pab1 score**.

### Supplementary Random mutation 3 — audited, outside the final 12 figures

No ESM mutation-3 result exists. These two rows are supplied only for scope transparency and the all-audited record, not to replace the final 1/5/10 comparison.

| Protein | Maximum mean ± SD | Population mean ± SD | Novelty mean ± SD | Diversity mean ± SD |
|---|---|---|---|---|
| AMIE | 0.241205 ± 0.003853 | -0.875141 ± 0.096110 | 19.210000 ± 5.325041 | 13.369966 ± 1.321276 |
| Pab1 | 1.271315 ± 0.336009 | 0.544032 ± 0.030895 | 15.653333 ± 1.315582 | 16.916498 ± 2.535095 |

## 7. Defensible biological and scientific interpretation

The experiment compares **search behavior under fixed predictive fitness models**. ESM provides a different amino-acid replacement rule; it does not select advantageous positions or use the TAPE oracle to choose the replacement. The observed advantage is therefore consistent with improved replacement proposals for this search setup, but does not prove why those substitutions work biologically.

Mutation 1 yields the highest mean final maximum among mutation counts 1/5/10 for both proteins and strategies under ON/50% controls. A plausible explanation is that smaller changes preserve more of a useful sequence context while larger changes disrupt it. This study does not test folding, stability, activity, causal mechanisms or epistasis directly; that explanation is a hypothesis, not a demonstrated mechanism. Five or ten changes also represent different fractions of the 75- and 341-residue constructs.

Crossover helps Random's final maximum in all six matched seeds across the two proteins. ESM is mixed: Pab1 has a slightly higher mean maximum with OFF, whereas AMIE favors ON on average. Do not claim crossover universally improves every metric: Random population-mean fitness is actually higher with OFF in both proteins.

Selection 20% improves mean final maximum in all four protein/strategy groups and reduces final diversity in all four. It raises Pab1 population-mean fitness but slightly lowers AMIE population mean for both strategies. Thus stronger selection improves the best-candidate objective here, not every measure of population quality; Pab1 Random also has one seed whose final maximum is lower with 20%.

Higher novelty means farther from WT, and higher diversity means a more spread-out population. Neither is automatically a better protein or a better search outcome. Use them to characterize exploration alongside fitness, not to declare success on their own. Avoid direct comparison of raw oracle scores or unnormalized Hamming distances between Pab1 and AMIE.

Limitations to state: three seeds, two supplied constructs, ten updates, one fixed oracle per task, one ESM checkpoint and a deterministic top-1 policy; no wet-lab validation; no statistical significance claim; no independently established oracle accuracy on the evolved sequences; no full factorial mutation × crossover × selection design; no off/20% interaction test or mutation-5/10 operator ablations; unequal computational cost of Random and ESM, not a time-matched benchmark; reproducibility limited to the recorded environment. Optimizing a predictor can exploit predictor error, so predicted gains require external validation before biological claims.

## 8. Exact figures and tables to use

### The 12 separate report graphs

Use the PNG for review and the same-stem vector PDF for report insertion when supported. Each line is the mean of per-seed population maxima and each band is ±1 descriptive SD. All 308 plotted points and bands reconcile to the canonical source; WT values agree with saved configurations. Filename protein/method/factor mappings, source filters and PDF labels were checked; no Random/ESM, Pab1/AMIE, ON/OFF or 20%/50% swaps were found. Visual review of all PNG/PDF exports from their creation remains valid because their saved output hashes still match.

**All 12 use exactly these source CSVs:**

- Mean/SD trajectories: `results/final_audit_20260909/canonical_generation_summary.csv`, columns `max_fitness_mean`, `max_fitness_sd_ddof0`, generations 0–10.
- WT and individual-seed validation: `results/final_audit_20260909/canonical_per_run_generation_metrics.csv`, columns `wt_fitness` and `max_fitness`.
- Endpoints: `results/final_audit_20260909/canonical_final_summary.csv`.

The exact raw source runs and source row numbers for every plotted point are in `report_figures/PLOTTED_VALUES.csv`. The table below supplies the per-graph filters and endpoints; controls not varied are fixed as shown.

| Figure files | Source CSV filters | Generation-10 line endpoints ± SD |
|---|---|---|
| [01_Pab1_Random_Mutation.png](report_figures/01_Pab1_Random_Mutation.png)<br>[PDF](report_figures/01_Pab1_Random_Mutation.pdf) | Pab1; Random; mutation 1/5/10; ON; 50% | m1: 1.271734 ± 0.084090; m5: 0.977614 ± 0.031836; m10: 0.948457 ± 0.022396 |
| [02_AMIE_Random_Mutation.png](report_figures/02_AMIE_Random_Mutation.png)<br>[PDF](report_figures/02_AMIE_Random_Mutation.pdf) | AMIE; Random; mutation 1/5/10; ON; 50% | m1: 0.250816 ± 0.004077; m5: 0.238037 ± 0.002871; m10: 0.231696 ± 0.001398 |
| [03_Pab1_ESM_Mutation.png](report_figures/03_Pab1_ESM_Mutation.png)<br>[PDF](report_figures/03_Pab1_ESM_Mutation.pdf) | Pab1; ESM; mutation 1/5/10; ON; 50% | m1: 1.288240 ± 0.042301; m5: 1.153801 ± 0.081446; m10: 1.059802 ± 0.047984 |
| [04_AMIE_ESM_Mutation.png](report_figures/04_AMIE_ESM_Mutation.png)<br>[PDF](report_figures/04_AMIE_ESM_Mutation.pdf) | AMIE; ESM; mutation 1/5/10; ON; 50% | m1: 0.256466 ± 0.003956; m5: 0.250677 ± 0.006496; m10: 0.234610 ± 0.002728 |
| [05_Pab1_Random_Crossover.png](report_figures/05_Pab1_Random_Crossover.png)<br>[PDF](report_figures/05_Pab1_Random_Crossover.pdf) | Pab1; Random; mutation 1; ON/OFF; 50% | ON: 1.271734 ± 0.084090; OFF: 1.155272 ± 0.047113 |
| [06_AMIE_Random_Crossover.png](report_figures/06_AMIE_Random_Crossover.png)<br>[PDF](report_figures/06_AMIE_Random_Crossover.pdf) | AMIE; Random; mutation 1; ON/OFF; 50% | ON: 0.250816 ± 0.004077; OFF: 0.245769 ± 0.001495 |
| [07_Pab1_ESM_Crossover.png](report_figures/07_Pab1_ESM_Crossover.png)<br>[PDF](report_figures/07_Pab1_ESM_Crossover.pdf) | Pab1; ESM; mutation 1; ON/OFF; 50% | ON: 1.288240 ± 0.042301; OFF: 1.297371 ± 0.087380 |
| [08_AMIE_ESM_Crossover.png](report_figures/08_AMIE_ESM_Crossover.png)<br>[PDF](report_figures/08_AMIE_ESM_Crossover.pdf) | AMIE; ESM; mutation 1; ON/OFF; 50% | ON: 0.256466 ± 0.003956; OFF: 0.252051 ± 0.001872 |
| [09_Pab1_Random_Selection.png](report_figures/09_Pab1_Random_Selection.png)<br>[PDF](report_figures/09_Pab1_Random_Selection.pdf) | Pab1; Random; mutation 1; ON; 50%/20% | 50%: 1.271734 ± 0.084090; 20%: 1.381882 ± 0.146606 |
| [10_AMIE_Random_Selection.png](report_figures/10_AMIE_Random_Selection.png)<br>[PDF](report_figures/10_AMIE_Random_Selection.pdf) | AMIE; Random; mutation 1; ON; 50%/20% | 50%: 0.250816 ± 0.004077; 20%: 0.256573 ± 0.002944 |
| [11_Pab1_ESM_Selection.png](report_figures/11_Pab1_ESM_Selection.png)<br>[PDF](report_figures/11_Pab1_ESM_Selection.pdf) | Pab1; ESM; mutation 1; ON; 50%/20% | 50%: 1.288240 ± 0.042301; 20%: 1.447789 ± 0.072167 |
| [12_AMIE_ESM_Selection.png](report_figures/12_AMIE_ESM_Selection.png)<br>[PDF](report_figures/12_AMIE_ESM_Selection.pdf) | AMIE; ESM; mutation 1; ON; 50%/20% | 50%: 0.256466 ± 0.003956; 20%: 0.263689 ± 0.002645 |

All six Pab1 report plots share y-range 0.80–1.62; all six AMIE plots share 0.220–0.270. Every x-axis uses generations 0–10. These intentionally focused y-scales are explicitly labelled as not starting at zero. Fonts, dimensions, line conventions and colour choices are consistent. WT is the grey dotted reference.

**Availability warning:** `report_figures/` is an untracked local derived export set, not included in current `main` and not part of the original 58-artifact allowlist. Its three source CSV hashes match that allowlist and its output hashes match `report_figures/VALIDATION.json`. Its scientific content passes this review; its Git handover is incomplete. [GRAPH_INDEX.md](report_figures/GRAPH_INDEX.md) and [VALIDATION.json](report_figures/VALIDATION.json) must accompany the figures when they are delivered.

### Approved figures already on `main`

- `results/final_audit_20260909/approved/esm/{Pab1,AMIE}_mutation{1,5,10}_random_vs_esm.{png,pdf}`: six multi-panel figures, including maximum, population mean, novelty and diversity; sourced from `approved/esm/generation_summary.csv`.
- `results/final_audit_20260909/approved/operators/crossover_max_fitness.{png,pdf}`: four panels; source `approved/operators/generation_summary.csv`, filter `comparison=crossover`.
- `results/final_audit_20260909/approved/operators/selection_max_fitness.{png,pdf}`: four panels; the same operator CSV, filter `comparison=selection`.
- `approved/random510/{Pab1,AMIE}_trajectories.{png,pdf}` is valid for supplementary Random 5/10 exploration, sourced from `approved/random510/generation_summary.csv`, but it lacks mutation 1 and is not a substitute for the final mutation-range graph.

These existing files match the final allowlist hashes. Their plotting helpers use the matching task/method/factor filters, seed means, `ddof=0` SD bands and configured WT thresholds where plotted. They offer extra metrics beyond the 12 maximum-fitness report figures; do not confuse a population-mean panel with a maximum panel.

### Authoritative tables

| Use | Exact path |
|---|---|
| Main narrative and compact generation-10 comparison | [`results/final_audit_20260909/FINAL_RESULTS_SUMMARY.md`](results/final_audit_20260909/FINAL_RESULTS_SUMMARY.md) |
| Full-precision final metrics, including supplementary mutation 3 | [`results/final_audit_20260909/canonical_final_summary.csv`](results/final_audit_20260909/canonical_final_summary.csv) |
| Per-seed endpoints and scope checks | [`results/final_audit_20260909/canonical_final_per_seed.csv`](results/final_audit_20260909/canonical_final_per_seed.csv) |
| All trajectory means and SDs | [`results/final_audit_20260909/canonical_generation_summary.csv`](results/final_audit_20260909/canonical_generation_summary.csv) |
| Per-seed trajectory metrics and WT | [`results/final_audit_20260909/canonical_per_run_generation_metrics.csv`](results/final_audit_20260909/canonical_per_run_generation_metrics.csv) |
| Compact matched main-report values | [`results/final_audit_20260909/compact_final_results.csv`](results/final_audit_20260909/compact_final_results.csv) |
| Best tested settings | [`results/final_audit_20260909/best_tested_configurations.csv`](results/final_audit_20260909/best_tested_configurations.csv) |
| Highest individuals with explicit scope and sequence | [`results/final_audit_20260909/highest_individuals_by_scope.csv`](results/final_audit_20260909/highest_individuals_by_scope.csv) |
| Population-mean companion tables | `approved/esm/{Pab1,AMIE}_compact_mean_fitness.csv` and `approved/operators/{crossover,selection}_{Pab1,AMIE}_compact_mean_fitness.csv`, under `results/final_audit_20260909/` |
| Approval and raw-file provenance | [`results/final_audit_20260909/recommended_sources.json`](results/final_audit_20260909/recommended_sources.json), [`run_inventory.csv`](results/final_audit_20260909/run_inventory.csv), [`exact_files_audited.csv`](results/final_audit_20260909/exact_files_audited.csv) |

Do not use legacy report tables just because their filenames resemble these. Apply the explicit allowlist and canonical source mapping.

### Excluded / stale graphs and numbers

1. All 30 historical `results/*.csv` summaries and all figures in `docs/legacy/figures/` are excluded from final scientific conclusions. The legacy mutation-1/3, crossover, selection and diversity figures are not updated reproducible results.
2. `results/reproducible_mutations_20260908/analysis/fitness_trajectories.png` and `.pdf` overlay historical and reproducible curves. They are excluded even though the containing directory is named reproducible.
3. `results/final_audit_20260909/excluded_rebuilds/` is audit-only evidence. Four duplicate artifacts were removed in the cleanup; historical paths in the unchanged audit resolve through provenance. Do not restore them as report figures.
4. `approved/random13/fitness_trajectories_reproducible_only.{png,pdf}` and its novelty/diversity companion are reproducible-only and valid for the supplementary Random-3 audit, but outside the user's final 1/5/10 report set. Their content is not false; their comparison is out of scope for these 12 figures.
5. Historical comparison/diagnostic CSVs and archival reports are not sources for final claims. Consult [`do_not_use_for_final_results.csv`](results/final_audit_20260909/do_not_use_for_final_results.csv) for the exact excluded-file inventory and [`docs/legacy/README.md`](docs/legacy/README.md) for relocated paths.
6. Download/Desktop copies not linked to a verified manifest are not source-of-truth artifacts. Use the exact local report files and approved repository paths listed above.

## 9. README, commands and fresh-clone handover

The scientific claims in [`main`'s README](https://github.com/AhmedAli58/protein-fitness-ga/blob/52ed741f6450591a484d495690045f5156d2de65/README.md) match the approved data: mutation 1/5/10, operator controls, 100 members, one elite, seeds 1–3, descriptive SD and predicted-fitness limitations. It correctly identifies the approved result locations. It does not yet contain the full generation-by-generation explanation, WT-construct context or self-contained setup now present on the other branch.

The three documented experiment commands use current `experiments/` paths and appropriate argument names. All seven active entry-point help checks pass in the lightweight test suite. The mutation command explicitly overrides the legacy `run_mutation3.py` default with `--mutation-count 1`; users must also supply 5 or 10 explicitly for those conditions. Output paths must be new. These experiment commands were **reviewed, not executed**.

`main`'s direct-script analysis help works; the package/module form fails as described above. Its read-only audit works with the existing complete environment and model files. The original checkout's `pip check` passes, but that is not a fresh-environment installation test. No new installation was attempted because `main` lacks a complete bootstrap specification.

The `main` oracle helper uses `wget`/`unzip` without the newer archive/extracted-file verification or clean existing-destination refusal. Archived ESM setup instructions constrain an already-installed environment; the optional validation driver includes Apple MPS. Those files preserve prior setup evidence, but they do not replace a clear CPU-only fresh-clone path for a supervisor. Use a full clone with historical commits for provenance checks; a source ZIP or a shallow clone missing those commits is insufficient.

The existing [SUBMISSION_READINESS.md](SUBMISSION_READINESS.md) belongs to `fix/submission-readiness`, not audited `main`. It explicitly records that no merge/push was performed. Its R1–R5 fixes should be reviewed and integrated as a separate delivery action; a readiness statement on that branch does not certify the published `main` revision.

## 10. Source-of-truth presentation narrative

### What Ahmed should say: overall method

> I used a genetic algorithm to search for sequences with higher predicted fitness for two supplied protein constructs. Every run starts with the same seeded WT-plus-single-mutant population for its matched comparison. I change one search factor at a time, keep one elite, reject previously evaluated children and compare three seeds. TAPE scores every sequence; ESM only changes how the replacement amino acid is chosen.

### What Ahmed should say: mutation range, Random

> I compared 1, 5 and 10 substitutions per proposed child while keeping crossover on and selecting the top 50% of WT-or-better candidates as the parent pool. Mutation 1 gave the highest average final maximum for both proteins. Larger mutation counts did not help the best-candidate objective in this setup; this does not show that many substitutions are always biologically harmful.

### What Ahmed should say: mutation range, ESM and Random comparison

> ESM still uses random mutation positions. At each selected position it chooses the highest-scoring eligible amino acid from a masked ESM prediction, applying multiple substitutions sequentially. ESM had higher average final maximum and population-mean predicted fitness in all six protein-by-mutation settings, but mutation 1 remained best among 1, 5 and 10. These are averages over three seeds, not a win for every seed or proof of biological improvement.

### What Ahmed should say: crossover ON versus OFF

> With mutation 1 and selection 50% fixed, crossover on improved average final maximum fitness for Random in both proteins. ESM was mixed: Pab1 finished slightly higher with crossover off, whereas AMIE favored on. Crossover therefore helped some searches, but I cannot claim it always improves fitness or every population metric.

### What Ahmed should say: selection 50% versus 20%

> These percentages are fractions of the candidates scoring at least as well as WT, not fractions of the whole population. Keeping the top 20% improved average final maximum fitness in all four protein-and-strategy groups and reduced diversity. Pab1's population mean improved, but AMIE's decreased slightly, so the benefit is specific to finding a stronger best candidate.

### What Ahmed should say: best setting and highest individual

> Mutation 1, crossover on and selection 20% was the best tested setting by average final maximum in both proteins and strategies. That is different from the highest individual score: within the final comparison, Random Pab1 reached 1.556005, while ESM Pab1 reached 1.529170. The larger Random Pab1 score of 1.744896 belongs to supplementary mutation 3 and must be labelled with that broader scope.

### What Ahmed should say: reproducibility and limitations

> The saved populations, configurations, mutation logs, tables and plotted values have been reconciled, and the available independent repeat checks match. The scores are predictions from fixed models, not wet-lab measurements. The conclusions apply to these constructs, settings, seeds and runtime; more seeds, broader settings and biological validation would be needed for stronger claims.

### Why these design choices are defensible

The following distinguishes what the code implements from design rationale. A rationale is not proof that a choice was optimal; no contemporaneous rationale is invented where the repository only records a fixed choice.

| Choice | Practical rationale / honest answer |
|---|---|
| Fixed TAPE oracle for both mutation methods | Keeps the scoring objective constant so the replacement strategy can be compared. This does not establish oracle accuracy on evolved sequences. |
| Same seeded generation 0 | Removes different starting populations as an explanation for a paired comparison. Single-mutant initialization was retained even when later counts change. |
| Uniform distinct mutation positions for both methods | Isolates replacement-amino-acid logic as the intended treatment. ESM is not being evaluated as a position selector. |
| Exclude current amino acid | Ensures each selected site actually changes relative to the proposed child's input. |
| Sequential single-mask ESM, top-1 eligible replacement | Makes the proposal rule explicit, deterministic and auditable; each later decision uses the updated context. It was validated as the chosen policy, not proven superior to sampling or multi-mask alternatives. |
| Pinned ESM checkpoint/revision and file hashes | Identifies the exact validated model and avoids silent checkpoint drift. No evidence here establishes that 150M is the globally best model size. |
| CPU float32 / eval / deterministic settings | Matches the completed validated environment and avoids active dropout. It does not establish cross-device equivalence or runtime optimality. |
| WT threshold before fractional selection | Anchors parent eligibility to the reference predicted score. It does not filter children on fitness or guarantee mean population fitness above WT. |
| One unchanged elite | Preserves the best stored score while 99 children explore, explaining nondecreasing maxima. One elite is a fixed design choice, not an optimized hyperparameter. |
| One-point crossover and its ablation | Tests recombination under one explicit operator. It does not test uniform crossover or biological recombination mechanisms. |
| Global duplicate rejection | Avoids spending the accepted-child budget on exact previously evaluated sequences. It can increase proposal attempts and create finite-space limits. |
| Counts 1/5/10 and fractions 50%/20% | Provide a controlled small set of mutation intensities and selection pressures. The tested values are not a comprehensive search or a claimed optimum. |
| Population 100, ten updates, three seeds | Define a bounded, matched computational experiment. The repository does not demonstrate these values are statistically powered or optimal. Three seeds warrant descriptive language. |
| Maximum plus population mean | Separates best-candidate discovery from typical population quality; the metrics can move in different directions. |
| Novelty and diversity | Describe distance from WT and spread within the population without treating either as inherently beneficial. |
| `ddof=0` and mean ± SD | Describes dispersion of the three observed seed outcomes consistently with the approved audit. The band is not an inferential uncertainty interval. |
| Reused controls and deduplicated reruns | Preserves paired starting conditions and prevents inflating the apparent number of independent replicates. |
| One-factor operator comparisons | Makes individual factor changes interpretable at mutation 1. It leaves interactions and larger-count operator effects untested. |

## Audit execution and preservation evidence

Checks executed against the isolated `main` clone using the existing Python 3.12.12 project environment:

```sh
/path/to/existing/.venv/bin/python -B -m unittest discover -s tests -v
/path/to/existing/.venv/bin/python -B analysis_tools/final_results_audit.py --check-only
```

- **18 tests passed** in 15.041 seconds. They cover synthetic GA equivalence, seeded RNGs, oracle eval behavior using mocks, ESM top-1 selection, operator controls, entry-point help, historical source handling and WT/config identity.
- `--check-only` explicitly blocks GA/model execution and returned the following. It reads/hashes already-existing model files; no model inference occurs.

```json
{
  "status": "PASS",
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

An additional independent saved-CSV checker verified 2,904 per-run values, 1,936 aggregate values, 660 elite transitions, 65,340 new-child uniqueness constraints, saved repeat equality and all 308 report-plot rows. It checked each plotted mean, SD, lower/upper boundary, factor label/filter and WT against the canonical sources. All 24 existing report-image hashes match their export manifest; all 12 PDFs have the expected labels. No plots were regenerated for this check.

Exact-source file SHA-256 values used by all 12 local report graphs:

| Source CSV | SHA-256 |
|---|---|
| `results/final_audit_20260909/canonical_generation_summary.csv` | `d6dbed493b69cf12b44fc2a156bb86f0461f2b76c259de4b44c1f01136e60dae` |
| `results/final_audit_20260909/canonical_per_run_generation_metrics.csv` | `5a7c97d03b0c59c5403cb0828a0047a959f6df5f7464bc1b9d4d763dd8e0ac08` |
| `results/final_audit_20260909/canonical_final_summary.csv` | `6ef1309209d51afa9200687c42a96b11c322ddf88917ebe522646278ab449107` |

Preservation check: all **810 pre-existing files** under `results/`, `report_figures/`, `esm_validation/` and `reproducibility_tests/` retain identical SHA-256 hashes and modification timestamps. The original checkout remains on its original branch and `main` remains at the audited commit. No scientific results, code or README were changed by this audit.

**Final decision:** the saved scientific evidence and conservative report narrative pass. Current `main` still needs its existing handover fixes and the reviewed report-figure package integrated before the complete project can be called ready. This report therefore withholds the unconditional project-ready statement.
