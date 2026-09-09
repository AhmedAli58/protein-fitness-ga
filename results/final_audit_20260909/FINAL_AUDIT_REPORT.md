# Final reproducibility and results audit

**The approved final bundle passes all eight checks. The existing archive fails the historical-free figure check:** Random mutation-1/3 fitness_trajectories intentionally includes historical overlays. No accidental historical numeric contamination was found in the later Random-vs-ESM or operator comparisons. No GA run, oracle inference, ESM inference, model download or behavior change was performed.

| Check | Existing collection | Approved final bundle | Evidence |
|---|---|---|---|
| 1. Intended run configurations | PASS | PASS | 72 saved directories checked against the explicit requested matrix, WT, oracle hashes and deterministic settings. |
| 2. Fair matching of comparisons | PASS | PASS | Scientific settings/oracles and ordered generation 0 match; operator pairs have exact runtime equality. Cross-strategy environment caveats below are disclosed. |
| 3. Final metrics trace to reproducible populations | PASS | PASS | All 28 numeric result tables reconciled to raw populations; all final canonical metrics independently rebuilt. |
| 4. No historical data in final plots/tables | FAIL | PASS | The archived Random 1/3 fitness plot overlays historical curves. It is excluded and replaced with a clean figure. Later ESM/operator results contain no historical numeric input. |
| 5. Mean and descriptive SD, ddof=0 | PASS | PASS | All seed aggregates independently checked with statistics.mean/pstdev; exactly three seeds, never duplicate reruns. |
| 6. Consistent novelty/diversity definitions | PASS | PASS | Mean raw Hamming distance from WT; mean over 4,950 unordered non-self pairs. Direct pairwise and column-count calculations agree. |
| 7. Highest and worst-seed scores match raw populations | PASS | PASS | Every saved per-setting extreme matches raw data. The all-audited-scope Pab1 Random record is 1.744896, not the restricted-subset record 1.556005. |
| 8. Rebuild without GA or model inference | PASS | PASS | 33 existing artifacts rebuilt and compared; PNG/CSV bytes and all Markdown table rows match, PDF metadata dates excluded. GA/model entry points blocked. |

## Audited scope and exact sources

- 72 physical saved runs, 79,200 population rows. Six current-environment Random mutation-1 references are identical copies of earlier reproducible runs, leaving 66 unique configurations and 72,600 canonical population rows.
- Random mutation 1/3: results/reproducible_mutations_20260908/raw; Random 5/10: results/reproducible_mutations5_10_20260908/raw.
- ESM mutation 1/5/10: results/reproducible_esm_20260908/raw; crossover/selection variants and refreshed Random controls: results/reproducible_operators_20260909/raw.
- [run_inventory.csv](run_inventory.csv) names every exact configuration/population file and identifies canonical copies. [exact_files_audited.csv](exact_files_audited.csv) records paths and SHA-256 hashes. [recommended_sources.json](recommended_sources.json) is the final reporting allowlist.

## Findings and inconsistencies

1. **Historical overlay:** results/reproducible_mutations_20260908/analysis/fitness_trajectories.png and .pdf deliberately mix labeled historical and reproducible curves. Their presence in a reproducible-named directory makes them unsafe as final reproducible-only figures. The clean replacements are approved/random13/fitness_trajectories_reproducible_only.png and .pdf. The old files were preserved.
2. **Extreme-score scope:** prior operator-summary statements refer to mutation 1/5/10 plus operator variants. Across that subset the Pab1 Random maximum is 1.556005, selection 20%, seed 2. Across all now-audited sets, including Random mutation 3, the maximum is 1.744896, mutation 3, seed 2. Both subset values match raw populations; unqualified global wording should use the latter. The final summary makes the scopes explicit.
3. **Runtime caveat:** Random and ESM preserve different PYTHONHASHSEED settings (unset versus 1). Older Random 3/5/10 environments also lack seven subsequently added ESM dependencies; common package versions, Torch build/thread settings, deterministic settings, WT/oracle configuration and paired generation-0 sequences/fitness agree. Scientific comparisons are matched; complete cross-strategy environment identity is not claimed. Within each crossover/selection strategy comparison, runtime configurations match exactly.
4. **Duplicate references:** six Random mutation-1 reruns must not be counted as six extra biological/computational replicates. They have identical population and summary CSVs, are documented in duplicate_reproducible_runs.csv, and are deduplicated in canonical tables.
5. **Versioned analysis stamp:** the old ESM validation records analysis SHA 5e78eca9cc5dd056b9dfef4c447667b72afbb5f27e5bcc3fc3f97a907c1d205d; the current helper SHA is 8ce2a9dd1ceaf53eb38d0f25632e69e2427b1f8c695f8b90c6ee47d5d7e48579. The archived SHA matches Git commit 452edf1. The later helper extension reads crossover/selection from configuration; current regenerated ESM figures/tables still match. This is a versioned-source difference, not a raw-result discrepancy.
6. **Historical 5/10 unavailable:** the old 5/10 comparison artifact records missing historical files; no historical values were substituted. This does not affect the reproducible 5/10 baselines.
7. **Versioned runner/GA sources:** all saved core-source hashes match their recorded Git commits. Oracle, seeding and WT source hashes remain unchanged. The GA syntax trees match the original reproducible baseline after removing the optional ESM mutation hook; Random mutation logic is unchanged. Runner differences add the hook/metadata and CLI acceptance of counts 5/10. See source_version_checks.csv. Every saved per-run metrics.csv also agrees exactly with its raw population.

## Stale/historical files to avoid

[do_not_use_for_final_results.csv](do_not_use_for_final_results.csv) lists every excluded file individually with its reason and hash: the 30 results/*.csv historical summaries; legacy root/plots images and plot_*.py entry points; historical comparison/diagnostic CSVs; archival mixed-context reports; and the Random 1/3 historical-overlay figure. These files remain preserved as historical evidence. excluded_rebuilds/ is also audit evidence only, not an approved result source.

## Recommended reporting sources

Use FINAL_RESULTS_SUMMARY.md and the canonical CSVs for the final narrative and tables. Use approved/esm/ for mutation 1/5/10 comparisons, approved/operators/ for crossover and selection, approved/random510/ for Random 5/10 trajectories, and approved/random13/ for clean Random 1/3 figures. The regenerated ESM/operator reports include the compact mean-fitness tables, per-seed extrema and novelty/diversity. Their highest-score scope is their named comparison; use highest_individuals_by_scope.csv for the all-audited-set record.

## Rebuild command and limits

```sh
.venv/bin/python -B analysis_tools/final_results_audit.py --output-dir results/final_audit_NEW_DIRECTORY
```

The command requires a new directory, reads saved data, verifies every numeric source, regenerates artifacts and blocks GA/model execution. The excluded historical overlay is rebuilt separately solely to verify its provenance; it never contributes to approved final metrics. Population fitness/maxima use exact saved floats. Seed-aggregate checks reproduce NumPy mean/std(ddof=0), with an independent statistics implementation checked to 1e-14 relative / 1e-15 absolute tolerance. PDF CreationDate/ModDate metadata is ignored when comparing regenerated bytes; all other PDF bytes are checked. This audit verifies saved-data integrity and regeneration, not a new independent end-to-end experiment repeat or biological validation. No branch was merged.
