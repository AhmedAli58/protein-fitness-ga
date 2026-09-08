# Separate ESM-guided mutation operator

Implemented and validated on CPU on 2026-09-08. All 18 protein/count/seed combinations passed twice in independent Python processes. Complete output records, including all eligible ESM logits, probabilities, selected positions, intermediate sequence contexts and final sequences, matched exactly. There were 192 logged residue replacements across both repetitions.

## Operator behavior

`esm_mutation.ESMGuidedMutator.mutate()` is a separate operator. The existing `ga.mutate()` and all GA execution code are unchanged. The ESM operator is not connected to a GA runner in this change.

1. Use `random.Random(seed)` for an explicit seed, or Python's seeded global stream for `seed=None`, exactly like the existing operator.
2. Select distinct positions using `rng.sample(range(len(sequence)), mutation_count)` in the returned order.
3. At each position, mask only that residue in the current sequence. Later predictions see earlier replacements. This follows the existing operator's sequential update order.
4. Run the pinned `facebook/esm2_t30_150M_UR50D` checkpoint on CPU in float32 with eager attention, eval mode and inference mode.
5. Exclude the original residue and all noncanonical tokens. Choose the largest remaining logit, with exact ties resolved by the existing `ga.AMINO_ACIDS` order. There is no random replacement draw.
6. Return the new sequence. If an `events` list is provided, append each ordered mutation event to it.

The checkpoint revision is `a695f6045e2e32885fa60af20c13cb35398ce30c`. Files load exclusively from the previously validated local cache and are checked against its SHA-256 manifest. No dependencies or weights were installed or downloaded for this change. Ordinary dropout remains inactive; the checkpoint's mask-rescaling configuration is unchanged.

Call the existing `set_seed(seed)` before constructing the model for a run. The constructor requires deterministic algorithms to be enabled. Model construction preserves the caller's Torch CPU RNG state. Explicitly seeded mutation calls preserve both Python and Torch global RNG states. Position sampling uses the same stream and order as the random operator for the same input, count and seed; replacing residues with deterministic top-1 predictions consumes no additional random draws.

## Validation

| Protein | Input length | Mutation counts | Seeds | Independent repeats | Outcome |
|---|---:|---|---|---:|---|
| Pab1 | 75 | 1, 5, 10 | 1, 2, 3 | 2 | All passed |
| AMIE | 341 | 1, 5, 10 | 1, 2, 3 | 2 | All passed |

Every case verified:

- Exactly 1, 5 or 10 distinct positions changed, with no other changes.
- Sequence length stayed unchanged.
- Selected positions and their order matched a directly observed call to the untouched random operator using the same seed.
- The original residue was excluded from all 19 eligible scores and never used as a replacement.
- The final replacement was the highest-scoring eligible residue, independently checked against the logged logits.
- Each prediction used the expected sequential context; replaying the events reproduced the final sequence.
- Eval mode remained active, and explicit-seed calls did not consume global Python or Torch RNG state.
- Two fresh-process repetitions produced exactly equal complete JSON outputs, including all numeric predictions.

Three fixed-logit unit tests also passed: exclude a highest-scoring original residue and special token, handle exact score ties deterministically, and reject non-finite predictions. These tests load no model and run no GA.

The operator was validated only on the listed WT inputs and seeds. This does not establish full-GA performance, cross-device equivalence or reproducibility after changing the runtime environment.

## Logs and probability definitions

`validation/events.csv` contains every replacement from both repeats, with protein, mutation count, seed, event order, selected position in both 0-based and 1-based notation, original residue, ESM top eligible prediction, its logit, replacement probability, raw vocabulary probability, final replacement and sequence context before mutation.

`replacement_probability` is the softmax probability over the 19 canonical amino acids excluding the original. `full_vocabulary_probability` is the original softmax probability over all 33 model tokens. Top-1 selection uses logits, so renormalization does not affect the chosen residue. Raw JSON records additionally retain every eligible logit for independent verification.

## Use and validation commands

Operator API, without running a GA:

```python
from esm_mutation import ESMGuidedMutator
from reproducibility import set_seed
from run_mutation3 import WILD_TYPES

set_seed(1)
operator = ESMGuidedMutator()
events = []
sequence = operator.mutate(WILD_TYPES["Pab1"], mutation_count=5, seed=1, events=events)
```

Commands used from the repository root:

```sh
.venv/bin/python -B -m unittest test_esm_mutation
.venv/bin/python -B validation_tools/validate_esm_mutation.py \
  --output esm_validation/esm_operator_20260908/validation
```

The validation driver starts two fresh CPU worker processes with `PYTHONHASHSEED=1` and Hugging Face offline mode. It refuses to overwrite an existing output directory; use a new directory for any future repeat.

## Preservation and files

All 227 pre-existing Python source, result and earlier ESM-validation files captured before implementation retained their SHA-256 hashes. Installed package versions also remained unchanged. Population 100, generations 0–10, seeds 1–3, selection of 50% of WT-or-better candidates, elitism 1, one-point crossover, WT sequences, oracles and random initialization/mutation remain as implemented in the existing GA. No GA runner, population, selection, crossover, fitness evaluation or experiment was executed by this validation.

New files for this task:

- `esm_mutation.py`: separate ESM-guided operator.
- `test_esm_mutation.py`: fixed-logit edge-case tests.
- `validation_tools/validate_esm_mutation.py`: isolated operator validation and comparison.
- `esm_validation/esm_operator_20260908/`: this report, preservation manifests, two raw validation outputs, event CSV, summary CSV and exact comparison JSON.

Stopped after implementation and validation. No full GA experiments were run.
