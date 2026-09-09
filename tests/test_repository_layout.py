"""Cleanup compatibility checks; no models, experiments or result writes."""

import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from experiments.run_mutation3 import WILD_TYPES
from reproducibility import source_provenance
from repository_layout import (
    ROOT, PRE_CLEANUP_COMMIT, EXPERIMENT_NAMES, LEGACY_NAMES, MOVED,
    file_digest, resolve_recorded_path, verify_saved_file, verify_source_file,
    verify_reproducibility_controls,
)


class RepositoryLayoutTests(unittest.TestCase):
    def test_archived_scripts_and_figures_are_unchanged(self):
        names = [n for n in MOVED if n in LEGACY_NAMES or n.endswith(".png")]
        self.assertEqual(len(names), 15)
        for name in names:
            before = subprocess.check_output(["git", "show", f"{PRE_CLEANUP_COMMIT}:{name}"], cwd=ROOT)
            self.assertEqual(before, resolve_recorded_path(name).read_bytes(), name)

    def test_core_algorithms_and_rng_controls_are_unchanged(self):
        for name in ("ga.py", "oracle.py", "esm_mutation.py", "experiment.py"):
            before = subprocess.check_output(["git", "show", f"{PRE_CLEANUP_COMMIT}:{name}"], cwd=ROOT)
            self.assertEqual(before, (ROOT/name).read_bytes(), name)
        before = subprocess.check_output(["git", "show", f"{PRE_CLEANUP_COMMIT}:reproducibility.py"], cwd=ROOT)
        verify_reproducibility_controls(hashlib.sha256(before).hexdigest())
        # Batch mutation/logging bodies are unchanged; only imports and launch paths moved.
        for name, function in (("esm_experiments.py", "run_one"), ("operator_experiments.py", "run_one")):
            old = ast.parse(subprocess.check_output(["git", "show", f"{PRE_CLEANUP_COMMIT}:{name}"], cwd=ROOT))
            new = ast.parse((ROOT/"experiments"/name).read_text())
            body = lambda tree: ast.dump(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==function))
            self.assertEqual(body(old),body(new))

    def test_all_experiment_entry_points_offer_help(self):
        for name in EXPERIMENT_NAMES:
            result = subprocess.run([sys.executable, "-B", str(ROOT/"experiments"/name), "--help"],
                                    cwd=ROOT, text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--output-dir", result.stdout)
        result = subprocess.run([sys.executable,"-B","-m","experiments.run_ga","--help"],
                                cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_new_source_inventory_covers_moved_files(self):
        inventory = source_provenance()["source_sha256"]
        for name in ("experiments/run_mutation3.py", "experiments/esm_experiments.py",
                     "tests/test_reproducibility.py", "repository_layout.py"):
            self.assertEqual(inventory[name], file_digest(ROOT/name))
        self.assertNotIn("run_mutation3.py", inventory)

    def test_historical_source_is_distinguished_from_current_source(self):
        original = subprocess.check_output(["git","show",f"{PRE_CLEANUP_COMMIT}:run_mutation3.py"],cwd=ROOT)
        self.assertEqual(verify_source_file("run_mutation3.py", hashlib.sha256(original).hexdigest(),
                                           PRE_CLEANUP_COMMIT), "archived_source")
        with self.assertRaises(AssertionError):
            verify_source_file("run_mutation3.py", "0"*64, PRE_CLEANUP_COMMIT)

    def test_data_mismatch_never_falls_back_to_git(self):
        with tempfile.TemporaryDirectory(prefix=".cleanup-test-", dir=ROOT) as directory:
            path = Path(directory)/"populations.csv"
            path.write_text("changed\n")
            with patch("repository_layout.recorded_source") as archived:
                with self.assertRaises(AssertionError):
                    verify_saved_file(path, "0"*64)
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    verify_saved_file(path, "0"*64)
                archived.assert_not_called()

    def test_plain_fasta_matches_all_saved_experimental_wts(self):
        lines = (ROOT/"inputs/wildtype_sequences.fasta").read_text(encoding="ascii").splitlines()
        self.assertEqual(lines, [part for task,sequence in WILD_TYPES.items() for part in (">"+task,sequence)])
        configs = [p for root in (ROOT/"results").glob("reproducible_*") for p in root.glob("raw/**/config.json")]
        self.assertEqual(len(configs),72)
        for path in configs:
            config=json.loads(path.read_text())["experiment"]
            self.assertEqual(config["wild_type"], WILD_TYPES[config["task"]])


if __name__ == "__main__":
    unittest.main()
