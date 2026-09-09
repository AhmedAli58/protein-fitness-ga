"""The authorized 18 CPU ESM runs, retaining the existing GA and initialization."""

import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiment import run_experiment, write_json
from reproducibility import ROOT, sha256
from experiments.run_mutation3 import WILD_TYPES


def baseline_path(task, mutation, seed):
    group = "reproducible_mutations_20260908" if mutation == 1 else "reproducible_mutations5_10_20260908"
    return ROOT / "results" / group / "raw" / f"mutation{mutation}" / f"{task}_mutation{mutation}_seed{seed}"


def run_one(task, mutation, seed, output):
    from esm_mutation import DEFAULT_CHECKPOINT, ESMGuidedMutator

    manifest = json.loads(DEFAULT_CHECKPOINT.read_text())
    previous = json.loads((ROOT / "esm_validation/esm_operator_20260908/validation/repeat_1.json").read_text())
    assert sha256(ROOT / "esm_mutation.py") == previous["configuration"]["source_hashes"]["esm_mutation.py"]
    metadata = {"method": "distinct random positions; sequential ESM top-1 excluding current residue",
                "checkpoint": manifest, "device": "cpu", "dtype": "float32", "attention": "eager",
                "operator_sha256": sha256(ROOT / "esm_mutation.py"),
                "initialization": "unchanged random WT plus unique single mutants",
                "tie_break": "first in ga.AMINO_ACIDS", "log": "esm_mutations.jsonl.gz"}
    mutator = None
    log = None
    attempt_total = 0
    generation_stats = []
    started = time.monotonic()

    def factory(generation, seen_sequences):
        nonlocal mutator, log
        if mutator is None:
            reference = baseline_path(task, mutation, seed)
            old_config = json.loads((reference / "config.json").read_text())
            new_config = json.loads((output / "config.json").read_text())
            for key, value in old_config["experiment"].items():
                if key != "mutation_method":
                    assert new_config["experiment"][key] == value, key
            assert new_config["oracle"] == old_config["oracle"]
            with (reference / "populations.csv").open() as f:
                old = [r for r in csv.DictReader(f) if r["generation"] == "0"]
            with (output / "populations.csv").open() as f:
                new = list(csv.DictReader(f))
            assert new == old, "Generation 0 differs from reproducible random baseline"
            write_json(output / "baseline_check.json", {"generation0_exact": True,
                       "oracle_configuration_exact": True, "ga_parameters_exact_except_mutation_method": True,
                       "baseline": str(reference.relative_to(ROOT))})
            mutator = ESMGuidedMutator()
            log = gzip.open(output / "esm_mutations.jsonl.gz", "xt", encoding="utf-8")
        accepted = set()
        stats = {"generation": generation, "attempts": 0, "accepted": 0,
                 "rejected_previously_seen": 0, "rejected_duplicate_child": 0}
        generation_stats.append(stats)

        def mutate(sequence, mutation_count=1, seed=None):
            nonlocal attempt_total
            events = []
            result = mutator.mutate(sequence, mutation_count, seed, events=events)
            if result in seen_sequences:
                status = "rejected_previously_seen"
            elif result in accepted:
                status = "rejected_duplicate_child"
            else:
                status = "accepted"
                accepted.add(result)
            stats[status] += 1
            stats["attempts"] += 1
            attempt_total += 1
            record = {"generation": generation, "attempt": stats["attempts"], "mutation_seed": seed,
                      "input_sequence": sequence, "output_sequence": result, "status": status,
                      "mutation_count": mutation_count, "events": events}
            log.write(json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n")
            log.flush()
            if stats["attempts"] % 100 == 0:
                print(f"ESM generation {generation}: {stats['attempts']} attempts, {len(accepted)}/99 accepted", flush=True)
            return result
        return mutate

    try:
        run_experiment(task=task, wild_type=WILD_TYPES[task], seed=seed, output_dir=output,
                       population_size=100, generations=10, mutation_count=mutation,
                       top_fraction=0.5, crossover=True, medium_count=0,
                       generation_mutation_factory=factory, mutation_metadata=metadata)
    finally:
        if log is not None:
            log.close()
    assert len(generation_stats) == 10 and all(s["accepted"] == 99 for s in generation_stats)
    write_json(output / "esm_completed.json", {
        "attempts": attempt_total, "mutation_events": attempt_total * mutation,
        "elapsed_seconds": time.monotonic() - started, "generations": generation_stats,
        "files_sha256": {n: sha256(output / n) for n in (
            "esm_mutations.jsonl.gz", "baseline_check.json", "completed.json")}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--task", choices=list(WILD_TYPES))
    parser.add_argument("--mutation-count", type=int, choices=(1, 5, 10))
    parser.add_argument("--seed", type=int, choices=(1, 2, 3))
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if not output.is_relative_to(ROOT):
        parser.error("Results must remain inside the repository")
    if args.task:
        if args.mutation_count is None or args.seed is None:
            parser.error("A single worker requires task, mutation-count and seed")
        run_one(args.task, args.mutation_count, args.seed, output)
        return
    output.mkdir(parents=True, exist_ok=False)
    (output / "logs").mkdir()
    env = {**os.environ, "PYTHONHASHSEED": "1", "HF_HUB_OFFLINE": "1",
           "HF_HUB_DISABLE_TELEMETRY": "1", "HF_HOME": str(ROOT / ".cache/huggingface")}
    commands = []
    for mutation in (1, 5, 10):
        for task in WILD_TYPES:
            for seed in (1, 2, 3):
                name = f"{task}_mutation{mutation}_seed{seed}"
                command = [sys.executable, "-B", str(Path(__file__).resolve()), "--task", task,
                           "--mutation-count", str(mutation), "--seed", str(seed),
                           "--output-dir", str(output / "raw" / name)]
                commands.append({"name": name, "command": command})
    protected = {str(p.relative_to(ROOT)): sha256(p) for directory in (
        ROOT / "results", ROOT / "esm_validation", ROOT / "reproducibility_tests")
        for p in directory.rglob("*") if p.is_file() and not p.is_relative_to(output)}
    write_json(output / "execution_manifest.json", {"commands": commands, "protected_files": protected,
               "environment": {k: env[k] for k in ("PYTHONHASHSEED", "HF_HUB_OFFLINE", "HF_HOME")},
               "initialization": "same random generation 0 as matching baseline"})
    for index, item in enumerate(commands, 1):
        print(f"START {index}/18 {item['name']}", flush=True)
        with (output / "logs" / f"{item['name']}.txt").open("x") as log:
            subprocess.run(item["command"], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        print(f"DONE {index}/18 {item['name']}", flush=True)
    write_json(output / "all_runs_completed.json", {"runs": 18})


if __name__ == "__main__":
    main()
