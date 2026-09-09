"""Validate only the ESM operator on WT inputs; no populations or GA runs."""

import argparse
import csv
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def save(path, value):
    with path.open("x") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")


def worker(output):
    import ga
    import torch
    from esm_mutation import ESMGuidedMutator
    from reproducibility import runtime_configuration, set_seed, sha256
    from experiments.run_mutation3 import WILD_TYPES

    set_seed(1)
    torch_before = torch.get_rng_state().clone()
    python_before = random.getstate()
    mutator = ESMGuidedMutator()
    assert torch.equal(torch_before, torch.get_rng_state())
    assert python_before == random.getstate()
    records = []
    original_random = random.Random
    for protein, sequence in WILD_TYPES.items():
        for mutation_count in (1, 5, 10):
            for seed in (1, 2, 3):
                set_seed(seed)
                sampled = []

                class RecordingRandom(original_random):
                    def sample(self, population, k, **kwargs):
                        result = super().sample(population, k, **kwargs)
                        sampled.extend(result)
                        return result

                # Observe the existing random operator directly, without editing it.
                with patch("ga.random.Random", RecordingRandom):
                    reference = ga.mutate(sequence, mutation_count, seed)
                python_before = random.getstate()
                torch_before = torch.get_rng_state().clone()
                events = []
                result = mutator.mutate(sequence, mutation_count, seed, events=events)
                assert python_before == random.getstate()
                assert torch.equal(torch_before, torch.get_rng_state())
                actual_positions = [e["position_0based"] for e in events]
                changed = [i for i, (a, b) in enumerate(zip(sequence, result, strict=True)) if a != b]
                reference_changed = [i for i, (a, b) in enumerate(zip(sequence, reference, strict=True)) if a != b]
                assert actual_positions == sampled
                assert sorted(actual_positions) == changed == reference_changed
                assert len(changed) == len(set(actual_positions)) == mutation_count
                assert len(result) == len(sequence)
                replay = list(sequence)
                for event in events:
                    position = event["position_0based"]
                    assert event["context_before"] == "".join(replay)
                    assert event["original_residue"] == replay[position] == sequence[position]
                    assert event["position_1based"] == position + 1
                    replacement = event["final_replacement"]
                    assert replacement != event["original_residue"]
                    assert replacement == event["esm_top_prediction"]
                    assert set(event["eligible_logits"]) == set(ga.AMINO_ACIDS) - {event["original_residue"]}
                    # Independent top-1 verification, including stable tie handling.
                    best = max((aa for aa in ga.AMINO_ACIDS if aa != event["original_residue"]),
                               key=event["eligible_logits"].__getitem__)
                    assert replacement == best
                    assert 0 < event["replacement_probability"] <= 1
                    replay[position] = replacement
                assert "".join(replay) == result
                assert not any(module.training for module in mutator.model.modules())
                records.append({"protein": protein, "mutation_count": mutation_count,
                                "seed": seed, "input_sequence": sequence, "output_sequence": result,
                                "sequence_length": len(result), "positions_changed": len(changed),
                                "selected_positions_0based": actual_positions,
                                "random_operator_positions_0based": sampled,
                                "events": events, "all_checks_passed": True})
                print(f"PASS {protein} mutations={mutation_count} seed={seed}", flush=True)
    save(output, {"configuration": {
        "checkpoint": mutator.checkpoint, "device": "cpu", "dtype": "float32",
        "attention": "eager", "context": "sequential, sampled order",
        "tie_break": "first in ga.AMINO_ACIDS",
        "probability": "softmax over 19 canonical residues excluding original",
        "mutation_counts": [1, 5, 10], "seeds": [1, 2, 3],
        "scope": "operator validation only; no GA or oracle evaluation",
        "runtime": runtime_configuration(),
        "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in (
            ROOT / "esm_mutation.py", ROOT / "ga.py", ROOT / "reproducibility.py",
            ROOT / "experiments/run_mutation3.py", Path(__file__).resolve())},
        "constructor_preserves_python_and_torch_rng": True,
        "explicit_seed_mutation_preserves_python_and_torch_rng": True,
    }, "records": records})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.worker:
        worker(args.output)
        return
    args.output.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "PYTHONHASHSEED": "1", "HF_HUB_OFFLINE": "1",
           "HF_HUB_DISABLE_TELEMETRY": "1", "HF_HOME": str(ROOT / ".cache/huggingface")}
    for repeat in (1, 2):
        with (args.output / f"repeat_{repeat}.txt").open("x") as log:
            subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--worker",
                            "--output", str((args.output / f"repeat_{repeat}.json").resolve())],
                           cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        print(f"Completed independent CPU repeat {repeat}", flush=True)
    first, second = [json.loads((args.output / f"repeat_{i}.json").read_text()) for i in (1, 2)]
    assert first == second, "Independent repetitions differ; inspect raw JSON files"
    rows = []
    for record in first["records"]:
        rows.append({key: record[key] for key in ("protein", "mutation_count", "seed", "sequence_length", "positions_changed")}
                    | {"positions_match_random_operator": True, "sequential_context_verified": True,
                       "original_excluded": True, "top1_verified": True, "repeat_exact": True})
    with (args.output / "summary.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    events = []
    for repeat, run in enumerate((first, second), 1):
        for record in run["records"]:
            for event in record["events"]:
                events.append({"repeat": repeat, "protein": record["protein"],
                               "mutation_count": record["mutation_count"], "seed": record["seed"],
                               **{k: v for k, v in event.items() if k != "eligible_logits"}})
    with (args.output / "events.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(events[0]))
        writer.writeheader()
        writer.writerows(events)
    save(args.output / "comparison.json", {"independent_repeats": 2, "cases_per_repeat": len(rows),
         "mutation_events_total": len(events), "full_output_json_exact": first == second,
         "checks": rows})
    print(f"PASS: {len(rows)} cases, two independent repeats, {len(events)} logged mutation events; all outputs exactly equal.")


if __name__ == "__main__":
    main()
