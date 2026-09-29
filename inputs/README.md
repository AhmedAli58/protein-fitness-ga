# Model setup

Skip downloads if you only want to inspect results, verify figures or run tests.
Create the root README's `.venv` first. From the repository root:

```sh
# Downloads a 2.99 GB archive, verifies it and installs only the two TAPE oracles.
# Requires curl and about 4 GB temporary space; refuses an existing installation.
bash inputs/setup_oracles.sh

# Downloads the pinned ESM-2 150M checkpoint (~595 MB).
.venv/bin/python -B inputs/setup_esm.py

# Hash-check all nine local files without loading models or performing inference.
.venv/bin/python -B inputs/verify_setup.py --models
```

TAPE files live in `objectives/oracles/{Pab1,AMIE}/`; ESM lives in
`.cache/huggingface/`. Both locations are ignored by Git. Existing weights can be
verified directly; no reinstall is necessary. Experiments are CPU-only.

`oracle_checkpoints.json` retains the saved oracle hashes and WT scores;
`esm_checkpoint.json` retains the exact checkpoint revision and five-file hashes.
`wildtype_sequences.fasta` contains the supplied experimental constructs, which
must be used instead of substituting a different reference sequence.
