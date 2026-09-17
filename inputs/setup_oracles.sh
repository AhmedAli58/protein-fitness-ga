#!/usr/bin/env bash
# Download the published archive, verify it, and install only Pab1/AMIE.
set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    echo "Usage: bash inputs/setup_oracles.sh"
    echo "Requires the project .venv and curl. Downloads 2.99 GB; verifies before installing."
    exit 0
fi
if [[ $# -ne 0 ]]; then
    echo "Unexpected argument. Use --help." >&2
    exit 2
fi

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python_executable="$repo_root/.venv/bin/python"
command -v curl >/dev/null || { echo "Install curl first." >&2; exit 1; }
[[ -x "$python_executable" ]] || { echo "Create the README .venv first." >&2; exit 1; }
[[ ! -e "$repo_root/objectives/oracles" ]] || {
    echo "objectives/oracles already exists; verify it with validation_tools/verify_model_files.py --oracles." >&2
    exit 1
}

mkdir -p "$repo_root/objectives"
staging_dir="$(mktemp -d "$repo_root/objectives/.oracle-setup.XXXXXX")"
trap 'rm -rf -- "$staging_dir"' EXIT
echo "Downloading 2.99 GB archive; allow at least 4 GB free disk space."
curl --fail --location --retry 3 \
    --output "$staging_dir/oracles.zip" \
    https://zenodo.org/records/20025380/files/oracles.zip

"$python_executable" -B - "$staging_dir" <<'PY'
import hashlib
from pathlib import Path
import shutil
import sys
import zipfile

staging = Path(sys.argv[1])
archive = staging / "oracles.zip"
with archive.open("rb") as handle:
    actual = hashlib.file_digest(handle, "md5").hexdigest()
if actual != "2e88b3cfbc0cdee2f376d6d87efdc1e7":
    raise SystemExit("Oracle archive checksum mismatch; nothing installed.")
with zipfile.ZipFile(archive) as source:
    for task in ("Pab1", "AMIE"):
        for name in ("config.json", "pytorch_model.bin"):
            # Match the final components; never extract archive-provided paths.
            matches = [entry for entry in source.infolist()
                       if not entry.is_dir() and Path(entry.filename).parts[-2:] == (task, name)]
            if len(matches) != 1:
                raise SystemExit(f"Expected one archive member for {task}/{name}.")
            destination = staging / "oracles" / task / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source.open(matches[0]) as incoming, destination.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)
PY

"$python_executable" -B "$repo_root/validation_tools/verify_model_files.py" \
    --oracles --oracle-dir "$staging_dir/oracles"
mv -- "$staging_dir/oracles" "$repo_root/objectives/oracles"
echo "Verified Pab1 and AMIE files installed in objectives/oracles."
