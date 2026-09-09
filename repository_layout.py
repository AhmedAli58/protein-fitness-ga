"""Resolve documented moves without changing immutable experiment manifests."""

import ast
from functools import lru_cache
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
PRE_CLEANUP_COMMIT = "2b6cb532415ccdae208c240aa47c36dba2931753"
EXPERIMENT_NAMES = (
    "run_ga.py", "run_amie.py", "run_mutation3.py", "run_crossover_off.py",
    "run_selection20.py", "esm_experiments.py", "operator_experiments.py",
)
LEGACY_NAMES = ("plot_amie.py", "plot_pab1.py", "plot_comparison.py", "run_diversity.py")
TEST_NAMES = (
    "test_reproducibility.py", "test_esm_mutation.py", "test_esm_integration.py",
    "test_operator_experiments.py", "test_population.py",
)
MOVED = {**{n: "experiments/" + n for n in EXPERIMENT_NAMES},
         **{n: "docs/legacy/scripts/" + n for n in LEGACY_NAMES},
         **{n: "tests/" + n for n in TEST_NAMES}}
for name in ("Pab1_1_mutation_vs_3_mutations.png", "Pab1_Crossover_ON_vs_OFF.png",
             "Pab1_reference_max_fitness.png"):
    MOVED[name] = "docs/legacy/figures/" + name
for setting in ("Crossover ON vs OFF", "Elite vs diversity", "Mutation 1 vs 3", "Selection 50 vs 20"):
    for metric in ("max", "mean"):
        name = f"AMIE_{setting}_{metric}.png"
        MOVED["plots/" + name] = "docs/legacy/figures/" + name


def resolve_recorded_path(path):
    path = Path(path)
    relative = path.relative_to(ROOT) if path.is_absolute() else path
    if ".." in relative.parts:
        raise ValueError("Recorded paths must remain inside the repository")
    return ROOT / MOVED.get(relative.as_posix(), relative.as_posix())


def file_digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify_saved_file(path, expected):
    """Data must exist now and match exactly; never substitute Git data."""
    current = resolve_recorded_path(path)
    if file_digest(current) != expected:
        raise AssertionError(f"Saved file checksum mismatch: {path}")
    return current


@lru_cache(maxsize=None)
def recorded_source(name, expected, commit=None):
    """Verify the source that produced a saved run, not today's edited source."""
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix != ".py":
        raise ValueError("Only repository-relative Python sources can use Git provenance")
    revisions = [commit] if commit else subprocess.check_output(
        ["git", "log", "--format=%H", PRE_CLEANUP_COMMIT, "--", name], cwd=ROOT, text=True
    ).splitlines()
    for revision in revisions:
        result = subprocess.run(["git", "show", f"{revision}:{name}"], cwd=ROOT, capture_output=True)
        if result.returncode == 0 and hashlib.sha256(result.stdout).hexdigest() == expected:
            return result.stdout
    raise AssertionError(f"No matching recorded Git source: {name} ({expected})")


def verify_source_file(name, expected, commit=None):
    current = resolve_recorded_path(name)
    if current.is_file() and file_digest(current) == expected:
        return "current_or_relocated"
    recorded_source(name, expected, commit)
    return "archived_source"


def verify_reproducibility_controls(expected):
    """Only source inventory metadata may differ from the recorded RNG controls."""
    def controls(source):
        tree = ast.parse(source)
        tree.body = [n for n in tree.body if not (
            isinstance(n, ast.FunctionDef) and n.name == "source_provenance")]
        return ast.dump(tree)
    assert controls(recorded_source("reproducibility.py", expected)) == controls(
        (ROOT / "reproducibility.py").read_text()), "Randomness/runtime controls changed"
