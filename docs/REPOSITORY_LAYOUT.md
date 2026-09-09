# Repository cleanup and path compatibility

The four dated reproducible result bundles, final audit records and both
validation-evidence directories remain in place. The only result deletions are
the four excluded duplicate figures listed in [legacy/README.md](legacy/README.md).
Core GA, oracle, ESM mutation and experiment execution algorithms are unchanged.

## Current commands

Run commands from the repository root with the validated project environment.
Both direct scripts (`python experiments/run_ga.py ...`) and module invocation
(`python -m experiments.run_ga ...`) are supported. Worker subprocesses use their
current script location. Imports use `experiments.run_mutation3`,
`experiments.esm_experiments`, and `experiments.operator_experiments`.

The five `run_*.py` entry points and two batch entry points now live in
`experiments/`. Tests live in `tests/`; the preset regression test explicitly
checks all five active presets plus archived `run_diversity.py`, so moving files
does not silently reduce coverage. `tests/test_population.py` is a manual model
diagnostic and is not executed by unittest discovery.

Historical commands inside saved configurations/reports remain unchanged as
provenance. Substitute `experiments/<filename>.py` for their old root-level
experiment entry points. Root-level `check_reproducibility.py` remains in place
because analysis tools import its saved-run reader.

## Hash verification

`repository_layout.py` contains the explicit relocation map. Data verification
requires an existing current/relocated file with the exact recorded hash; it
never substitutes Git contents for missing or altered scientific data.

Historical Python source hashes are verified against their recorded Git versions
when path/bootstrap or analysis changes alter today's bytes. An archived-source
match is not a claim that today's source is byte-identical. RNG/runtime controls
are additionally compared as syntax trees, allowing only the source-inventory
metadata function to differ. New provenance records Python paths in the root,
experiments, tests, analysis tools, validation tools and legacy scripts.

The final audit's read-only mode validates saved populations, metrics, ESM event
records and approved checksums without loading models or writing outputs:

```sh
.venv/bin/python -B analysis_tools/final_results_audit.py --check-only
```

Its `--output-dir NEW_DIRECTORY` mode rebuilds figures from saved data and must
not target an existing scientific bundle. Recorded hashes and configurations
are never rewritten to make a relocated file appear unchanged. Historical checks
require Git history, not only a source ZIP or a shallow checkout missing commits.

## FASTA correction

`inputs/wildtype_sequences.fasta` previously contained RTF markup. Both residue
strings were extracted and compared exactly against
`experiments/run_mutation3.py` and all 72 saved experiment configurations before
writing ASCII FASTA: Pab1 has 75 residues and AMIE has 341. No residue was changed.
Original RTF bytes remain in commit `2b6cb532415ccdae208c240aa47c36dba2931753`.
Experiments still use the same Python WT constants; only the file format changed.
