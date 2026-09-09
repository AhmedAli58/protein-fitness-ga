"""Analyze saved GA populations; never loads an oracle or runs experiments."""

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_reproducibility import read_run
from reproducibility import sha256
from experiments.run_mutation3 import WILD_TYPES
from repository_layout import verify_saved_file, verify_source_file

METRICS = ("max_fitness", "mean_fitness", "novelty", "diversity")


def write_csv(path, rows):
    with path.open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def distances(sequences, wild_type):
    """Raw residue mismatch counts; pairwise mean excludes self-pairs."""
    n, length = len(sequences), len(wild_type)
    assert n == 100 and all(len(sequence) == length for sequence in sequences)
    encoded = np.frombuffer("".join(sequences).encode("ascii"), dtype=np.uint8).reshape(n, length)
    wt = np.frombuffer(wild_type.encode("ascii"), dtype=np.uint8)
    novelty = float(np.count_nonzero(encoded != wt, axis=1).mean())
    pair_distances = np.count_nonzero(encoded[:, None, :] != encoded[None, :, :], axis=2)
    pair_sum = int(pair_distances[np.triu_indices(n, k=1)].sum())
    diversity = pair_sum / (n * (n - 1) // 2)
    # Independent column-count identity checks the pair denominator and exclusions.
    ordered_sum = sum(n * n - int(np.square(np.unique(column, return_counts=True)[1]).sum())
                      for column in encoded.T)
    assert ordered_sum == 2 * pair_sum
    assert 0 <= novelty <= length and 0 <= diversity <= length
    return novelty, diversity


def aggregate(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["task"], row["mutation_count"], row["generation"])].append(row)
    result = []
    for (task, mutation, generation), members in sorted(groups.items()):
        assert sorted(row["seed"] for row in members) == [1, 2, 3]
        row = {"task": task, "mutation_count": mutation, "generation": generation, "n_seeds": 3}
        for metric in METRICS:
            values = [member[metric] for member in members]
            mean, sd = float(np.mean(values)), float(np.std(values, ddof=0))
            reference_sd = math.sqrt(sum((value - mean)**2 for value in values) / 3)
            assert math.isclose(sd, reference_sd, rel_tol=1e-14, abs_tol=1e-15)
            row[f"{metric}_mean"] = mean
            row[f"{metric}_sd_ddof0"] = sd
        result.append(row)
    return result


def comparison_summaries(comparisons):
    groups = defaultdict(list)
    for row in comparisons:
        groups[(row["task"], row["mutation_count"], row["seed"], row["metric"])].append(row)
    result = []
    for (task, mutation, seed, metric), members in sorted(groups.items()):
        differences = [row for row in members if not row["exact_match"]]
        result.append({
            "task": task, "mutation_count": mutation, "seed": seed, "metric": metric,
            "differing_generations": ";".join(str(row["generation"]) for row in differences),
            "differing_generation_count": len(differences),
            "first_differing_generation": differences[0]["generation"] if differences else "",
            "max_absolute_difference": max(row["absolute_difference"] for row in members),
            "final_generation_delta_new_minus_old": members[-1]["delta_new_minus_old"],
            "best_sequence_differing_generations": ";".join(str(row["generation"]) for row in members
                                                              if not row["best_sequence_match"]),
        })
    return result


def aggregate_comparison(comparisons):
    groups = defaultdict(list)
    for row in comparisons:
        groups[(row["task"], row["mutation_count"], row["generation"], row["metric"])].append(row)
    result = []
    for (task, mutation, generation, metric), members in sorted(groups.items()):
        row = {"task": task, "mutation_count": mutation, "generation": generation,
               "metric": metric, "n_seeds": 3}
        for source in ("historical", "reproducible"):
            values = [member[f"{source}_value"] for member in members]
            row[f"{source}_mean"] = float(np.mean(values))
            row[f"{source}_sd_ddof0"] = float(np.std(values, ddof=0))
        row["mean_delta_new_minus_old"] = row["reproducible_mean"] - row["historical_mean"]
        row["sd_delta_new_minus_old"] = row["reproducible_sd_ddof0"] - row["historical_sd_ddof0"]
        result.append(row)
    return result


def plots(output, summaries, comparison):
    # Keep matplotlib's writable cache inside this repository.
    import os
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache" / "matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {1: "#0072B2", 3: "#D55E00"}
    for name, metrics in (("fitness_trajectories", ("max_fitness", "mean_fitness")),
                          ("novelty_diversity", ("novelty", "diversity"))):
        fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
        for row, task in enumerate(("Pab1", "AMIE")):
            for col, metric in enumerate(metrics):
                ax = axes[row, col]
                for mutation in (1, 3):
                    data = [r for r in summaries if r["task"] == task and r["mutation_count"] == mutation]
                    x = np.array([r["generation"] for r in data])
                    y = np.array([r[f"{metric}_mean"] for r in data])
                    sd = np.array([r[f"{metric}_sd_ddof0"] for r in data])
                    ax.plot(x, y, marker="o", markersize=3, color=colors[mutation],
                            label=f"Mutation {mutation}: reproducible")
                    ax.fill_between(x, y - sd, y + sd, color=colors[mutation], alpha=0.15)
                    if metric in ("max_fitness", "mean_fitness"):
                        old = [r for r in comparison if r["task"] == task
                               and r["mutation_count"] == mutation and r["metric"] == metric]
                        ax.plot(x, [r["historical_mean"] for r in old], linestyle="--",
                                color=colors[mutation], label=f"Mutation {mutation}: historical")
                ax.set(title=f"{task} — {metric.replace('_', ' ')}", xlabel="Generation")
                ax.set_ylabel("Hamming distance (residues)" if metric in ("novelty", "diversity")
                              else "Oracle fitness")
                ax.set_xticks(range(11))
                ax.grid(alpha=0.2)
                ax.legend(fontsize=8)
        fig.suptitle("Seeds 1–3: mean; shaded bands show descriptive SD (ddof=0)")
        fig.savefig(output / f"{name}.png", dpi=180)
        fig.savefig(output / f"{name}.pdf")
        plt.close(fig)


def report(output, source, final, comparisons, comparison_summary, validation, manifest):
    lines = [
        "# Reproducible random-mutation experiments — 2026-09-08", "",
        "All 12 requested runs completed: Pab1 and AMIE, mutation 1 and 3, seeds 1–3. "
        "Every run retains all 100 population members for generations 0–10 (13,200 records total). "
        "GA code and parameters were unchanged from the reproducible branch at `f2ca6e9`. "
        "No ESM was run.", "",
        "## Final generation (10)", "",
        "Values are the mean ± descriptive SD across three seeds (`ddof=0`). "
        "Fitness is in raw oracle units; Hamming distances count residues.", "",
        "| Protein | Mutation count | Maximum fitness | Population mean fitness | Novelty | Diversity |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in final:
        cells = [f"{row[f'{metric}_mean']:.6f} ± {row[f'{metric}_sd_ddof0']:.6f}" for metric in METRICS]
        lines.append(f"| {row['task']} | {row['mutation_count']} | " + " | ".join(cells) + " |")
    lines += ["", "These are descriptive comparisons from three runs per setting, not significance tests.", ""]
    for task in ("Pab1", "AMIE"):
        one = next(row for row in final if row["task"] == task and row["mutation_count"] == 1)
        three = next(row for row in final if row["task"] == task and row["mutation_count"] == 3)
        deltas = ", ".join(f"{metric.replace('_', ' ')} {three[f'{metric}_mean'] - one[f'{metric}_mean']:+.6f}"
                           for metric in METRICS)
        lines.append(f"- {task}, mutation 3 minus mutation 1 at generation 10: {deltas}.")
    lines += [
        "", "![Fitness trajectories](fitness_trajectories.png)", "",
        "![Novelty and diversity](novelty_diversity.png)", "",
        "## Historical comparison", "",
        f"{validation['historical_metric_cells_differing']} of 264 max/mean fitness cells differ exactly. "
        "No tolerance, rounding or filtering is used to declare equality. "
        "All 30 original historical CSVs remain byte-for-byte unchanged.", "",
        "The following table gives every differing generation for each trajectory. "
        "Deltas are reproducible minus historical; the complete old/new scalar values are in "
        "[historical_differences.csv](historical_differences.csv).", "",
        "| Protein | Mutation | Seed | Metric | Differing generations | Maximum absolute delta | Generation-10 delta |",
        "| --- | ---: | ---: | --- | --- | ---: | ---: |",
    ]
    for row in comparison_summary:
        lines.append(f"| {row['task']} | {row['mutation_count']} | {row['seed']} | {row['metric']} | "
                     f"{row['differing_generations'] or 'none'} | {row['max_absolute_difference']:.17g} | "
                     f"{row['final_generation_delta_new_minus_old']:.17g} |")
    lines += ["", "Best-sequence trajectory differences (independent of small score differences):", ""]
    for row in comparison_summary:
        if row["metric"] == "max_fitness":
            lines.append(f"- {row['task']}, mutation {row['mutation_count']}, seed {row['seed']}: "
                         f"generations {row['best_sequence_differing_generations'] or 'none'}.")
    lines += [
        "", "### Can the old nondeterministic implementation explain the differences?", "",
        "It provides a plausible numerical explanation, but not a proven attribution. "
        "The old GA already explicitly seeded initialization, parent sampling, crossover and mutation, "
        "and used `eval()` for the oracle. Missing global seeds alone do not establish that random "
        "genetic operations or dropout caused these differences. The currently used checkpoints "
        "have no missing weights; their random construction is overwritten by loaded parameters.", "",
        "The old workflow lacked strict deterministic settings and saved no full populations, "
        "runtime versions, thread configuration or checkpoint hashes. Changes in numerical kernels "
        "or environment can produce small fitness differences. Exact WT eligibility and rank-based "
        "selection can then amplify small score differences into different parent pools and trajectories. "
        "The historical summaries alone cannot distinguish these causes from an unrecorded historical "
        "configuration or code difference.", "",
        "A concrete sensitivity is present in the new Pab1 generation 0: the WT-in-population score is "
        "`0.8428624868392944`, versus a standalone WT threshold of `0.842862606048584` "
        "(difference `-1.1920928955078125e-7`). WT is therefore ineligible under the unchanged comparison. "
        "Seeds 2 and 3 have six eligible candidates, selecting three parents; if the WT's historical "
        "batched score had crossed the threshold, seven candidates would select four parents. "
        "Seed 1 has seven eligible candidates, so adding WT would retain four parents. "
        "This is consistent with a possible early divergence mechanism, but the historical WT-in-batch "
        "scores were not saved, so it is not verified. "
        "See [the boundary diagnostics](initial_selection_boundary_diagnostics.csv). "
        "No eligibility tolerance or fitness adjustment was introduced.", "",
        "## Methods and validation", "",
        "- Fixed configuration: population 100; generations 0–10; top 50% of WT-or-better "
        "candidates using ceil; one-point crossover on; one elite; zero medium survivors. "
        "The original WT sequences, local checkpoints, single-mutant initialization, mutation "
        "operator, generation seed schedule, CPU/float32 scoring and batch size 32 are unchanged.",
        "- Novelty: mean raw Hamming distance to configured WT over 100 population members.",
        "- Diversity: mean raw Hamming distance over all 4,950 unordered distinct-member pairs. "
        "An independent residue-count calculation verifies every pairwise distance sum.",
        "- Seed aggregation: arithmetic mean and descriptive SD with `ddof=0` for each metric "
        "within each protein/mutation/generation. Populations are not pooled across seeds. "
        "Distances are not normalized for protein length.",
        "- All run completion checksums, configuration settings, checkpoint hashes, sequence lengths, "
        "population sizes, generation indices, finite scores and recomputed fitness summaries passed. "
        "Initial populations and fitness match between mutation 1 and 3 for each protein/seed.",
        "- The new Pab1 mutation-1 seed-1 summary and full population CSVs are byte-identical "
        "to the earlier two-run reproducibility check. No extra experiments were needed for analysis.",
        "- Historical full populations were never saved, so historical novelty/diversity and "
        "full-population sequence differences cannot be calculated. New novelty/diversity is fully recoverable.",
        "- Exact reproducibility remains scoped to this source, checkpoints, hardware and software. "
        "No run-to-run nondeterminism was observed in the prior check or its seed-1 replay here. "
        "The other 11 configurations were each run once as requested.", "",
        "## Files and commands", "",
        "- [Raw runs](../raw/), each with configuration, summary, population and completion files.",
        "- [Generation-wise summary](generation_summary.csv) and [per-seed metrics](per_run_generation_metrics.csv).",
        "- [Final-generation CSV](final_generation_summary.csv) and [novelty/diversity CSV](novelty_diversity.csv).",
        "- [All historical comparisons](historical_comparison.csv), "
        "[per-run comparison summary](historical_comparison_by_run.csv), and "
        "[historical/new seed aggregates](historical_aggregate_comparison.csv).",
        "- [Validation](validation.json) and [execution manifest](../execution_manifest.json).",
        "- Plots are also available as PDF: [fitness](fitness_trajectories.pdf), "
        "[novelty/diversity](novelty_diversity.pdf).", "",
        "Commands executed from the repository root (existing output directories cannot be reused):", "",
        "```bash", *manifest["commands"],
        f".venv/bin/python analysis_tools/analyze_random_mutations.py --input-dir {source.relative_to(ROOT)} "
        f"--output-dir {output.relative_to(ROOT)}", "```", "",
    ]
    with (output / "REPORT.md").open("x") as file:
        file.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    source, output = args.input_dir.resolve(), args.output_dir.resolve()
    assert source.is_relative_to(ROOT) and output.is_relative_to(ROOT)
    assert not output.exists(), "Use a new analysis directory; never overwrite results"
    manifest = json.loads((source / "execution_manifest.json").read_text())
    for name, digest in manifest["historical_sha256"].items():
        verify_saved_file(name, digest)
    for name, digest in manifest["source_sha256"].items():
        verify_source_file(name, digest)
    metrics, comparisons, configurations, boundaries = [], [], [], []
    initial_populations = {}
    for task in ("Pab1", "AMIE"):
        for mutation in (1, 3):
            for seed in (1, 2, 3):
                directory = source / "raw" / f"mutation{mutation}" / f"{task}_mutation{mutation}_seed{seed}"
                config, summaries, populations = read_run(directory)
                expected = {"task": task, "seed": seed, "mutation_count": mutation,
                            "population_size": 100, "generations": 10, "top_fraction": 0.5,
                            "crossover": True, "elite_count": 1, "medium_count": 0,
                            "wild_type": WILD_TYPES[task]}
                assert all(config["experiment"][key] == value for key, value in expected.items())
                assert config["provenance"]["source_sha256"] == manifest["source_sha256"]
                assert config["oracle"]["eval_mode"] and config["oracle"]["device"] == "cpu"
                assert config["oracle"]["loading_info"] == {"missing_keys": [], "unexpected_keys": [], "error_msgs": []}
                assert config["runtime"]["deterministic_algorithms"]
                configurations.append(config)
                initial_populations[(task, mutation, seed)] = populations[0]
                old_name = f"{task}_{'reference' if mutation == 1 else 'mutation3'}_seed{seed}.csv"
                old_path = ROOT / "results" / old_name
                with old_path.open(newline="") as file:
                    historical = list(csv.DictReader(file))
                assert [int(row["generation"]) for row in historical] == list(range(11))
                for generation, (summary, population, old) in enumerate(zip(summaries, populations, historical)):
                    sequences = [row["sequence"] for row in population]
                    assert len(set(sequences)) == 100
                    assert all(set(sequence) <= set(config["experiment"]["amino_acids"]) for sequence in sequences)
                    fitness = [float(row["fitness"]) for row in population]
                    novelty, diversity = distances(sequences, WILD_TYPES[task])
                    row = {"task": task, "mutation_count": mutation, "seed": seed,
                           "generation": generation, "population_size": 100,
                           "max_fitness": max(fitness), "mean_fitness": sum(fitness) / 100,
                           "novelty": novelty, "diversity": diversity}
                    if generation == 0:
                        assert novelty == 0.99 and sequences[0] == WILD_TYPES[task]
                        threshold = config["oracle"]["wt_fitness"]
                        eligible_count = sum(value >= threshold for value in fitness)
                        boundaries.append({
                            "task": task, "mutation_count": mutation, "seed": seed,
                            "wt_threshold": threshold, "wt_population_fitness": fitness[0],
                            "wt_population_minus_threshold": fitness[0] - threshold,
                            "wt_is_eligible": fitness[0] >= threshold,
                            "eligible_count": eligible_count,
                            "selected_parent_count": max(1, math.ceil(eligible_count * 0.5)),
                            "historical_initial_max_delta_new_minus_old": row["max_fitness"] - float(old["best_fitness"]),
                            "historical_initial_mean_delta_new_minus_old": row["mean_fitness"] - float(old["mean_fitness"]),
                        })
                    metrics.append(row)
                    assert int(old["seed"]) == seed
                    for metric, column in (("max_fitness", "best_fitness"), ("mean_fitness", "mean_fitness")):
                        a, b = float(old[column]), float(summary[column])
                        assert math.isfinite(a) and math.isfinite(b)
                        comparisons.append({
                            "task": task, "mutation_count": mutation, "seed": seed,
                            "generation": generation, "metric": metric,
                            "historical_value": a, "reproducible_value": b,
                            "exact_match": a == b, "delta_new_minus_old": b - a,
                            "absolute_difference": abs(b - a),
                            "best_sequence_match": old["best_sequence"] == summary["best_sequence"],
                            "historical_wt_fitness": float(old["wt_fitness"]),
                            "reproducible_wt_fitness": float(summary["wt_fitness"]),
                            "historical_file": str(old_path.relative_to(ROOT)),
                            "reproducible_file": str((directory / "summary.csv").relative_to(ROOT)),
                        })
    assert len(metrics) == 132 and len(comparisons) == 264
    assert all(config["runtime"] == configurations[0]["runtime"] for config in configurations)
    for task in ("Pab1", "AMIE"):
        oracles = [c["oracle"] for c in configurations if c["experiment"]["task"] == task]
        assert all(oracle == oracles[0] for oracle in oracles)
        for name, digest in oracles[0]["files_sha256"].items():
            assert sha256(ROOT / oracles[0]["path"] / name) == digest
        for seed in (1, 2, 3):
            assert initial_populations[(task, 1, seed)] == initial_populations[(task, 3, seed)]
    prior = ROOT / "reproducibility_tests/pab1_mutation1_seed1_20260908/run1/Pab1_mutation1_seed1"
    current = source / "raw/mutation1/Pab1_mutation1_seed1"
    repeat_matches = {name: sha256(prior / name) == sha256(current / name)
                      for name in ("summary.csv", "populations.csv")}
    assert all(repeat_matches.values()), "Seed-1 result no longer matches the reproducibility check"
    summaries = aggregate(metrics)
    final = [row for row in summaries if row["generation"] == 10]
    comparison_summary = comparison_summaries(comparisons)
    historical_aggregate = aggregate_comparison(comparisons)
    output.mkdir(parents=True, exist_ok=False)
    for name, rows in (
        ("per_run_generation_metrics.csv", metrics), ("generation_summary.csv", summaries),
        ("final_generation_summary.csv", final),
        ("novelty_diversity.csv", [{key: value for key, value in row.items()
                                   if "fitness" not in key} for row in summaries]),
        ("historical_comparison.csv", comparisons),
        ("historical_differences.csv", [row for row in comparisons if not row["exact_match"]]),
        ("historical_comparison_by_run.csv", comparison_summary),
        ("historical_aggregate_comparison.csv", historical_aggregate),
        ("initial_selection_boundary_diagnostics.csv", boundaries),
    ):
        write_csv(output / name, rows)
    plots(output, summaries, historical_aggregate)
    validation = {
        "passed": True, "runs": 12, "generations_per_run": 11,
        "population_rows": 13200, "per_run_metric_rows": len(metrics),
        "aggregated_generation_rows": len(summaries), "seed_sd_ddof": 0,
        "historical_metric_cells_compared": len(comparisons),
        "historical_metric_cells_differing": sum(not row["exact_match"] for row in comparisons),
        "historical_files_unchanged": len(manifest["historical_sha256"]),
        "original_python_sources_unchanged": True, "configs_and_checkpoint_hashes_validated": True,
        "same_initial_populations_between_mutations": True,
        "pab1_seed1_matches_prior_reproducibility_check": repeat_matches,
        "pairwise_distance_independent_count_check": True,
        "analysis_source_sha256": sha256(Path(__file__)),
        "analysis_command": [sys.executable, *sys.argv],
    }
    with (output / "validation.json").open("x") as file:
        json.dump(validation, file, indent=2, allow_nan=False)
        file.write("\n")
    report(output, source, final, comparisons, comparison_summary, validation, manifest)
    print(json.dumps({"validation": validation, "final_generation": final,
                      "historical_comparison_by_run": comparison_summary}, indent=2))


if __name__ == "__main__":
    main()
