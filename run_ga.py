import csv
from pathlib import Path

from ga import (
    create_initial_population,
    score_population,
    create_next_generation,
)
from oracle import TapeOracle


PAB1_WT = (
    "GNIFIKNLHPDIDNKALYDTFSVFGDILSSKIANDENGKSKGFGFVQFEEEGAAKEAIDALNGMLLNGQEIYVAP"
)


POPULATION_SIZE = 100
GENERATIONS = 10

# Reference mutation setting
MUTATION_COUNT = 1

# Reference selection setting
TOP_FRACTION = 0.50

# Reference crossover setting
CROSSOVER = True

# Independent runs
SEEDS = [1, 2, 3]


RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)


oracle = TapeOracle("Pab1")

wt_fitness = oracle.score(
    [PAB1_WT]
)[0]

print(
    "Pab1 WT fitness:",
    round(wt_fitness, 4)
)


for seed in SEEDS:

    print(
        f"\n=== Seed {seed} ==="
    )

    # -------------------------
    # Generation 0
    # -------------------------

    population = create_initial_population(
        PAB1_WT,
        population_size=POPULATION_SIZE,
        seed=seed,
    )

    scored_population = score_population(
        population,
        oracle,
    )

    # Remember everything already evaluated
    seen_sequences = set(population)

    rows = []

    # -------------------------
    # Generations 0 → 10
    # -------------------------

    for generation in range(
        GENERATIONS + 1
    ):

        best = max(
            scored_population,
            key=lambda item: item[1],
        )

        mean_fitness = sum(
            fitness
            for _, fitness
            in scored_population
        ) / len(scored_population)

        print(
            f"Generation {generation} | "
            f"Best: {best[1]:.4f} | "
            f"Mean: {mean_fitness:.4f}"
        )

        rows.append({
            "generation": generation,
            "best_fitness": best[1],
            "mean_fitness": mean_fitness,
            "best_sequence": best[0],
            "wt_fitness": wt_fitness,
            "seed": seed,
        })

        if generation == GENERATIONS:
            break

        scored_population = create_next_generation(
            scored_population=scored_population,
            oracle=oracle,
            wild_type_fitness=wt_fitness,
            population_size=POPULATION_SIZE,
            mutation_count=MUTATION_COUNT,

            # Properly independent generation seeds
            seed=(
                seed * 1000
                + generation
                + 1
            ),

            top_fraction=TOP_FRACTION,
            crossover=CROSSOVER,
            seen_sequences=seen_sequences,
        )

    # -------------------------
    # Save run
    # -------------------------

    output_file = (
        RESULTS_DIR
        / f"Pab1_reference_seed{seed}.csv"
    )

    with output_file.open(
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "generation",
                "best_fitness",
                "mean_fitness",
                "best_sequence",
                "wt_fitness",
                "seed",
            ],
        )

        writer.writeheader()
        writer.writerows(rows)

    print(
        "Saved:",
        output_file
    )