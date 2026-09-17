"""Setup/import and model-file verification checks with tiny synthetic files."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from validation_tools.verify_model_files import verify_files


ROOT = Path(__file__).resolve().parents[1]


class SubmissionSetupTests(unittest.TestCase):
    def test_saved_data_verification_cannot_access_models_or_network(self):
        code = """
import os
from pathlib import Path
import runpy
import sys

root = Path.cwd().resolve()
def guard(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise AssertionError('Network access forbidden in saved-data verification')
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = Path(os.fsdecode(args[0])).resolve()
        if any(path.is_relative_to(root / directory)
               for directory in ('objectives', '.cache/huggingface')):
            raise AssertionError('Model-file access forbidden: ' + str(path))
sys.addaudithook(guard)
sys.argv = ['analysis_tools/final_results_audit.py', '--saved-data-only']
runpy.run_path(sys.argv[0], run_name='__main__')
"""
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT,
                                capture_output=True, text=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads("{" + result.stdout.rsplit("\n{", 1)[1])
        self.assertEqual(report["verification_scope"], "saved_data_only")
        self.assertFalse(report["model_files_verified"])
        self.assertEqual(report["canonical_runs"], 66)
        self.assertEqual(report["files_written"], 0)
        self.assertEqual(report["model_inferences"], 0)

    def test_analysis_helper_supports_package_and_script_usage(self):
        commands = [
            ["-c", "import analysis_tools.analyze_mutation_5_10"],
            ["-m", "analysis_tools.analyze_mutation_5_10", "--help"],
            ["analysis_tools/analyze_mutation_5_10.py", "--help"],
        ]
        for args in commands:
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, "-B", *args], cwd=ROOT,
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_model_verification_rejects_changed_and_missing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "weights.bin"
            path.write_bytes(b"synthetic checkpoint")
            expected = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()}
            self.assertEqual(verify_files(root, expected), 1)
            path.write_bytes(b"changed checkpoint")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                verify_files(root, expected)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                verify_files(root, expected)

    def test_verification_refuses_disabled_assertions(self):
        result = subprocess.run(
            [sys.executable, "-B", "-O", "analysis_tools/final_results_audit.py", "--saved-data-only"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Verification requires assertions", result.stderr)


if __name__ == "__main__":
    unittest.main()
