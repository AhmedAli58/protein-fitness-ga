from reproducibility import set_seed
from pathlib import Path
import time

import torch
import tape


# Folder containing the downloaded oracle models
ROOT = Path(__file__).resolve().parent
ORACLES_PATH = ROOT / "objectives" / "oracles"


def load_oracle(task):
    """Load the pretrained TAPE fitness model for one task."""
    task_path = ORACLES_PATH / task

    model = tape.ProteinBertForValuePrediction.from_pretrained(str(task_path))
    tokenizer = tape.TAPETokenizer(vocab="iupac")

    # Keep it simple: run on CPU
    model.to("cpu")
    model.eval()

    return model, tokenizer


def get_fitness(model, tokenizer, sequence):
    """Return the oracle fitness score for one protein sequence."""
    encoded = torch.tensor(
        [tokenizer.encode(sequence)]
    )

    with torch.no_grad():
        score = model(encoded)[0].item()

    return score


# Pab1 sequence from the file your supervisor sent
pab1_supervisor = (
    "GNIFIKNLHPDIDNKALYDTFSVFGDILSSKIANDENGKSKGFGFVQFEEEGAAKEAIDALNGMLLNGQEIYVAP"
)

# Pab1 sequence bundled with the downloaded oracle
pab1_oracle = (
    "GNIFIKNLHPDIDNKALYDTFSVFGDILSSKIAPDENGKSKGFGFVPFEEEGAAKEAIDALNGMLLNGQEIYVAP"
)

# AMIE sequence from your supervisor
amie = (
    "MRHGDISSSNDTVGVAVVNYKMPRLHTAAEVLDNARKIAEMIVGMKQGLPGMDLVVFPEYSLQGIMYDPAEMMETAVAIPGEETEIFSRACRKANVWGVFSLTGERHEEHPRKAPYNTLVLIDNNGEIVQKYRKIIPWCPIEGWYPGGQTYVSEGPKGMKISLIICDDGNYPEIWRDCAMKGAELIVRCQGYMYPAKDQQVMMAKAMAWANNCYVAVANAAGFDGVYSYFGHSAIIGFDGRTLGECGEEEMGIQYAQLSLSQIRDARANDQSQNHLFKILHRGYSGLQASGDGDRGLAECPFEFYRTWVTDAEKARENVERLTRSTTGVAQCPVGRLPEEG"
)


if __name__ == "__main__":
    set_seed(1)

    print("=== Sequence lengths ===")
    print("Pab1 supervisor:", len(pab1_supervisor))
    print("Pab1 oracle:", len(pab1_oracle))
    print("AMIE:", len(amie))


    print("\n=== Pab1 ===")

    start = time.time()

    pab1_model, pab1_tokenizer = load_oracle("Pab1")

    print(
        "Supervisor sequence fitness:",
        get_fitness(pab1_model, pab1_tokenizer, pab1_supervisor),
    )

    print(
        "Oracle sequence fitness:",
        get_fitness(pab1_model, pab1_tokenizer, pab1_oracle),
    )

    print("Time:", round(time.time() - start, 2), "seconds")


    print("\n=== AMIE ===")

    start = time.time()

    amie_model, amie_tokenizer = load_oracle("AMIE")

    print(
        "AMIE fitness:",
        get_fitness(amie_model, amie_tokenizer, amie),
    )

    print("Time:", round(time.time() - start, 2), "seconds")
