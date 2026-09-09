"""Fast checks with synthetic fitness only; no oracle experiments."""

import ast
import random
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

import ga
from experiment import run_experiment
from oracle import TapeOracle
from reproducibility import ROOT, set_seed


class ReproducibilityTests(unittest.TestCase):
    def test_all_global_streams_and_unseeded_helpers_repeat(self):
        def sample():
            return (random.random(), np.random.random(), torch.rand(3).tolist(),
                    ga.mutate("ACDEFGHIK"), ga.one_point_crossover("AAAAAAAA", "CCCCCCCC"))
        set_seed(1)
        first = sample()
        sample()  # Prior work cannot leak into a newly seeded run.
        set_seed(1)
        self.assertEqual(first, sample())
        set_seed(2)
        self.assertNotEqual(first, sample())
        self.assertTrue(torch.are_deterministic_algorithms_enabled())

    def test_explicit_ga_streams_match_original_implementation(self):
        # Compare to this repo's baseline without executing any real model.
        original = {}
        exec(subprocess.check_output(["git", "show", "93569d2:ga.py"], cwd=ROOT, text=True), original)

        class SyntheticOracle:
            def score(self, sequences):
                return [float(sum(map(ord, sequence))) for sequence in sequences]

        oracle = SyntheticOracle()
        for module in (original, vars(ga)):
            population = module["create_initial_population"]("ACDEFGHIK", 12, seed=1)
            scored = module["score_population"](population, oracle)
            seen = set(population)
            history = [scored]
            for generation in range(3):
                scored = module["create_next_generation"](
                    scored, oracle, history[0][0][1], population_size=12,
                    mutation_count=1, seed=1001 + generation, seen_sequences=seen,
                )
                history.append(scored)
            if module is original:
                expected = history
            else:
                self.assertEqual(expected, history)

    def test_presets_preserve_all_original_constants(self):
        def constants(source):
            return {node.targets[0].id: ast.literal_eval(node.value)
                    for node in ast.parse(source).body if isinstance(node, ast.Assign)
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id.isupper()
                    and node.targets[0].id != "RESULTS_DIR"}
        presets = sorted((ROOT / "experiments").glob("run_*.py"))
        presets.append(ROOT / "docs/legacy/scripts/run_diversity.py")
        self.assertEqual(len(presets), 6)
        for path in presets:
            original = subprocess.check_output(["git", "show", f"93569d2:{path.name}"], cwd=ROOT, text=True)
            self.assertEqual(constants(original), constants(path.read_text()), path.name)

    def test_refuses_existing_results_before_model_load(self):
        with patch("experiment.TapeOracle") as oracle:
            with self.assertRaises(FileExistsError):
                run_experiment(task="Pab1", wild_type="ACD", seed=1, output_dir=ROOT / "results")
            oracle.assert_not_called()

    def test_scoring_reasserts_eval_mode(self):
        oracle = TapeOracle.__new__(TapeOracle)
        oracle.model = torch.nn.Sequential(torch.nn.Dropout(0.5))
        oracle.model.train()
        self.assertEqual(oracle.score([]), [])
        self.assertTrue(all(not module.training for module in oracle.model.modules()))


if __name__ == "__main__":
    unittest.main()
