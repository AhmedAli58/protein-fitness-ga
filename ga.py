import math
import random


AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"


def mutate(sequence, mutation_count=1, seed=None):
    rng = random if seed is None else random.Random(seed)

    sequence = list(sequence)

    positions = rng.sample(
        range(len(sequence)),
        mutation_count
    )

    for position in positions:
        current = sequence[position]

        choices = [
            aa for aa in AMINO_ACIDS
            if aa != current
        ]

        sequence[position] = rng.choice(choices)

    return "".join(sequence)


def create_initial_population(
    wild_type,
    population_size=100,
    seed=1
):
    rng = random.Random(seed)

    population = [wild_type]
    seen = {wild_type}

    while len(population) < population_size:

        mutant = mutate(
            wild_type,
            mutation_count=1,
            seed=rng.randint(0, 1_000_000)
        )

        if mutant not in seen:
            seen.add(mutant)
            population.append(mutant)

    return population


def score_population(population, oracle):
    scores = oracle.score(population)

    return list(zip(population, scores))


def select_parents(
    scored_population,
    wild_type_fitness,
    top_fraction=0.5
):
    eligible = [
        item
        for item in scored_population
        if item[1] >= wild_type_fitness
    ]

    if not eligible:
        raise RuntimeError(
            "No candidate is at least as fit as WT."
        )

    eligible.sort(
        key=lambda item: item[1],
        reverse=True
    )

    number_to_keep = max(
        1,
        math.ceil(
            len(eligible) * top_fraction
        )
    )

    return eligible[:number_to_keep]


def one_point_crossover(
    parent_a,
    parent_b,
    seed=None
):
    rng = random if seed is None else random.Random(seed)

    cut = rng.randint(
        1,
        len(parent_a) - 1
    )

    return parent_a[:cut] + parent_b[cut:]


def get_elite(scored_population):
    return max(
        scored_population,
        key=lambda item: item[1]
    )


def hamming_distance(sequence_a, sequence_b):
    return sum(
        a != b
        for a, b in zip(
            sequence_a,
            sequence_b
        )
    )


def select_medium_survivors(
    scored_population,
    elite,
    wild_type_fitness,
    medium_count
):
    if medium_count == 0:
        return []

    eligible = [
        item
        for item in scored_population
        if item[1] >= wild_type_fitness
        and item[0] != elite[0]
    ]

    if not eligible:
        return []

    eligible.sort(
        key=lambda item: item[1],
        reverse=True
    )

    # Middle 50% of WT-or-better candidates
    n = len(eligible)

    start = int(n * 0.25)
    end = max(
        start + 1,
        int(n * 0.75)
    )

    medium_pool = eligible[start:end]

    selected = []

    while (
        medium_pool
        and len(selected) < medium_count
    ):

        best_candidate = None
        best_distance = -1

        for candidate in medium_pool:

            compare_to = [
                elite[0]
            ] + [
                item[0]
                for item in selected
            ]

            distance = min(
                hamming_distance(
                    candidate[0],
                    other
                )
                for other in compare_to
            )

            if distance > best_distance:
                best_distance = distance
                best_candidate = candidate

        selected.append(best_candidate)
        medium_pool.remove(best_candidate)

    return selected


def create_next_generation(
    scored_population,
    oracle,
    wild_type_fitness,
    population_size=100,
    mutation_count=1,
    seed=1,
    top_fraction=0.5,
    crossover=True,
    seen_sequences=None,
    medium_count=0,
    mutation_operator=None,
):
    rng = random.Random(seed)

    elite = get_elite(
        scored_population
    )

    parents = select_parents(
        scored_population,
        wild_type_fitness,
        top_fraction=top_fraction,
    )

    if seen_sequences is None:
        seen_sequences = {
            sequence
            for sequence, _ in scored_population
        }

    # Always generate 99 new children
    children = []
    children_seen = set()

    while len(children) < population_size - 1:

        parent_a = rng.choice(parents)[0]

        if crossover and len(parents) > 1:

            parent_b = rng.choice(parents)[0]

            while parent_b == parent_a:
                parent_b = rng.choice(parents)[0]

            child = one_point_crossover(
                parent_a,
                parent_b,
                seed=rng.randint(
                    0,
                    1_000_000
                ),
            )

        else:
            child = parent_a

        child = (mutate if mutation_operator is None else mutation_operator)(
            child,
            mutation_count=mutation_count,
            seed=rng.randint(
                0,
                1_000_000
            ),
        )

        if child in seen_sequences:
            continue

        if child in children_seen:
            continue

        children_seen.add(child)
        children.append(child)

    scored_children = score_population(
        children,
        oracle
    )

    seen_sequences.update(children)

    medium_survivors = select_medium_survivors(
        scored_population,
        elite,
        wild_type_fitness,
        medium_count,
    )

    scored_children.sort(
        key=lambda item: item[1],
        reverse=True
    )

    next_population = (
        [elite]
        + medium_survivors
    )

    remaining_places = (
        population_size
        - len(next_population)
    )

    next_population.extend(
        scored_children[:remaining_places]
    )

    return next_population
