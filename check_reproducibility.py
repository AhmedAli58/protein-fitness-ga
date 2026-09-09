"""Run only Pab1/mutation-1/seed-1 twice in fresh processes, then compare exactly."""

import argparse
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

from experiment import write_json
from reproducibility import ROOT, sha256


def read_run(directory):
    config = json.loads((directory / "config.json").read_text())
    completed = json.loads((directory / "completed.json").read_text())
    for name, digest in completed["files_sha256"].items():
        if sha256(directory / name) != digest:
            raise ValueError(f"Result checksum mismatch: {directory / name}")
    with (directory / "summary.csv").open(newline="") as file:
        summaries = list(csv.DictReader(file))
    with (directory / "populations.csv").open(newline="") as file:
        population_rows = list(csv.DictReader(file))
    experiment = config["experiment"]
    count = experiment["generations"] + 1
    size = experiment["population_size"]
    if len(summaries) != count or len(population_rows) != count * size:
        raise ValueError(f"Incomplete generations/populations: {directory}")
    populations = []
    for generation, summary in enumerate(summaries):
        population = population_rows[generation * size:(generation + 1) * size]
        if int(summary["generation"]) != generation or any(
            int(row["generation"]) != generation or int(row["individual"]) != index
            or int(row["seed"]) != experiment["seed"]
            for index, row in enumerate(population)
        ):
            raise ValueError(f"Incorrect generation/individual ordering: {directory}")
        fitness = [float(row["fitness"]) for row in population]
        best = max(population, key=lambda row: float(row["fitness"]))
        if (not all(math.isfinite(value) for value in fitness)
                or max(fitness) != float(summary["best_fitness"])
                or sum(fitness) / size != float(summary["mean_fitness"])
                or best["sequence"] != summary["best_sequence"]
                or int(summary["seed"]) != experiment["seed"]
                or float(summary["wt_fitness"]) != config["oracle"]["wt_fitness"]):
            raise ValueError(f"Summary does not agree with population: {directory}, generation {generation}")
        populations.append(population)
    return config, summaries, populations


def compare_runs(first, second):
    config_a, summary_a, populations_a = read_run(first)
    config_b, summary_b, populations_b = read_run(second)
    configuration_matches = all(config_a[key] == config_b[key]
                                for key in ("experiment", "oracle", "runtime"))
    source_matches = (config_a["provenance"]["source_sha256"]
                      == config_b["provenance"]["source_sha256"])
    generations = []
    for generation, (a, b, pa, pb) in enumerate(zip(summary_a, summary_b, populations_a, populations_b)):
        generations.append({
            "generation": generation, "population_size": len(pa),
            "sequences_match": [p["sequence"] for p in pa] == [p["sequence"] for p in pb],
            "fitness_values_match": [p["fitness"] for p in pa] == [p["fitness"] for p in pb],
            "maximum_fitness_matches": a["best_fitness"] == b["best_fitness"],
            "mean_fitness_matches": a["mean_fitness"] == b["mean_fitness"],
            "max_absolute_fitness_difference": max(abs(float(p["fitness"]) - float(q["fitness"]))
                                                   for p, q in zip(pa, pb)),
        })
    byte_identical = {name: sha256(first / name) == sha256(second / name)
                      for name in ("summary.csv", "populations.csv")}
    return {
        "passed": configuration_matches and source_matches and all(byte_identical.values()),
        "configuration_matches": configuration_matches, "source_matches": source_matches,
        "byte_identical": byte_identical, "generations": generations,
        "runs": [str(first.relative_to(ROOT)), str(second.relative_to(ROOT))],
        "comparison": "Exact ordered CSV values, no rounding or tolerance; summaries independently recomputed",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    directory = args.output_dir.resolve()
    if not directory.is_relative_to(ROOT):
        parser.error("--output-dir must stay inside this repository")
    directory.mkdir(parents=True, exist_ok=False)
    runs = []
    for repeat in (1, 2):
        destination = directory / f"run{repeat}"
        command = [sys.executable, "-u", str(ROOT / "experiments/run_ga.py"),
                   "--tasks", "Pab1", "--seeds", "1", "--mutation-count", "1",
                   "--output-dir", str(destination)]
        print(f"Starting reproducibility run {repeat}/2", flush=True)
        with (directory / f"run{repeat}.log").open("x") as log:
            subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        runs.append(destination / "Pab1_mutation1_seed1")
    report = compare_runs(*runs)
    write_json(directory / "comparison.json", report)
    print(json.dumps(report, indent=2), flush=True)
    if not report["passed"]:
        raise SystemExit("Reproducibility failed. Investigate before any further experiments.")


if __name__ == "__main__":
    main()
