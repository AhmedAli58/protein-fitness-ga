"""Validate and summarize saved crossover/selection ablations; no model inference."""

import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ga
from analysis_tools.analyze_random_mutations import METRICS, distances, write_csv
from analysis_tools.analyze_random_vs_esm import verify_mutations
from check_reproducibility import read_run
from experiment import write_json
from experiments.operator_experiments import compare_configuration, protected_sources
from reproducibility import sha256
from experiments.run_mutation3 import WILD_TYPES
from repository_layout import verify_saved_file, verify_reproducibility_controls


COMPARISONS = {"crossover": ("reference", "crossover_off", "ON", "OFF"),
               "selection": ("reference", "selection20", "50%", "20%")}


def replay_random(config, populations):
    scored = [(r["sequence"], float(r["fitness"])) for r in populations[0]]
    seen = {s for s, _ in scored}
    for generation in range(1, 11):
        class SavedOracle:
            def score(self, sequences):
                fitness = {r["sequence"]: float(r["fitness"]) for r in populations[generation]}
                return [fitness[s] for s in sequences]
        scored = ga.create_next_generation(
            scored, SavedOracle(), config["oracle"]["wt_fitness"],
            population_size=100, mutation_count=1,
            seed=config["experiment"]["generation_seeds"][generation-1],
            top_fraction=config["experiment"]["top_fraction"],
            crossover=config["experiment"]["crossover"], seen_sequences=seen, medium_count=0)
        assert scored == [(r["sequence"], float(r["fitness"])) for r in populations[generation]]


def load_and_validate(path, method):
    config, summaries, populations = read_run(path)
    exp = config["experiment"]
    assert exp["population_size"] == 100 and exp["generations"] == 10
    assert exp["mutation_count"] == 1 and exp["elite_count"] == 1 and exp["medium_count"] == 0
    assert exp["wild_type"] == WILD_TYPES[exp["task"]]
    for name, digest in config["oracle"]["files_sha256"].items():
        assert sha256(ROOT / config["oracle"]["path"] / name) == digest
    assert config["oracle"]["device"] == "cpu" and config["oracle"]["eval_mode"]
    assert config["runtime"]["deterministic_algorithms"]
    audit = {"run": str(path.relative_to(ROOT)), "method": method, "full_ga_replay_exact": True}
    if (path / "operator_completed.json").exists():
        completion = json.loads((path / "operator_completed.json").read_text())
        for name, digest in completion["files_sha256"].items():
            assert sha256(path / name) == digest
    if method == "ESM":
        name = "operator_completed.json" if (path / "operator_completed.json").exists() else "esm_completed.json"
        audit.update(verify_mutations(path, config, populations, completion_name=name))
    else:
        replay_random(config, populations)
        audit.update(attempts="", events="", elapsed_seconds="")
    metrics = []
    for generation, population in enumerate(populations):
        sequences = [r["sequence"] for r in population]
        assert len(set(sequences)) == 100
        assert all(set(s) <= set(ga.AMINO_ACIDS) for s in sequences)
        fitness = [float(r["fitness"]) for r in population]
        novelty, diversity = distances(sequences, exp["wild_type"])
        metrics.append({"task": exp["task"], "method": method, "seed": exp["seed"],
                        "generation": generation, "max_fitness": max(fitness),
                        "mean_fitness": sum(fitness)/100, "novelty": novelty, "diversity": diversity,
                        "wt_fitness": config["oracle"]["wt_fitness"]})
    assert all(a["max_fitness"] <= b["max_fitness"] for a, b in zip(metrics, metrics[1:]))
    assert metrics[0]["novelty"] == 0.99
    best = max((r for p in populations for r in p), key=lambda r: float(r["fitness"]))
    return config, populations, metrics, best, audit


def aggregate(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r["comparison"], r["task"], r["method"], r["setting"], r["generation"])].append(r)
    output = []
    for (comparison, task, method, setting, generation), members in groups.items():
        assert sorted(r["seed"] for r in members) == [1, 2, 3]
        row = dict(comparison=comparison, task=task, method=method, setting=setting,
                   generation=generation, n_seeds=3)
        for metric in METRICS:
            values = [r[metric] for r in members]
            row[f"{metric}_mean"] = float(np.mean(values))
            row[f"{metric}_sd_ddof0"] = float(np.std(values, ddof=0))
        output.append(row)
    return output


def make_plots(output, summaries, thresholds):
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for comparison, (_, _, first, second) in COMPARISONS.items():
        fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
        for i, task in enumerate(WILD_TYPES):
            for j, method in enumerate(("Random", "ESM")):
                ax = axes[i, j]
                for setting, color, style in ((first, "#0072B2", "--"), (second, "#D55E00", "-")):
                    rows = [r for r in summaries if (r["comparison"], r["task"], r["method"], r["setting"])
                            == (comparison, task, method, setting)]
                    x = np.array([r["generation"] for r in rows])
                    y = np.array([r["max_fitness_mean"] for r in rows])
                    sd = np.array([r["max_fitness_sd_ddof0"] for r in rows])
                    ax.plot(x, y, color=color, linestyle=style, marker="s" if setting == first else "o",
                            markersize=4, markerfacecolor="white" if setting == first else color,
                            label=f"{comparison.capitalize()} {setting}")
                    ax.fill_between(x, y-sd, y+sd, color=color, alpha=0.15)
                ax.axhline(thresholds[task], color="#666666", linestyle=":", label="WT")
                ax.set(title=f"{task} · {method}", xlabel="Generation", ylabel="Maximum oracle fitness", xticks=range(11))
                ax.grid(alpha=0.2)
                ax.legend(fontsize=8)
        fig.suptitle(f"{comparison.capitalize()} {first} vs {second} · mutation 1\nSeeds 1–3: mean ± descriptive SD (ddof=0)")
        for extension in ("png", "pdf"):
            fig.savefig(output / f"{comparison}_max_fitness.{extension}", dpi=180)
        plt.close(fig)


def report(output, source, summaries, finals, contrasts, mutation_finals, reference_checks):
    lines = ["# Reproducible GA operator comparisons", "",
             "Both batches are complete. Mutation count is 1 throughout: crossover ON/OFF at selection 50%, "
             "and selection 50%/20% with one-point crossover ON. All populations contain 100 members at generations 0–10.", "",
             "Six current-environment Random references were rerun once and shared by both comparisons. "
             "Six existing ESM references were reused. The Random package inventory had gained seven ESM dependencies; "
             "the saved ESM runtime matched exactly. Every actual comparison matches all experiment, oracle, runtime, "
             "mutation metadata and schema fields except its requested factor. Command/commit/source inventory are recorded provenance, not experimental parameters.", "",
             "## Final generation", "", "Mean ± descriptive SD across seeds 1–3 (`ddof=0`). "
             "Novelty/diversity are raw residue counts: mean Hamming distance from WT / mean over 4,950 unordered non-self pairs.", "",
             "| Comparison | Protein | Method | Setting | Maximum fitness | Population mean | Novelty | Diversity |",
             "|---|---|---|---|---:|---:|---:|---:|"]
    for r in finals:
        values = [f"{r[f'{m}_mean']:.6f} ± {r[f'{m}_sd_ddof0']:.6f}" for m in METRICS]
        lines.append(f"| {r['comparison']} | {r['task']} | {r['method']} | {r['setting']} | " + " | ".join(values) + " |")
    lines += ["", "## Per-seed maxima and robustness", "",
              "Strict unrounded > defines improvement over generation 0 and beating WT. Highest individual covers every saved member and generation.", "",
              "| Comparison | Protein | Method | Setting | Seed 1 | Seed 2 | Seed 3 | Improve G0 | Beat WT | Worst max | Highest (seed) |",
              "|---|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in finals:
        lines.append(f"| {r['comparison']} | {r['task']} | {r['method']} | {r['setting']} | "
                     + " | ".join(f"{r[f'seed{s}_final_max']:.6f}" for s in (1,2,3))
                     + f" | {r['seeds_improving_generation0']}/3 | {r['seeds_beating_wt']}/3 | {r['worst_seed_final_max']:.6f} | "
                     + f"{r['highest_individual_score']:.6f} ({r['highest_individual_seeds']}) |")
    lines += ["", "## Factor effects", "", "Differences are OFF minus ON or 20% minus 50%.", "",
              "| Comparison | Protein | Method | Δ final max | Δ population mean | Δ novelty | Δ diversity | Matched max wins/ties/losses |",
              "|---|---|---|---:|---:|---:|---:|---|"]
    for r in contrasts:
        lines.append(f"| {r['comparison']} | {r['task']} | {r['method']} | "
                     + " | ".join(f"{r[f'{m}_difference']:+.6f}" for m in METRICS)
                     + f" | {r['wins']}/{r['ties']}/{r['losses']} |")
    for comparison, (_, _, first, second) in COMPARISONS.items():
        lines += ["", f"## {comparison.capitalize()}: maximum fitness", "",
                  f"![{comparison}]({comparison}_max_fitness.png)", ""]
        for task in WILD_TYPES:
            lines += [f"### {task}: compact population mean", "",
                      f"| Generation | Random {first} | Random {second} | ESM {first} | ESM {second} |",
                      "|---:|---:|---:|---:|---:|"]
            compact = []
            for generation in range(11):
                row = {"generation": generation}
                for method in ("Random", "ESM"):
                    for setting in (first, second):
                        r = next(r for r in summaries if (r["comparison"], r["task"], r["method"], r["setting"], r["generation"])
                                 == (comparison, task, method, setting, generation))
                        row[f"{method}_{setting}"] = f"{r['mean_fitness_mean']:.6f} ± {r['mean_fitness_sd_ddof0']:.6f}"
                compact.append(row)
                lines.append("| " + " | ".join(map(str, row.values())) + " |")
            write_csv(output / f"{comparison}_{task}_compact_mean_fitness.csv", compact)
    lines += ["", "## Combined mutation / crossover / selection summary", "",
              "The mutation-range rows retain the completed prior Random-vs-ESM study; mutation count varies with crossover ON and selection 50%. "
              "The two new ablations vary one factor at mutation 1. These are not a full factorial design, so interactions with mutation 5/10 are untested.", "",
              "| Protein | Setting | Random max ± SD | ESM max ± SD | ESM−Random max | Random population mean | ESM population mean |",
              "|---|---|---:|---:|---:|---:|---:|"]
    combined = []
    for task in WILD_TYPES:
        for setting, mutation, comparison, factor in (
            ("mutation 1 / ON / 50%", 1, None, None),
            ("mutation 5 / ON / 50%", 5, None, None),
            ("mutation 10 / ON / 50%", 10, None, None),
            ("mutation 1 / OFF / 50%", 1, "crossover", "OFF"),
            ("mutation 1 / ON / 20%", 1, "selection", "20%")):
            pair = {}
            for method in ("Random", "ESM"):
                if comparison is None:
                    r = next(r for r in mutation_finals if r["task"] == task and r["method"] == method and int(r["mutation_count"]) == mutation)
                else:
                    r = next(r for r in finals if (r["task"],r["method"],r["comparison"],r["setting"]) == (task,method,comparison,factor))
                pair[method] = r
                combined.append(dict(task=task, setting=setting, method=method,
                    **{f"{m}_{suffix}": float(r[f"{m}_{suffix}"]) for m in METRICS for suffix in ("mean", "sd_ddof0")}))
            a, b = pair["Random"], pair["ESM"]
            cells = [f"{float(r['max_fitness_mean']):.6f} ± {float(r['max_fitness_sd_ddof0']):.6f}" for r in (a,b)]
            cells += [f"{float(b['max_fitness_mean'])-float(a['max_fitness_mean']):+.6f}"]
            cells += [f"{float(r['mean_fitness_mean']):.6f} ± {float(r['mean_fitness_sd_ddof0']):.6f}" for r in (a,b)]
            lines.append(f"| {task} | {setting} | " + " | ".join(cells) + " |")
    write_csv(output / "combined_strategy_summary.csv", combined)
    lines += ["", "Three seeds provide descriptive evidence, not statistical significance or experimentally measured function. "
              "Raw fitness scales and unnormalized Hamming distances should not be compared directly across proteins. "
              "The same numeric seed does not guarantee the same downstream random draws after crossover or parent-pool changes.", "",
              "## Validation and provenance", "",
              "- Every full population, ordered summary, checkpoint hash and comparison configuration passed validation.",
              "- All 36 unique runs replayed exactly through the unchanged GA using saved oracle values; ESM events also verify position sampling, exclusion, top-1 logits and duplicate rejection.",
              "- Generation-0 sequences and fitness match exactly within every matched comparison.",
              "- Novelty/diversity were recalculated from full populations; an independent column-count identity checks each pairwise sum.",
              "- Random reference reruns versus their previous saved results: " + ("all population and summary CSVs match byte-for-byte." if all(r["populations_byte_exact"] and r["summary_byte_exact"] for r in reference_checks) else "differences are listed in reference_rerun_checks.csv."),
              "- Both validated mutation operators, GA, initialization, WT, oracle and seeding code are unchanged. No uniform crossover or additional factor combinations were run.",
              "- Random retains its unset PYTHONHASHSEED and ESM retains PYTHONHASHSEED=1; within each strategy both comparison sides have identical runtime configurations.",
              "- Historical outputs are hash-protected. All new outputs are in a new directory. No merge was performed.", "",
              "## Commands", "", "```sh",
              f"caffeinate -i .venv/bin/python -B experiments/operator_experiments.py --output-dir {source.relative_to(ROOT)}",
              f".venv/bin/python -B analysis_tools/analyze_operators.py --input-dir {source.relative_to(ROOT)} --output-dir {output.relative_to(ROOT)}",
              "```", "", "Exact worker commands, reference reuse decisions and source hashes are in ../execution_manifest.json. "
              "All CSVs retain full precision; figures are also saved as PDF.", ""]
    with (output / "REPORT.md").open("x") as handle:
        handle.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    source, output = args.input_dir.resolve(), args.output_dir.resolve()
    assert source.is_relative_to(ROOT) and output.is_relative_to(ROOT) and not output.exists()
    finished = json.loads((source / "batch_finished.json").read_text())
    assert finished["all_complete"], "Incomplete/exhausted runs require diagnosis; do not aggregate as full runs"
    manifest = json.loads((source / "execution_manifest.json").read_text())
    for name, digest in manifest["scientific_source_sha256"].items():
        if name == "reproducibility.py":
            verify_reproducibility_controls(digest)
        else:
            verify_saved_file(name, digest)
    for name, digest in manifest["protected_files"].items():
        verify_saved_file(name, digest)
    cache, references, variants, reference_checks = {}, {}, {}, []
    for r in manifest["reference_audit"]:
        key = (r["method"], r["task"], r["seed"])
        references[key] = ROOT / r["reference"]
        if not r["reused"]:
            old, new = ROOT / r["historical_reference"], ROOT / r["reference"]
            reference_checks.append(dict(method=key[0], task=key[1], seed=key[2],
                populations_byte_exact=sha256(old / "populations.csv") == sha256(new / "populations.csv"),
                summary_byte_exact=sha256(old / "summary.csv") == sha256(new / "summary.csv")))
    for job in manifest["jobs"]:
        if job["variant"] != "reference":
            variants[(job["variant"], job["method"], job["task"], job["seed"])] = ROOT / job["output"]
    paths = {p: key[0] for key, p in references.items()}
    paths.update({p: key[1] for key, p in variants.items()})
    for path, method in paths.items():
        cache[path] = load_and_validate(path, method)
        print(f"Validated {path.name}", flush=True)
    records, per_seed, bests, thresholds = [], [], [], {}
    for comparison, (_, variant, first, second) in COMPARISONS.items():
        for task in WILD_TYPES:
            for method in ("Random", "ESM"):
                for seed in (1,2,3):
                    ref = references[(method, task, seed)]
                    alt = variants[(variant, method, task, seed)]
                    rc, rp, _, _, _ = cache[ref]
                    ac, ap, _, _, _ = cache[alt]
                    compare_configuration(ac, rc, variant)
                    assert rp[0] == ap[0]
                    for setting, path in ((first, ref), (second, alt)):
                        config, pop, metrics, best, audit = cache[path]
                        thresholds[task] = config["oracle"]["wt_fitness"]
                        rows = [dict(comparison=comparison, setting=setting, **r) for r in metrics]
                        records.extend(rows)
                        final = rows[-1]
                        per_seed.append({**final, "generation0_max": rows[0]["max_fitness"],
                            "improves_generation0": final["max_fitness"] > rows[0]["max_fitness"],
                            "beats_wt": final["max_fitness"] > thresholds[task]})
                        bests.append(dict(comparison=comparison, task=task, method=method, setting=setting,
                            seed=seed, score=float(best["fitness"]), first_generation=int(best["generation"]), sequence=best["sequence"]))
    summaries = aggregate(records)
    finals = []
    for r in summaries:
        if r["generation"] != 10:
            continue
        key = tuple(r[k] for k in ("comparison", "task", "method", "setting"))
        members = [s for s in per_seed if tuple(s[k] for k in ("comparison", "task", "method", "setting")) == key]
        maximum = max(s["max_fitness"] for s in members)
        finals.append({**r, **{f"seed{s['seed']}_final_max": s["max_fitness"] for s in members},
                       "seeds_improving_generation0": sum(s["improves_generation0"] for s in members),
                       "seeds_beating_wt": sum(s["beats_wt"] for s in members),
                       "worst_seed_final_max": min(s["max_fitness"] for s in members),
                       "highest_individual_score": maximum,
                       "highest_individual_seeds": ";".join(str(s["seed"]) for s in members if s["max_fitness"] == maximum)})
    paired, contrasts = [], []
    for comparison, (_, _, first, second) in COMPARISONS.items():
        for task in WILD_TYPES:
            for method in ("Random", "ESM"):
                pair = {r["setting"]: r for r in finals if (r["comparison"], r["task"], r["method"]) == (comparison, task, method)}
                a, b = pair[first], pair[second]
                deltas = [b[f"seed{s}_final_max"]-a[f"seed{s}_final_max"] for s in (1,2,3)]
                contrasts.append(dict(comparison=comparison, task=task, method=method,
                    **{f"{m}_difference": b[f"{m}_mean"]-a[f"{m}_mean"] for m in METRICS},
                    wins=sum(d>0 for d in deltas), ties=sum(d==0 for d in deltas), losses=sum(d<0 for d in deltas)))
                for seed in (1,2,3):
                    for generation in range(11):
                        p = {r["setting"]: r for r in records if (r["comparison"], r["task"], r["method"], r["seed"], r["generation"]) == (comparison, task, method, seed, generation)}
                        paired.append(dict(comparison=comparison, task=task, method=method, seed=seed, generation=generation,
                            **{f"{m}_difference": p[second][m]-p[first][m] for m in METRICS}))
    assert len(cache) == 36 and len(records) == 528 and len(finals) == 16
    output.mkdir(parents=True, exist_ok=False)
    for path, (_, _, metrics, _, _) in cache.items():
        if path.is_relative_to(source):
            target = path / "metrics.csv"
            if target.exists():
                with target.open() as handle:
                    assert list(csv.DictReader(handle)) == [{k:str(v) for k,v in r.items()} for r in metrics]
            else:
                write_csv(target, metrics)
    for name, rows in (("per_run_generation_metrics", records), ("generation_summary", summaries),
                       ("final_summary", finals), ("final_per_seed", per_seed), ("highest_individuals", bests),
                       ("paired_differences", paired), ("factor_effects", contrasts),
                       ("reference_rerun_checks", reference_checks), ("run_audit", [r[4] for r in cache.values()])):
        write_csv(output / f"{name}.csv", rows)
    with (ROOT / "results/reproducible_esm_20260908/analysis/final_summary.csv").open() as handle:
        mutation_finals = list(csv.DictReader(handle))
    make_plots(output, summaries, thresholds)
    report(output, source, summaries, finals, contrasts, mutation_finals, reference_checks)
    write_json(output / "validation.json", {
        "passed": True, "new_runs": len(manifest["jobs"]), "unique_runs_analyzed": len(cache),
        "population_rows": 1100*len(cache), "comparison_generation_rows": len(records),
        "all_ga_replays_exact": True, "all_comparison_configurations_exact_except_factor": True,
        "all_generation0_populations_exact": True, "pairwise_distance_independent_check": True,
        "protected_files_unchanged": len(manifest["protected_files"]), "sd_ddof": 0,
        "esm_events_verified": sum(r[4]["events"] for r in cache.values() if r[4]["method"] == "ESM"),
        "source_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (
            Path(__file__), ROOT / "analysis_tools/analyze_random_vs_esm.py")},
        "inputs": [{"run": str(p.relative_to(ROOT)), "config_sha256": sha256(p / "config.json"),
                    "populations_sha256": sha256(p / "populations.csv")} for p in cache]})


if __name__ == "__main__":
    main()
