"""Analyze reproducible 5/10 runs and designate them as the future random baseline."""

import argparse
import ast
import csv
import json
import math
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis_tools.analyze_random_mutations import ROOT, METRICS, aggregate, distances, write_csv
from check_reproducibility import read_run
from reproducibility import sha256
from experiments.run_mutation3 import WILD_TYPES
from repository_layout import recorded_source, verify_saved_file, verify_source_file


def json_file(path, value):
    with path.open("x") as file:
        json.dump(value, file, indent=2, allow_nan=False)
        file.write("\n")


def compare_historical(path, summaries, task, mutation, seed):
    historical = None
    if path.exists():
        with path.open(newline="") as file:
            historical = list(csv.DictReader(file))
        assert [int(row["generation"]) for row in historical] == list(range(11))
        assert all(int(row["seed"]) == seed for row in historical)
    comparisons = []
    for generation, new in enumerate(summaries):
        for metric, column in (("max_fitness", "best_fitness"), ("mean_fitness", "mean_fitness")):
            value = float(new[column])
            old = float(historical[generation][column]) if historical else None
            assert math.isfinite(value) and (old is None or math.isfinite(old))
            comparisons.append({
                "task": task, "mutation_count": mutation, "seed": seed,
                "generation": generation, "metric": metric,
                "status": "compared" if historical else "historical_file_missing",
                "historical_value": old, "reproducible_value": value,
                "exact_match": old == value if historical else None,
                "delta_new_minus_old": value - old if historical else None,
                "absolute_difference": abs(value - old) if historical else None,
                "best_sequence_match": historical[generation]["best_sequence"] == new["best_sequence"]
                                       if historical else None,
                "historical_file": str(path.relative_to(ROOT)),
            })
    return comparisons, {
        "task": task, "mutation_count": mutation, "seed": seed,
        "historical_file": str(path.relative_to(ROOT)),
        "status": "compared" if historical else "historical_file_missing",
        "historical_sha256": sha256(path) if historical else None,
        "compared_metric_cells": 22 if historical else 0,
        "differing_metric_cells": sum(row["exact_match"] is False for row in comparisons)
                                  if historical else None,
    }


def plot_metrics(output, summaries):
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    for task in ("Pab1", "AMIE"):
        fig, axes = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
        for ax, metric in zip(axes.flat, METRICS):
            for mutation, color in ((5, "#0072B2"), (10, "#D55E00")):
                group = [row for row in summaries if row["task"] == task and row["mutation_count"] == mutation]
                x = np.array([row["generation"] for row in group])
                y = np.array([row[f"{metric}_mean"] for row in group])
                sd = np.array([row[f"{metric}_sd_ddof0"] for row in group])
                ax.plot(x, y, marker="o", markersize=3, color=color, label=f"Random mutation {mutation}")
                ax.fill_between(x, y - sd, y + sd, color=color, alpha=0.15)
            ax.set(title=metric.replace("_", " ").capitalize(), xlabel="Generation",
                   ylabel="Residue mismatches" if metric in ("novelty", "diversity") else "Oracle fitness")
            ax.set_xticks(range(11))
            ax.grid(alpha=0.2)
            ax.legend(fontsize=8)
        fig.suptitle(f"{task} | Seeds 1–3: mean ± descriptive SD (ddof=0)")
        fig.savefig(output / f"{task}_trajectories.png", dpi=180)
        fig.savefig(output / f"{task}_trajectories.pdf")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--historical-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    source, output, historical_dir = (p.resolve() for p in (args.input_dir, args.output_dir, args.historical_dir))
    assert all(p.is_relative_to(ROOT) for p in (source, output, historical_dir))
    assert not output.exists(), "Choose a new analysis output directory"
    manifest = json.loads((source / "execution_manifest.json").read_text())
    for name, digest in manifest["protected_files_sha256"].items():
        verify_saved_file(name, digest)
    for name, digest in manifest["source_sha256"].items():
        verify_source_file(name, digest, manifest["git_commit"])
    # In the recorded 5/10 runner, only the CLI choices changed.
    original = ast.parse(subprocess.check_output(["git", "show", "5f7a5f8:experiment.py"], cwd=ROOT, text=True))
    current = ast.parse(recorded_source("experiment.py", manifest["source_sha256"]["experiment.py"], manifest["git_commit"]))
    find_run = lambda tree: next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                                and node.name == "run_experiment")
    assert ast.dump(find_run(original)) == ast.dump(find_run(current))
    prior_root = ROOT / manifest["reference_framework"] / "raw/mutation1"
    records, comparisons, availability, run_metrics, baseline_entries = [], [], [], [], []
    for task in ("Pab1", "AMIE"):
        for mutation in (5, 10):
            for seed in (1, 2, 3):
                directory = source / "raw" / f"mutation{mutation}" / f"{task}_mutation{mutation}_seed{seed}"
                config, summaries, populations = read_run(directory)
                prior_config, _, prior_populations = read_run(prior_root / f"{task}_mutation1_seed{seed}")
                assert config["experiment"]["mutation_count"] == mutation
                assert config["experiment"]["task"] == task and config["experiment"]["seed"] == seed
                assert all(value == prior_config["experiment"][key] for key, value in config["experiment"].items()
                           if key != "mutation_count")
                assert config["oracle"] == prior_config["oracle"]
                assert config["runtime"] == prior_config["runtime"]
                assert config["provenance"]["source_sha256"] == manifest["source_sha256"]
                assert config["oracle"]["files_sha256"] == manifest["oracle_files_sha256"][task]
                assert populations[0] == prior_populations[0]
                per_run = []
                for generation, population in enumerate(populations):
                    sequences = [row["sequence"] for row in population]
                    scores = [float(row["fitness"]) for row in population]
                    assert len(sequences) == len(set(sequences)) == 100
                    assert all(set(seq) <= set(config["experiment"]["amino_acids"]) for seq in sequences)
                    novelty, diversity = distances(sequences, WILD_TYPES[task])
                    row = {"task": task, "mutation_count": mutation, "seed": seed,
                           "generation": generation, "population_size": 100,
                           "max_fitness": max(scores), "mean_fitness": sum(scores) / 100,
                           "novelty": novelty, "diversity": diversity}
                    if generation == 0:
                        assert novelty == 0.99
                    per_run.append(row)
                    records.append(row)
                run_metrics.append((directory, per_run))
                old_path = historical_dir / f"{task}_mutation{mutation}_seed{seed}.csv"
                cells, status = compare_historical(old_path, summaries, task, mutation, seed)
                comparisons.extend(cells)
                availability.append(status)
                baseline_entries.append({"task": task, "mutation_count": mutation, "seed": seed,
                                         "run_directory": str(directory.relative_to(ROOT)),
                                         "config_sha256": sha256(directory / "config.json"),
                                         "populations_sha256": sha256(directory / "populations.csv"),
                                         "summary_sha256": sha256(directory / "summary.csv")})
    assert len(records) == 132 and len(comparisons) == 264
    summaries = aggregate(records)
    final = [row for row in summaries if row["generation"] == 10]
    output.mkdir(parents=True, exist_ok=False)
    for directory, per_run in run_metrics:
        metrics_path = directory / "metrics.csv"
        if metrics_path.exists():
            with metrics_path.open(newline="") as file:
                assert list(csv.DictReader(file)) == [{k: str(v) for k, v in row.items()} for row in per_run]
        else:
            write_csv(metrics_path, per_run)
    for entry in baseline_entries:
        entry["metrics_sha256"] = sha256(ROOT / entry["run_directory"] / "metrics.csv")
    write_csv(output / "per_run_generation_metrics.csv", records)
    write_csv(output / "generation_summary.csv", summaries)
    write_csv(output / "final_generation_summary.csv", final)
    write_csv(output / "novelty_diversity.csv", [{k: v for k, v in row.items() if "fitness" not in k} for row in summaries])
    write_csv(output / "historical_comparison.csv", comparisons)
    write_csv(output / "historical_comparison_status.csv", availability)
    plot_metrics(output, summaries)
    available = sum(row["status"] == "compared" for row in availability)
    validation = {"passed": True, "runs": 12, "population_records": 13200, "metric_rows": 132,
                  "aggregated_rows": 44, "ddof": 0, "protected_files_unchanged": len(manifest["protected_files_sha256"]),
                  "runner_body_unchanged": True, "settings_match_prior_framework_except_mutation_count": True,
                  "oracle_and_runtime_match_prior_framework": True,
                  "generation0_matches_prior_mutation1_for_all_seeds": True,
                  "historical_runs_available": available, "historical_runs_missing": 12 - available,
                  "historical_cells_compared": available * 22,
                  "historical_cells_differing": sum(row["exact_match"] is False for row in comparisons),
                  "analysis_sources_sha256": {p.name: sha256(p) for p in
                      (Path(__file__), Path(__file__).with_name("analyze_random_mutations.py"))},
                  "analysis_command": [sys.executable, *sys.argv]}
    json_file(output / "validation.json", validation)
    json_file(output / "future_random_baseline.json", {
        "purpose": "Use these reproducible random mutation 5/10 runs for future Random-vs-ESM comparisons",
        "status": "designated_random_baseline", "historical_results_superseded_for_future_comparisons_only": True,
        "esm_implemented_or_run": False, "runs": baseline_entries,
        "metrics_definition": {"novelty": "mean Hamming distance from WT, raw residue counts",
                               "diversity": "mean Hamming distance across 4950 unordered non-self pairs",
                               "seed_aggregation": "mean and descriptive SD, ddof=0"}})
    lines = ["# Reproducible random mutation 5 and 10", "",
             "All 12 requested runs completed with population 100 and generations 0–10. "
             "Each run saves configuration, seed, all 1,100 population records, and generation-wise "
             "max/mean fitness, novelty and diversity in `metrics.csv`. "
             "These runs are designated as the future random baseline; no ESM was implemented or run.", "",
             "The only pipeline change was adding 5 and 10 to accepted command-line mutation counts. "
             "The runner body, WT sequences, checkpoints, selection 50% of WT-or-better, crossover, "
             "one elite, mutation operator, seeding, CPU precision and batch sizes are unchanged. "
             "Initialization still uses WT plus 99 unique single mutants, as in the existing pipeline.", "",
             "## Generation 10", "", "Mean ± descriptive SD over seeds 1–3 (`ddof=0`). "
             "Novelty/diversity count amino-acid mismatches, without length normalization.", "",
             "| Protein | Mutation | Maximum fitness | Population mean fitness | Novelty | Diversity |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for row in final:
        values = [f"{row[f'{m}_mean']:.6f} ± {row[f'{m}_sd_ddof0']:.6f}" for m in METRICS]
        lines.append(f"| {row['task']} | {row['mutation_count']} | " + " | ".join(values) + " |")
    lines += ["", "## Historical comparison", "",
              f"Historical files available: {available}/12. "
              "Missing historical values and deltas remain blank in the comparison CSV, not zero or an equality claim.", ""]
    if available == 0:
        lines += ["**Historical 5/10 comparison could not be performed.** No historical mutation-5/10 files "
                  "were found in the current repository or available Git history, and none were available "
                  "in the supplied historical directory at analysis time. There is no basis to report "
                  "agreement, numerical differences or their causes. Existing mutation-1/3 files were not "
                  "substituted. The new baselines are valid independently of this unavailable comparison.", ""]
    else:
        lines += [f"Exactly {validation['historical_cells_differing']} of {available * 22} available "
                  "max/mean metric cells differ. Every old/new value, generation and delta is retained "
                  "without tolerance in [the comparison CSV](historical_comparison.csv). "
                  "Differences alone do not establish their cause.", ""]
    lines += [f"All {len(manifest['protected_files_sha256'])} pre-existing result/artifact files were "
              "verified unchanged by SHA-256, including prior reproducible runs and historical CSVs.", "",
              "## Validation and metric definitions", "",
              "Every raw result checksum and complete generation was checked. Configurations, oracle "
              "metadata/checksums and runtime match the prior reproducible 1/3 framework; generation-0 "
              "sequences and fitness match the corresponding mutation-1 run exactly for all seeds.", "",
              "Novelty is the mean distance to configured WT across 100 members. Diversity is the mean "
              "over all 4,950 unordered distinct-member pairs, independently checked using per-position "
              "residue counts. Each seed is calculated separately, then aggregated with ddof=0. "
              "These SDs are descriptive, not confidence intervals. The 12 configurations were each run once; "
              "this batch does not add repeatability tests or establish cross-platform bit identity.", "",
              "## Deliverables", "",
              "- [Raw runs](../raw/) with configuration, full populations, summary and per-run metrics.",
              "- [Generation summary](generation_summary.csv), [per-seed metrics](per_run_generation_metrics.csv), "
              "[final table CSV](final_generation_summary.csv), [novelty/diversity](novelty_diversity.csv).",
              "- [Historical comparison](historical_comparison.csv) and [availability status](historical_comparison_status.csv).",
              "- [Future random baseline registry](future_random_baseline.json) with run paths and checksums.",
              "- [Validation](validation.json) and [execution manifest](../execution_manifest.json).", "",
              "![Pab1 trajectories](Pab1_trajectories.png)", "",
              "![AMIE trajectories](AMIE_trajectories.png)", "",
              "## Commands used", "", "```bash", *manifest["commands"],
              f".venv/bin/python analysis_tools/analyze_mutation_5_10.py --input-dir {source.relative_to(ROOT)} "
              f"--output-dir {output.relative_to(ROOT)} --historical-dir {historical_dir.relative_to(ROOT)}",
              "```", ""]
    with (output / "REPORT.md").open("x") as file:
        file.write("\n".join(lines))
    print(json.dumps({"validation": validation, "final_generation": final}, indent=2))


if __name__ == "__main__":
    main()
