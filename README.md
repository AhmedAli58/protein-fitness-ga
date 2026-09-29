# Protein fitness optimization with a genetic algorithm

A genetic algorithm (GA) searches for Pab1 and AMIE protein sequences with higher
**predicted fitness**, scored by fixed TAPE oracle models. The project progressed
from a Random baseline to reproducible runs, then mutation, ESM, crossover and
selection comparisons.

## How it works

**initialize → score → select → crossover → mutate → score → next generation**

Generation 0 contains the supplied WT (wild type) plus 99 unique single mutants.
Parents come from the top fraction of candidates scoring at least as well as WT.
Parents are sampled uniformly; one elite survives unchanged. One-point crossover
combines two distinct parents when available. Previously evaluated sequences and
duplicate children are rejected; each update accepts 99 new children.

- **Random:** random distinct positions + uniformly random replacement amino acids.
- **ESM:** the same random-position rule + top-1 eligible replacement from
  `facebook/esm2_t30_150M_UR50D`, applied sequentially. ESM does not choose positions;
  both methods exclude the current residue. TAPE scores both methods.

## Setup and findings

Population **100**, **10** updates (saved generations 0–10), seeds **1, 2, 3**,
elitism **1**, one-point crossover, mutation counts **1 / 5 / 10** and parent
selection **50% / 20%**. Percentages apply to WT-or-better candidates, not all 100.
Mutation comparisons use crossover ON and selection 50%; operator comparisons
use mutation 1 and change only crossover ON/OFF or selection 50%/20%.

- ESM improved average final maximum and population-mean fitness in all six
  matched protein × mutation-count comparisons.
- Mutation 1 remained best among 1/5/10 by average final maximum.
- Selection 20% improved average maxima but reduced diversity; AMIE's population
  mean decreased slightly.
- Crossover clearly helped Random's maxima; ESM was mixed.
- Best tested setting by average final maximum: **mutation 1 + crossover ON +
  selection 20%**, for both proteins and strategies.

## Run

Use **Python 3.12.12** from the repository root. The pinned environment was
validated on macOS ARM64; cross-platform bit identity is not guaranteed.

```sh
python3.12 -m venv .venv
.venv/bin/python -B -m pip install -r requirements.txt
.venv/bin/python -B inputs/verify_setup.py
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B report_figures/figures.py --verify
```

Those checks need no model weights. Before running experiments, follow the short
[model setup instructions](inputs/README.md), then verify the downloaded files:

```sh
.venv/bin/python -B inputs/verify_setup.py --models

# One Random run and one CPU ESM run. Each output directory must be new.
.venv/bin/python -B experiments/run.py --task Pab1 --method Random --mutation-count 1 --seed 1 --output-dir results/local/random_m1_seed1
.venv/bin/python -B experiments/run.py --task Pab1 --method ESM --mutation-count 1 --seed 1 --output-dir results/local/esm_m1_seed1
```

Choose `--task AMIE`, mutation `5` or `10`, or seed `2`/`3` for the other runs.
At mutation 1, use `--crossover OFF` (selection 50%) or `--selection 20`
(crossover ON). To reproduce all **60 unique final runs**, including shared
controls, use `--all-final --output-dir results/local/final_repeat` instead of
individual setting arguments. The runner sets the recorded hash-seed environment;
all models run on CPU, and final results cannot be overwritten.

## Results

- [results/final/](results/final/README.md): approved final tables, per-seed metrics,
  model/configuration provenance and links to archived raw runs.
- [report_figures/](report_figures/GRAPH_INDEX.md): the 12 final maximum-fitness
  graphs, each as PNG and PDF. Lines are means over seeds 1–3; shading is ±1
  descriptive SD (`ddof=0`); the dotted line is the saved WT score.

To regenerate the figures from the compact saved data, without experiments:

```sh
.venv/bin/python -B report_figures/figures.py --output figures_reproduced
```

Use a new output directory outside `results/` and `report_figures/`.
The published figures remain unchanged.

## Limitations

Three seeds, two supplied WT constructs (Pab1: 75 residues; AMIE: 341), ten
updates, oracle-predicted fitness and **no wet-lab validation**. Results are
descriptive, not significance tests or proof of biological improvement.
Mutation 1 is best in this tested setup, not a universal optimum. Raw oracle
scores and unnormalized novelty/diversity should not be compared across proteins.
