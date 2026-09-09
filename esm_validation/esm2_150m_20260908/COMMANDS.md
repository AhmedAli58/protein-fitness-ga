# Commands and configuration

Run from the repository root using the project `.venv`. The completed validation is in `inference/`. The validation command requires a new output directory and refuses to overwrite it.

The installation used a dry run with all existing packages constrained, then installed the exact seven newly required package versions:

```sh
.venv/bin/python -B -m pip --cache-dir .cache/pip install \
  --dry-run --only-binary=:all: \
  --constraint esm_validation/esm2_150m_20260908/constraints-existing.txt \
  --report esm_validation/esm2_150m_20260908/install-plan.json \
  'transformers==4.57.6'

.venv/bin/python -B -m pip --cache-dir .cache/pip install \
  --only-binary=:all: \
  --constraint esm_validation/esm2_150m_20260908/constraints-existing.txt \
  --report esm_validation/esm2_150m_20260908/install-report.json \
  --requirement esm_validation/esm2_150m_20260908/requirements-esm-validation.txt

.venv/bin/python -B -m pip check
```

The initial download resolved the model's current revision using `HfApi().model_info(model).sha`, then passed that immutable revision to `snapshot_download`. The resolved revision and file hashes are in `checkpoint.json`. The equivalent pinned caching command is:

```sh
HF_HOME="$PWD/.cache/huggingface" HF_HUB_DISABLE_TELEMETRY=1 \
.venv/bin/python -B - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download(
    'facebook/esm2_t30_150M_UR50D',
    revision='a695f6045e2e32885fa60af20c13cb35398ce30c',
    allow_patterns=[
        'config.json', 'model.safetensors', 'tokenizer_config.json',
        'special_tokens_map.json', 'vocab.txt',
    ],
)
PY
```

Exact completed validation command:

```sh
.venv/bin/python -B validation_tools/validate_esm2.py \
  --checkpoint esm_validation/esm2_150m_20260908/checkpoint.json \
  --output esm_validation/esm2_150m_20260908/inference
```

For a later repeat, choose a new `--output` directory. Do not rerun installation with the existing report paths if preserving those installation records.

The driver starts CPU repeat 1, CPU repeat 2, MPS repeat 1, MPS repeat 2 sequentially, with a fresh Python process for each. Workers load only cached files, verify checkpoint SHA-256 hashes, and set `PYTHONHASHSEED=1`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, and `PYTORCH_ENABLE_MPS_FALLBACK=0` in their startup environment. Each worker's exact command is recorded in its JSON output.

Fixed validation configuration: seed 1; Pab1 positions 10/40/65, AMIE positions 30/170/300 (1-based); one mask per full WT input; float32; eager attention; batch 1; eval and inference mode; strict deterministic algorithms; original residue and noncanonical tokens excluded from replacement probabilities; CPU float32 postprocessing. Three timed repetitions per input after one warmup per protein length/process. No GA configuration is changed or executed.
