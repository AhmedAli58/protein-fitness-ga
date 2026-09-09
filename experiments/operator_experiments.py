"""Run the authorized crossover/selection ablations through the unchanged GA."""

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

import ga
from check_reproducibility import read_run
from experiments.esm_experiments import baseline_path
from experiment import run_experiment, write_json
from reproducibility import ROOT, runtime_configuration, set_seed, sha256
from experiments.run_mutation3 import WILD_TYPES
from repository_layout import verify_reproducibility_controls


VARIANTS = {"reference": (True, 0.5), "crossover_off": (False, 0.5),
            "selection20": (True, 0.2)}


def old_reference(method, task, seed):
    if method == "Random":
        return baseline_path(task, 1, seed)
    return ROOT / "results/reproducible_esm_20260908/raw" / f"{task}_mutation1_seed{seed}"


def compare_configuration(actual, reference, variant):
    """Compare all scientific and runtime fields; provenance is run identity."""
    expected = dict(reference["experiment"])
    expected["crossover"], expected["top_fraction"] = VARIANTS[variant]
    assert actual["experiment"] == expected, "Unexpected GA parameter difference"
    for key in ("schema_version", "oracle", "runtime", "mutation_operator"):
        assert actual.get(key) == reference.get(key), f"Configuration differs: {key}"


def protected_sources():
    return {name: sha256(ROOT / name) for name in (
        "ga.py", "experiment.py", "oracle.py", "reproducibility.py", "esm_mutation.py")}


def run_one(root, job):
    started = time.monotonic()
    method, task, seed, variant = (job[k] for k in ("method", "task", "seed", "variant"))
    output = ROOT / job["output"]
    reference = ROOT / job["reference"]
    reference_config, _, reference_pop = read_run(reference)
    metadata = reference_config.get("mutation_operator")
    if method == "ESM":
        from esm_mutation import ESMGuidedMutator
        assert sha256(ROOT / "esm_mutation.py") == metadata["operator_sha256"]
    crossover, fraction = VARIANTS[variant]
    mutator = log = None
    stats = []
    attempts = 0

    def factory(generation, seen):
        nonlocal mutator, log
        if generation == 1:
            actual = json.loads((output / "config.json").read_text())
            expected = dict(reference_config)
            # A newly rerun reference intentionally replaces an incompatible runtime.
            if variant == "reference":
                expected["runtime"] = job["expected_runtime"]
            compare_configuration(actual, expected, variant)
            with (output / "populations.csv").open() as handle:
                assert list(csv.DictReader(handle)) == reference_pop[0], "Generation 0 differs"
            write_json(output / "reference_check.json", {
                "reference": job["reference"], "generation0_exact": True,
                "configuration_exact_except_requested_factor": variant != "reference",
                "reference_runtime_rerun": variant == "reference",
                "provenance_excluded_from_configuration": "command, commit and source inventory are recorded separately"})
            if method == "ESM":
                mutator = ESMGuidedMutator()
                log = gzip.open(output / "esm_mutations.jsonl.gz", "xt", encoding="utf-8")
        if method == "Random":
            return None  # The original ga.mutate remains the default operation.
        accepted = set()
        observed = set()
        with (output / "populations.csv").open() as handle:
            previous = [(r["sequence"], float(r["fitness"])) for r in csv.DictReader(handle)
                        if int(r["generation"]) == generation - 1]
        parents = ga.select_parents(previous, reference_config["oracle"]["wt_fitness"], fraction)
        finite_inputs = {s for s, _ in parents} if not crossover or len(parents) == 1 else None
        entry = {"generation": generation, "attempts": 0, "accepted": 0,
                 "rejected_previously_seen": 0, "rejected_duplicate_child": 0}
        stats.append(entry)

        def mutate(sequence, mutation_count=1, seed=None):
            nonlocal attempts
            events = []
            result = mutator.mutate(sequence, mutation_count, seed, events=events)
            status = ("rejected_previously_seen" if result in seen else
                      "rejected_duplicate_child" if result in accepted else "accepted")
            if status == "accepted":
                accepted.add(result)
            entry[status] += 1
            entry["attempts"] += 1
            attempts += 1
            record = {"generation": generation, "attempt": entry["attempts"],
                      "mutation_seed": seed, "input_sequence": sequence,
                      "output_sequence": result, "mutation_count": mutation_count,
                      "status": status, "events": events}
            log.write(json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n")
            log.flush()
            if entry["attempts"] % 100 == 0:
                print(f"ESM generation {generation}: {entry['attempts']} attempts, {len(accepted)}/99 accepted", flush=True)
            # A proof of exhaustion, not an attempt limit or a changed rejection rule.
            # Top-1 mutation at one position has only L outputs per fixed parent.
            observed.add((sequence, events[0]["position_0based"]))
            if finite_inputs is not None and len(accepted) < 99:
                assert sequence in finite_inputs
                if len(observed) == sum(map(len, finite_inputs)):
                    write_json(output / "exhausted_search_space.json", {
                        "generation": generation, "parent_sequences": sorted(finite_inputs),
                        "all_parent_position_pairs_observed": len(observed),
                        "unique_acceptable_children": len(accepted), "required_children": 99,
                        "reason": "Every deterministic single-position proposal was evaluated; unchanged duplicate rejection prevents filling this generation."})
                    raise RuntimeError("Proven finite proposal-space exhaustion; GA rules were not relaxed")
            return result
        return mutate

    try:
        run_experiment(task=task, wild_type=WILD_TYPES[task], seed=seed, output_dir=output,
                       population_size=100, generations=10, mutation_count=1,
                       crossover=crossover, top_fraction=fraction, medium_count=0,
                       generation_mutation_factory=factory, mutation_metadata=metadata)
    finally:
        if log is not None:
            log.close()
    files = ["completed.json", "reference_check.json"]
    if method == "ESM":
        assert len(stats) == 10 and all(s["accepted"] == 99 for s in stats)
        files.append("esm_mutations.jsonl.gz")
    write_json(output / "operator_completed.json", {
        "elapsed_seconds": time.monotonic() - started, "attempts": attempts,
        "mutation_events": attempts, "generations": stats,
        "files_sha256": {name: sha256(output / name) for name in files}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--worker", type=int)
    args = parser.parse_args()
    root = args.output_dir.resolve()
    assert root.is_relative_to(ROOT)
    if args.worker is not None:
        plan = json.loads((root / "execution_manifest.json").read_text())
        assert protected_sources() == plan["scientific_source_sha256"]
        run_one(root, plan["jobs"][args.worker])
        return
    set_seed(1)
    root.mkdir(parents=True, exist_ok=False)
    (root / "logs").mkdir()
    jobs, references, audits = [], {}, []
    runtime = runtime_configuration()
    for method in ("Random", "ESM"):
        for task in WILD_TYPES:
            for seed in (1, 2, 3):
                old = old_reference(method, task, seed)
                config, _, _ = read_run(old)
                expected_runtime = json.loads(json.dumps(runtime))
                expected_runtime["environment"]["PYTHONHASHSEED"] = None if method == "Random" else "1"
                assert config["experiment"]["mutation_count"] == 1
                assert config["experiment"]["crossover"] and config["experiment"]["top_fraction"] == 0.5
                for name, digest in config["oracle"]["files_sha256"].items():
                    assert sha256(ROOT / config["oracle"]["path"] / name) == digest
                assert sha256(ROOT / "oracle.py") == config["provenance"]["source_sha256"]["oracle.py"]
                verify_reproducibility_controls(config["provenance"]["source_sha256"]["reproducibility.py"])
                if method == "ESM":
                    for name in ("ga.py", "experiment.py", "esm_mutation.py"):
                        assert sha256(ROOT / name) == config["provenance"]["source_sha256"][name]
                differences = [k for k in runtime if expected_runtime[k] != config["runtime"][k]]
                reuse = not differences
                target = old if reuse else root / "raw" / f"reference_{method}_{task}_seed{seed}"
                references[(method, task, seed)] = target
                audits.append({"method": method, "task": task, "seed": seed,
                               "historical_reference": str(old.relative_to(ROOT)),
                               "reference": str(target.relative_to(ROOT)), "reused": reuse,
                               "runtime_fields_differing": differences})
                if not reuse:
                    jobs.append({"variant": "reference", "method": method, "task": task,
                                 "seed": seed, "reference": str(old.relative_to(ROOT)),
                                 "output": str(target.relative_to(ROOT)), "expected_runtime": expected_runtime})
    for variant in ("crossover_off", "selection20"):
        for method in ("Random", "ESM"):
            for task in WILD_TYPES:
                for seed in (1, 2, 3):
                    jobs.append({"variant": variant, "method": method, "task": task, "seed": seed,
                                 "reference": str(references[(method, task, seed)].relative_to(ROOT)),
                                 "output": str((root / "raw" / f"{variant}_{method}_{task}_seed{seed}").relative_to(ROOT))})
    for i, job in enumerate(jobs):
        job["command"] = [sys.executable, "-B", str(Path(__file__).resolve()),
                          "--output-dir", str(root), "--worker", str(i)]
    protected = {str(p.relative_to(ROOT)): sha256(p) for parent in (
        ROOT / "results", ROOT / "esm_validation", ROOT / "reproducibility_tests")
        for p in parent.rglob("*") if p.is_file() and not p.is_relative_to(root)}
    write_json(root / "execution_manifest.json", {"jobs": jobs, "reference_audit": audits,
               "protected_files": protected, "scientific_source_sha256": protected_sources(),
               "environment": {"Random_PYTHONHASHSEED": None, "ESM_PYTHONHASHSEED": "1",
                               "HF_HUB_OFFLINE": "1", "HF_HOME": str(ROOT / ".cache/huggingface")},
               "configuration_comparison": "All experiment, oracle, runtime, mutation metadata and schema fields; provenance records run identity separately."})
    statuses = []
    for i, job in enumerate(jobs):
        name = Path(job["output"]).name
        print(f"START {i+1}/{len(jobs)} {name}", flush=True)
        env = {**os.environ, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
               "HF_HOME": str(ROOT / ".cache/huggingface")}
        env.pop("PYTHONHASHSEED", None)
        if job["method"] == "ESM":
            env["PYTHONHASHSEED"] = "1"
        with (root / "logs" / f"{name}.txt").open("x") as handle:
            result = subprocess.run(job["command"], cwd=ROOT, env=env, stdout=handle, stderr=subprocess.STDOUT)
        exhausted = (ROOT / job["output"] / "exhausted_search_space.json").exists()
        if result.returncode and not exhausted:
            raise RuntimeError(f"Worker failed: {name}; inspect log before continuing")
        status = "exhausted" if exhausted else "complete"
        statuses.append({"name": name, "status": status})
        write_json(root / "logs" / f"{name}.status.json", statuses[-1])
        print(f"{status.upper()} {i+1}/{len(jobs)} {name}", flush=True)
    write_json(root / "batch_finished.json", {"statuses": statuses,
               "all_complete": all(s["status"] == "complete" for s in statuses)})


if __name__ == "__main__":
    main()
