import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


RESULTS_DIR = Path("results")
PLOTS_DIR = Path("plots")
PLOTS_DIR.mkdir(exist_ok=True)


def load_runs(setting, metric):
    files = sorted(
        RESULTS_DIR.glob(f"AMIE_{setting}_seed*.csv")
    )

    if len(files) != 3:
        raise RuntimeError(
            f"Expected 3 AMIE files for {setting}, found {len(files)}"
        )

    runs = []
    generations = None
    wt_fitness = None

    for file in files:
        values = []
        current_generations = []

        with file.open() as f:
            reader = csv.DictReader(f)

            for row in reader:
                current_generations.append(
                    int(row["generation"])
                )

                values.append(
                    float(row[metric])
                )

                wt_fitness = float(
                    row["wt_fitness"]
                )

        generations = current_generations
        runs.append(values)

    return (
        np.array(generations),
        np.array(runs),
        wt_fitness,
    )


def make_plot(
    setting_a,
    name_a,
    setting_b,
    name_b,
    experiment_name,
    metric,
):
    generations, runs_a, wt = load_runs(
        setting_a,
        metric
    )

    _, runs_b, _ = load_runs(
        setting_b,
        metric
    )

    mean_a = runs_a.mean(axis=0)
    std_a = runs_a.std(axis=0)

    mean_b = runs_b.mean(axis=0)
    std_b = runs_b.std(axis=0)

    plt.figure(figsize=(8, 5))

    line_a = plt.plot(
        generations,
        mean_a,
        marker="o",
        label=name_a,
    )[0]

    plt.fill_between(
        generations,
        mean_a - std_a,
        mean_a + std_a,
        alpha=0.2,
        color=line_a.get_color(),
    )

    line_b = plt.plot(
        generations,
        mean_b,
        marker="o",
        label=name_b,
    )[0]

    plt.fill_between(
        generations,
        mean_b - std_b,
        mean_b + std_b,
        alpha=0.2,
        color=line_b.get_color(),
    )

    plt.axhline(
        wt,
        linestyle="--",
        label="Wild type",
    )

    if metric == "best_fitness":
        ylabel = "Maximum fitness"
        metric_name = "max"
    else:
        ylabel = "Mean fitness"
        metric_name = "mean"

    plt.xlabel("Generation")
    plt.ylabel(ylabel)
    plt.title(f"AMIE: {experiment_name}")
    plt.legend()
    plt.tight_layout()

    output_file = (
        PLOTS_DIR
        / f"AMIE_{experiment_name}_{metric_name}.png"
    )

    plt.savefig(
        output_file,
        dpi=200
    )

    plt.close()

    print("Saved:", output_file)


experiments = [
    (
        "reference",
        "1 mutation",
        "mutation3",
        "3 mutations",
        "Mutation 1 vs 3",
    ),
    (
        "reference",
        "Crossover ON",
        "crossover_off",
        "Crossover OFF",
        "Crossover ON vs OFF",
    ),
    (
        "reference",
        "Top 50%",
        "selection20",
        "Top 20%",
        "Selection 50 vs 20",
    ),
    (
        "reference",
        "Elite only",
        "diversity",
        "Elite + medium-good",
        "Elite vs diversity",
    ),
]


for (
    setting_a,
    name_a,
    setting_b,
    name_b,
    experiment_name,
) in experiments:

    make_plot(
        setting_a,
        name_a,
        setting_b,
        name_b,
        experiment_name,
        metric="best_fitness",
    )

    make_plot(
        setting_a,
        name_a,
        setting_b,
        name_b,
        experiment_name,
        metric="mean_fitness",
    )./.venv/bin/python plot_amie.py