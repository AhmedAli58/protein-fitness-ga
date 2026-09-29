"""Check the pinned software and, optionally, local model hashes. No inference."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def verify_files(directory, expected):
    for name, digest in expected.items():
        path = directory / name
        with path.open('rb') as handle:
            actual = hashlib.file_digest(handle, 'sha256').hexdigest()
        if actual != digest:
            raise ValueError(f'Model checksum mismatch: {path}')
    return len(expected)


def verify_oracles(directory):
    records = json.loads((ROOT / 'inputs/oracle_checkpoints.json').read_text())
    return sum(verify_files(directory / task, record['files_sha256']) for task, record in records.items())


def verify_esm():
    record = json.loads((ROOT / 'inputs/esm_checkpoint.json').read_text())
    return verify_files(ROOT / record['snapshot_path'], {n: r['sha256'] for n, r in record['files'].items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', action='store_true', help='Also verify both TAPE oracles and ESM')
    parser.add_argument('--oracles', action='store_true', help='Verify TAPE files only, including a staged download')
    parser.add_argument('--oracle-dir', type=Path, default=ROOT / 'objectives/oracles')
    args = parser.parse_args()
    if args.oracles:
        count = verify_oracles(args.oracle_dir)
    else:
        if sys.version_info[:3] != (3, 12, 12):
            raise RuntimeError('Use the validated Python 3.12.12 environment.')
        for line in (ROOT / 'requirements.txt').read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            name, expected = line.split('==')
            actual = importlib.metadata.version(name)
            if actual != expected:
                raise RuntimeError(f'{name}: expected {expected}, got {actual}')
        count = verify_oracles(args.oracle_dir) + verify_esm() if args.models else 0
    print(json.dumps({'status': 'PASS', 'model_files_verified': count, 'model_inferences': 0}))


if __name__ == '__main__':
    main()
