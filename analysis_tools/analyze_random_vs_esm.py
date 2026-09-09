"""Compare the 18 authorized CPU ESM runs with saved reproducible random runs."""

import argparse
from collections import defaultdict
import csv
import gzip
import json
import math
import os
from pathlib import Path
import random
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis_tools.analyze_random_mutations import METRICS, distances, write_csv
from check_reproducibility import read_run
from experiments.esm_experiments import baseline_path
import ga
from reproducibility import sha256
from experiments.run_mutation3 import WILD_TYPES
from repository_layout import verify_saved_file


def verify_mutations(directory, config, populations, *, completion_name="esm_completed.json"):
    completion = json.loads((directory / completion_name).read_text())
    for name, digest in completion["files_sha256"].items():
        assert sha256(directory / name) == digest
    grouped = defaultdict(list)
    events_total = 0
    with gzip.open(directory / "esm_mutations.jsonl.gz", "rt") as handle:
        for line in handle:
            record = json.loads(line)
            grouped[record["generation"]].append(record)
            count = config["experiment"]["mutation_count"]
            assert record["mutation_count"] == count
            positions = random.Random(record["mutation_seed"]).sample(range(len(record["input_sequence"])), count)
            assert positions == [e["position_0based"] for e in record["events"]]
            replay = list(record["input_sequence"])
            for event in record["events"]:
                position = event["position_0based"]
                assert event["position_1based"] == position + 1
                assert event["context_before"] == "".join(replay)
                assert event["original_residue"] == replay[position]
                eligible = [aa for aa in ga.AMINO_ACIDS if aa != replay[position]]
                assert set(event["eligible_logits"]) == set(eligible)
                best = max(eligible, key=event["eligible_logits"].__getitem__)
                assert event["esm_top_prediction"] == event["final_replacement"] == best
                assert event["score_logit"] == event["eligible_logits"][best]
                assert 0 < event["replacement_probability"] <= 1
                assert 0 <= event["full_vocabulary_probability"] <= 1
                top_score = event["score_logit"]
                probability = 1 / math.fsum(math.exp(score-top_score) for score in event["eligible_logits"].values())
                assert math.isclose(probability, event["replacement_probability"], rel_tol=1e-6, abs_tol=1e-8)
                assert event["full_vocabulary_probability"] <= event["replacement_probability"]
                replay[position] = best
            assert "".join(replay) == record["output_sequence"]
            assert len(replay) == len(record["input_sequence"])
            assert ga.hamming_distance(record["input_sequence"], record["output_sequence"]) == count
            events_total += len(record["events"])
    assert events_total == completion["mutation_events"]
    assert sum(map(len, grouped.values())) == completion["attempts"]
    seen = {r["sequence"] for r in populations[0]}
    scored = [(r["sequence"], float(r["fitness"])) for r in populations[0]]
    # Replay the unchanged GA with recorded mutation outputs and saved fitness.
    # This checks parent sampling, crossover, duplicate rejection, sorting and elitism
    # without any new model prediction or scientific experiment.
    for generation in range(1, 11):
        attempts = iter(grouped[generation])
        accepted = set()
        class SavedOracle:
            def score(self, sequences):
                lookup = {r["sequence"]: float(r["fitness"]) for r in populations[generation]}
                return [lookup[s] for s in sequences]
        def recorded_mutation(sequence, mutation_count=1, seed=None):
            event = next(attempts)
            assert (sequence, mutation_count, seed) == (event["input_sequence"], event["mutation_count"], event["mutation_seed"])
            result = event["output_sequence"]
            expected = "rejected_previously_seen" if result in seen else (
                "rejected_duplicate_child" if result in accepted else "accepted")
            assert event["status"] == expected
            if expected == "accepted":
                accepted.add(result)
            return result
        scored = ga.create_next_generation(
            scored, SavedOracle(), config["oracle"]["wt_fitness"], population_size=100,
            mutation_count=config["experiment"]["mutation_count"],
            seed=config["experiment"]["generation_seeds"][generation - 1],
            top_fraction=config["experiment"]["top_fraction"],
            crossover=config["experiment"]["crossover"], seen_sequences=seen, medium_count=0,
            mutation_operator=recorded_mutation)
        assert next(attempts, None) is None and len(accepted) == 99
        assert scored == [(r["sequence"], float(r["fitness"])) for r in populations[generation]]
    return {"attempts": completion["attempts"], "events": events_total,
            "full_ga_replay_exact": True, "elapsed_seconds": completion["elapsed_seconds"]}


def plots(output, summaries, thresholds, *, tasks=None, mutation_counts=(1, 5, 10)):
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"Random": "#0072B2", "ESM": "#D55E00"}
    labels = {"max_fitness": "Maximum fitness", "mean_fitness": "Population mean fitness",
              "novelty": "Novelty: mean Hamming distance from WT",
              "diversity": "Diversity: mean pairwise Hamming distance"}
    for task in WILD_TYPES if tasks is None else tasks:
        for mutation in mutation_counts:
            fig, axes = plt.subplots(2, 2, figsize=(11, 7.2), constrained_layout=True)
            for ax, metric in zip(axes.flat, METRICS):
                for method in ("Random", "ESM"):
                    rows = [r for r in summaries if (r["task"], r["mutation_count"], r["method"]) == (task, mutation, method)]
                    x = np.array([r["generation"] for r in rows])
                    y = np.array([r[f"{metric}_mean"] for r in rows])
                    sd = np.array([r[f"{metric}_sd_ddof0"] for r in rows])
                    ax.plot(x, y, color=colors[method], label=method,
                            linestyle="--" if method == "Random" else "-",
                            marker="s" if method == "Random" else "o",
                            markersize=4 if method == "Random" else 3,
                            markerfacecolor="white" if method == "Random" else colors[method])
                    ax.fill_between(x, y-sd, y+sd, color=colors[method], alpha=0.16)
                if metric in ("max_fitness", "mean_fitness"):
                    ax.axhline(thresholds[task], color="#666666", linestyle="--", linewidth=1, label="WT")
                ax.set(title=labels[metric], xlabel="Generation", xticks=range(11),
                       ylabel="Raw oracle fitness" if "fitness" in metric else "Residue mismatches")
                ax.grid(alpha=0.2)
                ax.legend(fontsize=8)
            fig.suptitle(f"{task} · mutation {mutation} · Random vs CPU ESM\nSeeds 1–3: mean ± descriptive SD (ddof=0)")
            for extension in ("png", "pdf"):
                fig.savefig(output / f"{task}_mutation{mutation}_random_vs_esm.{extension}", dpi=180)
            plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--esm-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((args.esm_root / "execution_manifest.json").read_text())
    for name, digest in manifest["protected_files"].items():
        verify_saved_file(name, digest)
    records, per_seed, highest, audits = [], [], [], []
    thresholds = {}
    inputs = []
    esm_source = None
    esm_runtime = None
    for task in WILD_TYPES:
        for mutation in (1, 5, 10):
            for seed in (1, 2, 3):
                random_directory = baseline_path(task, mutation, seed)
                random_config, random_summaries, random_populations = read_run(random_directory)
                for method, directory in (("Random", random_directory),
                    ("ESM", args.esm_root / "raw" / f"{task}_mutation{mutation}_seed{seed}")):
                    config, summaries, populations = read_run(directory)
                    wt = config["oracle"]["wt_fitness"]
                    thresholds.setdefault(task, wt)
                    assert thresholds[task] == wt
                    assert config["experiment"]["wild_type"] == WILD_TYPES[task]
                    if method == "ESM":
                        if esm_source is None:
                            esm_source = config["provenance"]["source_sha256"]
                            esm_runtime = config["runtime"]
                        assert config["provenance"]["source_sha256"] == esm_source
                        assert config["runtime"] == esm_runtime
                        for name, version in random_config["runtime"]["packages"].items():
                            assert config["runtime"]["packages"][name] == version
                        for key in ("torch_num_threads", "torch_num_interop_threads",
                                    "deterministic_algorithms", "deterministic_warn_only"):
                            assert config["runtime"][key] == random_config["runtime"][key]
                        assert config["oracle"] == random_config["oracle"]
                        assert populations[0] == random_populations[0]
                        assert summaries[0] == random_summaries[0]
                        for key, value in random_config["experiment"].items():
                            if key != "mutation_method":
                                assert config["experiment"][key] == value
                        audits.append({"task": task, "mutation_count": mutation, "seed": seed,
                                       **verify_mutations(directory, config, populations)})
                    run_rows = []
                    for generation, population in enumerate(populations):
                        sequences = [r["sequence"] for r in population]
                        fitness = [float(r["fitness"]) for r in population]
                        assert len(set(sequences)) == 100
                        novelty, diversity = distances(sequences, WILD_TYPES[task])
                        row = {"method": method, "task": task, "mutation_count": mutation,
                               "seed": seed, "generation": generation, "max_fitness": max(fitness),
                               "mean_fitness": sum(fitness)/100, "novelty": novelty, "diversity": diversity,
                               "wt_fitness": wt}
                        records.append(row)
                        run_rows.append(row)
                    assert all(a["max_fitness"] <= b["max_fitness"] for a, b in zip(run_rows, run_rows[1:]))
                    final = run_rows[-1]
                    per_seed.append({**final, "generation0_max": run_rows[0]["max_fitness"],
                        "beats_wt": final["max_fitness"] > wt,
                        "improves_generation0": final["max_fitness"] > run_rows[0]["max_fitness"]})
                    best = max((r for population in populations for r in population), key=lambda r: float(r["fitness"]))
                    highest.append({"method": method, "task": task, "mutation_count": mutation,
                                    "seed": seed, "score": float(best["fitness"]),
                                    "first_generation": int(best["generation"]), "sequence": best["sequence"]})
                    if method == "ESM":
                        metrics_path = directory / "metrics.csv"
                        if metrics_path.exists():
                            with metrics_path.open(newline="") as handle:
                                assert list(csv.DictReader(handle)) == [
                                    {k: str(v) for k, v in r.items()} for r in run_rows]
                        else:
                            write_csv(metrics_path, run_rows)
                    inputs.append({"method": method, "run": str(directory.resolve().relative_to(ROOT)),
                                   "population_sha256": sha256(directory / "populations.csv"),
                                   "configuration_sha256": sha256(directory / "config.json")})
                    print(f"Validated {method} {task} mutation {mutation} seed {seed}", flush=True)
    assert len(records) == 396 and len(per_seed) == 36 and len(audits) == 18
    groups = defaultdict(list)
    for row in records:
        groups[(row["task"], row["mutation_count"], row["method"], row["generation"])].append(row)
    summaries = []
    display_order = lambda item: (list(WILD_TYPES).index(item[0][0]), item[0][1],
                                  {"Random": 0, "ESM": 1}[item[0][2]], item[0][3])
    for (task, mutation, method, generation), members in sorted(groups.items(), key=display_order):
        assert sorted(r["seed"] for r in members) == [1, 2, 3]
        result = {"task": task, "mutation_count": mutation, "method": method,
                  "generation": generation, "n_seeds": 3}
        for metric in METRICS:
            values = [r[metric] for r in members]
            result[f"{metric}_mean"] = float(np.mean(values))
            result[f"{metric}_sd_ddof0"] = float(np.std(values, ddof=0))
        summaries.append(result)
    finals = []
    for row in summaries:
        if row["generation"] != 10:
            continue
        key = (row["task"], row["mutation_count"], row["method"])
        members = [r for r in per_seed if (r["task"], r["mutation_count"], r["method"]) == key]
        bests = [r for r in highest if (r["task"], r["mutation_count"], r["method"]) == key]
        maximum = max(r["score"] for r in bests)
        finals.append({**row, **{f"seed{r['seed']}_final_max": r["max_fitness"] for r in members},
                       "seeds_beating_wt": sum(r["beats_wt"] for r in members),
                       "seeds_improving_generation0": sum(r["improves_generation0"] for r in members),
                       "worst_seed_final_max": min(r["max_fitness"] for r in members),
                       "highest_individual_score": maximum,
                       "highest_individual_seeds": ";".join(str(r["seed"]) for r in bests if r["score"] == maximum)})
    paired = []
    lookup = {(r["task"], r["mutation_count"], r["seed"], r["generation"], r["method"]): r for r in records}
    for row in records:
        if row["method"] == "ESM":
            key = (row["task"], row["mutation_count"], row["seed"], row["generation"])
            reference = lookup[(*key, "Random")]
            paired.append({k: row[k] for k in ("task", "mutation_count", "seed", "generation")}
                          | {f"{m}_esm_minus_random": row[m]-reference[m] for m in METRICS})
    for name, rows in (("per_run_generation_metrics", records), ("generation_summary", summaries),
                       ("final_per_seed", per_seed), ("final_summary", finals),
                       ("highest_individual_per_run", highest), ("paired_differences", paired),
                       ("mutation_log_audit", audits)):
        write_csv(args.output / f"{name}.csv", rows)
    plots(args.output, summaries, thresholds)
    write_report(args.output, args.esm_root, summaries, finals, thresholds, audits)
    (args.output / "validation.json").write_text(json.dumps({
        "complete_esm_runs": 18, "random_reference_runs": 18, "population_rows_per_method": 19800,
        "generation0_all_exact": True, "oracle_all_exact": True, "all_ga_replays_exact": True,
        "esm_source_and_runtime_identical_across_runs": True,
        "existing_dependency_versions_and_threads_match_random_baseline": True,
        "protected_files_unchanged": len(manifest["protected_files"]), "ddof": 0,
        "mutation_events_verified": sum(r["events"] for r in audits), "inputs": inputs,
        "analysis_script_sha256": sha256(Path(__file__))}, indent=2) + "\n")


def write_report(output, source, summaries, finals, thresholds, audits):
    lines = ["# Reproducible Random vs ESM mutation comparison", "",
             "18 CPU ESM runs completed: Pab1 and AMIE, mutation counts 1/5/10, seeds 1–3. "
             "Each retains 100 population members at every generation 0–10 (19,800 rows total). "
             "The matching 18 reproducible random runs were read from their existing directories and not rerun or overwritten.", "",
             "## Final generation (10)", "",
             "Mean ± descriptive SD across seeds 1–3 (ddof=0). Fitness is raw oracle output. "
             "Novelty is mean Hamming distance to WT; diversity is mean Hamming distance over the 4,950 unordered non-self population pairs. Distances are residue counts.", "",
             "| Protein | Mutations | Method | Maximum fitness | Population mean | Novelty | Diversity |",
             "|---|---:|---|---:|---:|---:|---:|"]
    for r in finals:
        cells = [f"{r[f'{m}_mean']:.6f} ± {r[f'{m}_sd_ddof0']:.6f}" for m in METRICS]
        lines.append(f"| {r['task']} | {r['mutation_count']} | {r['method']} | " + " | ".join(cells) + " |")
    lines += ["", "## Per-seed robustness", "", ", ".join(f"{t} WT fitness: {v:.17g}" for t,v in thresholds.items()) + ".",
              "Counts use strict > comparisons on unrounded values. Improvement means generation-10 maximum exceeds that seed's generation-0 maximum.", "",
              "| Protein | Mutations | Method | Seed 1 max | Seed 2 max | Seed 3 max | Beat WT | Improve G0 | Worst max | Highest score (seed) |",
              "|---|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in finals:
        lines.append(f"| {r['task']} | {r['mutation_count']} | {r['method']} | "
                     + " | ".join(f"{r[f'seed{s}_final_max']:.6f}" for s in (1,2,3))
                     + f" | {r['seeds_beating_wt']}/3 | {r['seeds_improving_generation0']}/3 | {r['worst_seed_final_max']:.6f} | "
                     + f"{r['highest_individual_score']:.6f} ({r['highest_individual_seeds']}) |")
    lines += ["", "Highest scores were searched over every saved population member and generation. "
              "[Per-run highest individuals](highest_individual_per_run.csv) includes sequences and the first generation observed.", "",
              "## Direct final comparisons", ""]
    for task in WILD_TYPES:
        for mutation in (1,5,10):
            pair = {r["method"]:r for r in finals if r["task"]==task and r["mutation_count"]==mutation}
            lines.append(f"- {task}, mutation {mutation}, ESM minus Random: " + ", ".join(
                f"{m.replace('_',' ')} {pair['ESM'][f'{m}_mean']-pair['Random'][f'{m}_mean']:+.6f}" for m in METRICS) + ".")
    lines += ["", "These are descriptive comparisons of three seeds per setting, not significance tests.", ""]
    for task in WILD_TYPES:
        lines += [f"## {task}: compact population-mean fitness table", "",
                  "Entries are mean ± descriptive SD across seeds. Full precision is retained in the CSVs.", "",
                  "| Generation | Random 1 | ESM 1 | Random 5 | ESM 5 | Random 10 | ESM 10 |",
                  "|---:|---:|---:|---:|---:|---:|---:|"]
        compact = []
        for generation in range(11):
            row = {"generation":generation}
            for mutation in (1,5,10):
                for method in ("Random","ESM"):
                    r = next(r for r in summaries if (r["task"],r["mutation_count"],r["method"],r["generation"])==(task,mutation,method,generation))
                    row[f"{method}_{mutation}"] = f"{r['mean_fitness_mean']:.6f} ± {r['mean_fitness_sd_ddof0']:.6f}"
            compact.append(row)
            lines.append("| " + " | ".join(map(str,row.values())) + " |")
        write_csv(output / f"{task}_compact_mean_fitness.csv",compact)
        lines += ["",f"## {task}: comparison plots", ""]
        for mutation in (1,5,10):
            lines += [f"![{task} mutation {mutation}]({task}_mutation{mutation}_random_vs_esm.png)", ""]
    lines += ["## Configuration and validation", "",
        "The validated `esm_mutation.py` is byte-for-byte unchanged. Checkpoint "
        "`facebook/esm2_t30_150M_UR50D`, revision `a695f6045e2e32885fa60af20c13cb35398ce30c`, "
        "runs on CPU in float32/eager/eval/inference mode with deterministic settings. "
        "Mutation positions use the original random sampling; replacements are sequential eligible top-1 predictions excluding the current residue.", "",
        "Each requested GA configuration was run once. Repeatability evidence includes the previous independent-process ESM operator validation, "
        "the current deterministic execution configuration and the complete saved-transition replay. "
        "Nine prelaunch tests passed, including an exact check that forwarding random mutation through the optional hook preserves generation output.", "",
        "Generation 0 retains the original random initialization and matches its paired random baseline exactly in ordered sequences and fitness. "
        "All oracle configurations/checkpoint hashes and GA parameters match except the offspring replacement operator: "
        "population 100, generations 0–10, 50% selection among WT-or-better candidates, elitism 1, one-point crossover ON, unchanged WT and seed formulas.", "",
        "All ESM runs use identical source hashes and runtime settings. Existing dependency versions, Torch thread counts and deterministic flags match the random baseline. "
        "The seven ESM dependencies installed during validation are additions. One recorded startup difference is `PYTHONHASHSEED=1` for the ESM workers, "
        "as in the validated operator tests; the saved random runs left it unset. The GA's sets serve only membership checks; sampling and population order "
        "come from seeded RNGs and ordered lists. All paired generation-0 populations and fitness values match exactly.", "",
        f"Audited {sum(r['attempts'] for r in audits):,} attempted children and {sum(r['events'] for r in audits):,} mutation events, including rejected duplicates. "
        "Every saved transition replayed exactly through the GA using logged mutations and saved fitness, verifying sampling, crossover, rejection, selection order and elitism without new inference.", "",
        "Logs are `raw/<protein>_mutation<count>_seed<seed>/esm_mutations.jsonl.gz`. Each event retains selected position, original residue, context, "
        "ESM top eligible prediction, logit, probability over 19 allowed residues, raw vocabulary probability, and final replacement. "
        "Each run also stores configuration, full populations, summary, metrics and completion hashes.", "",
        "## Commands", "", "```sh",
        ".venv/bin/python -B -m unittest test_reproducibility test_esm_mutation test_esm_integration",
        f".venv/bin/python -B experiments/esm_experiments.py --output-dir {source}",
        f".venv/bin/python -B analysis_tools/analyze_random_vs_esm.py --esm-root {source} --output {output}",
        "```", "", "The runner uses fresh sequential worker processes; exact worker commands and environment settings are in `execution_manifest.json`. "
        "Commands refuse existing output directories. Historical and random baseline outputs are preserved. No crossover or selection experiments were run.", ""]
    (output / "REPORT.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
