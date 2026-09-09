# Legacy material

These figures and plotting scripts belong to the historical, pre-reproducibility
workflow. They must not be used for final scientific conclusions. Use the
[approved results](../../results/final_audit_20260909/FINAL_RESULTS_SUMMARY.md)
and [approved-source manifest](../../results/final_audit_20260909/recommended_sources.json).

All relocated files retain their original bytes. `scripts/plot_amie.py` retains
its known syntax error at line 203; it is archived evidence, not an active tool.
`scripts/run_diversity.py` is the later seeded wrapper for the historical
medium-survivor preset. Its constants remain covered by tests; it is not part of
the final Random-vs-ESM comparisons. Archived scripts are not supported entry
points in their new location.

The 30 historical CSVs remain at `results/*.csv`. Saved manifests retain their
original paths and hashes; [repository_layout.py](../../repository_layout.py)
resolves relocated scripts and figures without rewriting those records.

Only four redundant files were removed from the current tree, formerly under
`results/final_audit_20260909/excluded_rebuilds/random13/`:

- `fitness_trajectories.png`
- `fitness_trajectories.pdf`
- `novelty_diversity.png`
- `novelty_diversity.pdf`

Their originals remain under `results/reproducible_mutations_20260908/analysis/`.
PNGs were byte-identical; PDFs differed only in date metadata. They were never
approved final figures. The unchanged `artifact_rebuild_checks.csv` records their
original audit locations. Their exact bytes and all pre-cleanup paths remain
recoverable from Git commit `2b6cb532415ccdae208c240aa47c36dba2931753`.
No history was rewritten.
