"""Shared execution/persistence for the existing GA experiment presets."""

import argparse
import csv
import json
from pathlib import Path

from ga import (
    AMINO_ACIDS, create_initial_population, create_next_generation, score_population,
)
from oracle import ORACLES_PATH, TapeOracle
from reproducibility import (
    ROOT, runtime_configuration, set_seed, sha256, source_provenance,
)


SUMMARY_FIELDS = [
    "generation", "best_fitness", "mean_fitness", "best_sequence", "wt_fitness", "seed",
]
POPULATION_FIELDS = ["generation", "individual", "sequence", "fitness", "seed"]


def write_json(path, value):
    with path.open("x") as file:
        json.dump(value, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


def run_experiment(*, task, wild_type, seed, output_dir, population_size=100,
                   generations=10, mutation_count=1, top_fraction=0.5,
                   crossover=True, medium_count=0, generation_mutation_factory=None,
                   mutation_metadata=None):
    # First run operation: model constructors also consume the PyTorch RNG.
    set_seed(seed)
    output_dir = Path(output_dir).resolve()
    if not output_dir.is_relative_to(ROOT):
        raise ValueError("Results must stay inside this repository")
    output_dir.mkdir(parents=True, exist_ok=False)

    oracle = TapeOracle(task)
    wt_fitness = oracle.score([wild_type])[0]
    configuration = {
        "schema_version": 1,
        "experiment": {
            "task": task, "wild_type": wild_type, "seed": seed,
            "population_size": population_size, "generations": generations,
            "mutation_count": mutation_count, "top_fraction": top_fraction,
            "crossover": crossover, "medium_count": medium_count,
            "amino_acids": AMINO_ACIDS,
            "initial_population": "WT plus unique single mutants",
            "initial_mutation_count": 1,
            "initial_population_seed": seed,
            "generation_seed_formula": "seed * 1000 + generation + 1 (generation starts at 0)",
            "generation_seeds": [seed * 1000 + g + 1 for g in range(generations)],
            "child_seed_range_inclusive": [0, 1_000_000],
            "selection": "fitness >= WT; stable descending sort; ceil(eligible * top_fraction), minimum 1",
            "parent_sampling": "uniform; distinct parent sequences for crossover",
            "crossover_method": "one point; cut uniformly in [1, sequence length - 1]",
            "mutation_method": "distinct positions; uniform amino acid excluding current residue",
            "elite_count": 1, "children_per_generation": population_size - 1,
            "duplicate_policy": "reject previously evaluated sequences and duplicate children",
            "medium_survivors": "greedy max-min Hamming distance from middle 50% of eligible non-elite candidates",
            "replacement": "elite, medium survivors, then highest-fitness children",
            "fitness": "raw TAPE value prediction; no normalization",
            "mean_fitness": "Python sum in population order / population size",
        },
        "oracle": {
            "class": "tape.ProteinBertForValuePrediction", "task": task,
            "path": str((ORACLES_PATH / task).relative_to(ROOT)),
            "files_sha256": {name: sha256(ORACLES_PATH / task / name)
                             for name in ("config.json", "pytorch_model.bin")},
            "model_config": oracle.model.config.to_dict(),
            "loading_info": oracle.loading_info,
            "tokenizer": "TAPETokenizer(iupac)",
            "tokenizer_vocab": oracle.tokenizer.vocab,
            "batch_size": 32, "wt_batch_size": 1,
            "device": oracle.device,
            "parameter_dtype": str(next(oracle.model.parameters()).dtype),
            "eval_mode": all(not module.training for module in oracle.model.modules()),
            "grad_enabled": False, "wt_fitness": wt_fitness,
        },
        "runtime": runtime_configuration(),
        "provenance": source_provenance(),
    }
    if mutation_metadata is not None:
        configuration["mutation_operator"] = mutation_metadata
        configuration["experiment"]["mutation_method"] = mutation_metadata["method"]
    write_json(output_dir / "config.json", configuration)

    population = create_initial_population(wild_type, population_size, seed=seed)
    scored_population = score_population(population, oracle)
    seen_sequences = set(population)

    with (output_dir / "summary.csv").open("x", newline="") as summary_file, \
            (output_dir / "populations.csv").open("x", newline="") as population_file:
        summary = csv.DictWriter(summary_file, fieldnames=SUMMARY_FIELDS)
        populations = csv.DictWriter(population_file, fieldnames=POPULATION_FIELDS)
        summary.writeheader()
        populations.writeheader()
        for generation in range(generations + 1):
            best = max(scored_population, key=lambda item: item[1])
            mean_fitness = sum(fitness for _, fitness in scored_population) / len(scored_population)
            summary.writerow({
                "generation": generation, "best_fitness": best[1],
                "mean_fitness": mean_fitness, "best_sequence": best[0],
                "wt_fitness": wt_fitness, "seed": seed,
            })
            populations.writerows({
                "generation": generation, "individual": index,
                "sequence": sequence, "fitness": fitness, "seed": seed,
            } for index, (sequence, fitness) in enumerate(scored_population))
            summary_file.flush()
            population_file.flush()
            print(f"{task} seed {seed} | Generation {generation} | "
                  f"Best: {best[1]:.4f} | Mean: {mean_fitness:.4f}", flush=True)
            if generation == generations:
                break
            scored_population = create_next_generation(
                scored_population=scored_population, oracle=oracle,
                wild_type_fitness=wt_fitness, population_size=population_size,
                mutation_count=mutation_count, seed=seed * 1000 + generation + 1,
                top_fraction=top_fraction, crossover=crossover,
                seen_sequences=seen_sequences, medium_count=medium_count,
                mutation_operator=(generation_mutation_factory(generation + 1, seen_sequences)
                                   if generation_mutation_factory is not None else None),
            )
    write_json(output_dir / "completed.json", {
        "generations_saved": generations + 1,
        "population_rows": population_size * (generations + 1),
        "files_sha256": {name: sha256(output_dir / name)
                         for name in ("config.json", "summary.csv", "populations.csv")},
    })
    return output_dir


def run_preset(*, wild_types, population_size, generations, mutation_count,
               top_fraction, crossover, seeds, medium_count=0):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", nargs="+", choices=list(wild_types), default=list(wild_types))
    parser.add_argument("--seeds", nargs="+", type=int, default=seeds)
    parser.add_argument("--mutation-count", type=int, choices=(1, 3, 5, 10), default=mutation_count)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory inside this repo; existing directories are refused")
    args = parser.parse_args()
    root = args.output_dir.resolve()
    if not root.is_relative_to(ROOT):
        parser.error("--output-dir must stay inside this repository")
    root.mkdir(parents=True, exist_ok=False)
    for task in args.tasks:
        for seed in args.seeds:
            run_experiment(
                task=task, wild_type=wild_types[task], seed=seed,
                output_dir=root / f"{task}_mutation{args.mutation_count}_seed{seed}",
                population_size=population_size, generations=generations,
                mutation_count=args.mutation_count, top_fraction=top_fraction,
                crossover=crossover, medium_count=medium_count,
            )
