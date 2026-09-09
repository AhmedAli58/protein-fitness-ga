import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


RESULTS_DIR = Path("results")

files = [
    RESULTS_DIR / "Pab1_reference_seed1.csv",
    RESULTS_DIR / "Pab1_reference_seed2.csv",
    RESULTS_DIR / "Pab1_reference_seed3.csv",
]

all_best = []
generations = None
wt_fitness = None

for file in files:
    run_best = []

    with file.open() as f:
        reader = csv.DictReader(f)

        current_generations = []

        for row in reader:
            current_generations.append(int(row["generation"]))
            run_best.append(float(row["best_fitness"]))
            wt_fitness = float(row["wt_fitness"])

    generations = current_generations
    all_best.append(run_best)

all_best = np.array(all_best)

mean_best = all_best.mean(axis=0)
std_best = all_best.std(axis=0)

plt.figure(figsize=(8, 5))

plt.plot(
    generations,
    mean_best,
    marker="o",
    label="Reference GA"
)

plt.fill_between(
    generations,
    mean_best - std_best,
    mean_best + std_best,
    alpha=0.2
)

plt.axhline(
    wt_fitness,
    linestyle="--",
    label="Wild type"
)

plt.xlabel("Generation")
plt.ylabel("Maximum fitness")
plt.title("Pab1 reference GA")
plt.legend()
plt.tight_layout()

plt.savefig("Pab1_reference_max_fitness.png", dpi=200)

plt.show()