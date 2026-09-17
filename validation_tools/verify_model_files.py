"""Verify downloaded model files against saved SHA-256 records; no inference."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = ROOT / "esm_validation/esm2_150m_20260908/checkpoint.json"


def verify_files(directory, expected):
    for name, digest in expected.items():
        path = directory / name
        with path.open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != digest:
            raise ValueError(f"Model checksum mismatch: {path}")
    return len(expected)


def verify_oracles(directory):
    count = 0
    for task in ("Pab1", "AMIE"):
        record = ROOT / "results/reproducible_esm_20260908/raw" / f"{task}_mutation1_seed1/config.json"
        expected = json.loads(record.read_text())["oracle"]["files_sha256"]
        count += verify_files(directory / task, expected)
    return count


def verify_esm():
    checkpoint = json.loads(CHECKPOINT.read_text())
    return verify_files(ROOT / checkpoint["snapshot_path"],
                        {name: info["sha256"] for name, info in checkpoint["files"].items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracles", action="store_true", help="Verify the Pab1 and AMIE TAPE files")
    parser.add_argument("--esm", action="store_true", help="Verify the pinned local ESM snapshot")
    parser.add_argument("--oracle-dir", type=Path, default=ROOT / "objectives/oracles",
                        help="Oracle directory (also supports verifying a staged download)")
    args = parser.parse_args()
    if not (args.oracles or args.esm):
        parser.error("choose --oracles and/or --esm")
    count = (verify_oracles(args.oracle_dir) if args.oracles else 0)
    count += verify_esm() if args.esm else 0
    print(json.dumps({"status": "PASS", "model_files_verified": count, "model_inferences": 0}))


if __name__ == "__main__":
    main()
