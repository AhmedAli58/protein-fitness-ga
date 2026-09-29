"""Download the pinned ESM checkpoint (~595 MB) into the repository-local cache."""
import argparse
import json
import os
import sys
from pathlib import Path


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    root = Path(__file__).resolve().parents[1]
    os.environ['HF_HOME'] = str(root / '.cache/huggingface')
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    from huggingface_hub import snapshot_download
    record = json.loads((root / 'inputs/esm_checkpoint.json').read_text())
    snapshot_download(record['model_id'], revision=record['revision'], allow_patterns=list(record['files']))
    sys.path.insert(0, str(root))
    from inputs.verify_setup import verify_esm
    print(f'Verified {verify_esm()} pinned ESM files; no model inference.')


if __name__ == '__main__':
    main()
