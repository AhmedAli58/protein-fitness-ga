"""Run-wide RNG control and execution provenance."""

import hashlib
import importlib.metadata
import os
import platform
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch


ROOT = Path(__file__).resolve().parent


def set_seed(seed):
    """Call before model construction or GA operations for every independent run.

    Explicit local GA seeds retain their original streams. Unseeded helper calls
    use Python's seeded global stream. No device, precision or thread changes.
    """
    if not isinstance(seed, int) or not 0 <= seed < 2**32:
        raise ValueError("seed must be an integer in [0, 2**32)")
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    # Raise on unsupported nondeterministic operations, rather than silently warn.
    torch.use_deterministic_algorithms(True)


def sha256(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def runtime_configuration():
    return {
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": dict(sorted(
            (dist.metadata["Name"], dist.version)
            for dist in importlib.metadata.distributions()
        )),
        "torch_num_threads": torch.get_num_threads(),
        "torch_num_interop_threads": torch.get_num_interop_threads(),
        "torch_build": torch.__config__.show(),
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        "deterministic_warn_only": torch.is_deterministic_algorithms_warn_only_enabled(),
        "cudnn_benchmark": torch.backends.cudnn.benchmark,
        "cudnn_deterministic": torch.backends.cudnn.deterministic,
        "environment": {key: os.environ.get(key) for key in (
            "PYTHONHASHSEED", "CUBLAS_WORKSPACE_CONFIG", "OMP_NUM_THREADS",
            "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
        )},
    }


def source_provenance():
    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, text=True
        ).strip()

    return {
        "command": [sys.executable, *sys.argv],
        "git_commit": git("rev-parse", "HEAD"),
        "git_status": git("status", "--short"),
        "source_sha256": {
            str(path.relative_to(ROOT)): sha256(path)
            for path in sorted(path for directory in (
                ROOT, ROOT / "experiments", ROOT / "tests", ROOT / "analysis_tools",
                ROOT / "validation_tools", ROOT / "docs/legacy/scripts",
            ) for path in directory.glob("*.py"))
        },
    }
