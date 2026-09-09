import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reproducibility import set_seed
from ga import create_initial_population, score_population
from oracle import TapeOracle


PAB1_WT = (
    "GNIFIKNLHPDIDNKALYDTFSVFGDILSSKIANDENGKSKGFGFVQFEEEGAAKEAIDALNGMLLNGQEIYVAP"
)


if __name__ == "__main__":
    set_seed(1)

    oracle = TapeOracle("Pab1")

    population = create_initial_population(
        PAB1_WT,
        population_size=10,
        seed=1
    )

    scored_population = score_population(
        population,
        oracle
    )


    for sequence, fitness in scored_population:
        print(round(fitness, 4), sequence)

        from ga import select_parents

    wt_fitness = scored_population[0][1]

    parents = select_parents(
        scored_population,
        wt_fitness,
        top_fraction=0.5
    )

    print("\nSelected parents:")
    for sequence, fitness in parents:
        print(round(fitness, 4), sequence)


    from ga import create_next_generation

    next_population = create_next_generation(
        scored_population=scored_population,
        oracle=oracle,
        wild_type_fitness=wt_fitness,
        population_size=10,
        mutation_count=1,
        seed=1,
    )

    print("\nNext generation:")

    for sequence, fitness in next_population:
        print(round(fitness, 4), sequence)

    print("\nPopulation size:", len(next_population))

    current_population = next_population

    for generation in range(2, 3):
        current_population = create_next_generation(
            scored_population=current_population,
            oracle=oracle,
            wild_type_fitness=wt_fitness,
            population_size=10,
            mutation_count=1,
            seed=generation,
        )

        best = max(
            current_population,
            key=lambda item: item[1]
        )

        mean_fitness = sum(
            fitness for _, fitness in current_population
        ) / len(current_population)

        print(f"\nGeneration {generation}")
        print("Best fitness:", round(best[1], 4))
        print("Mean fitness:", round(mean_fitness, 4))
        print("Population size:", len(current_population))
