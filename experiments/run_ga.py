import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiment import run_preset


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


if __name__ == "__main__":
    run_preset(
        wild_types={"Pab1": PAB1_WT},
        population_size=POPULATION_SIZE,
        generations=GENERATIONS,
        mutation_count=MUTATION_COUNT,
        top_fraction=TOP_FRACTION,
        crossover=CROSSOVER,
        seeds=SEEDS,
        medium_count=0,
    )
