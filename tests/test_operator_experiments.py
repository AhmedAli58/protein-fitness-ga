"""Synthetic verification only: configuration guard and original GA compatibility."""
import copy
import json
import subprocess
import unittest

import ga
from experiments.operator_experiments import VARIANTS, compare_configuration, old_reference
from reproducibility import ROOT


class OperatorExperimentTests(unittest.TestCase):
    def test_only_requested_configuration_factor_can_differ(self):
        reference = json.loads((old_reference("ESM", "Pab1", 1) / "config.json").read_text())
        for variant, (crossover, fraction) in VARIANTS.items():
            actual = copy.deepcopy(reference)
            actual["experiment"].update(crossover=crossover, top_fraction=fraction)
            compare_configuration(actual, reference, variant)
            for section, key, value in (("experiment", "mutation_count", 5),
                                        ("runtime", "torch_num_threads", 1),
                                        ("oracle", "wt_fitness", 0)):
                bad = copy.deepcopy(actual)
                bad[section][key] = value
                with self.assertRaises(AssertionError):
                    compare_configuration(bad, reference, variant)

    def test_off_and_selection20_match_original_ga(self):
        original = {}
        exec(subprocess.check_output(["git", "show", "93569d2:ga.py"], cwd=ROOT, text=True), original)
        class Oracle:
            def score(self, sequences):
                return [float(sum(map(ord, s))) for s in sequences]
        for crossover, fraction in VARIANTS.values():
            histories = []
            for module in (original, vars(ga)):
                initial = module["create_initial_population"]("ACDEFGHIKLMNPQRSTVWY", 100, seed=2)
                scored = module["score_population"](initial, Oracle())
                wt = min(f for _, f in scored)
                seen = set(initial)
                history = []
                for generation in range(3):
                    scored = module["create_next_generation"](
                        scored, Oracle(), wt, population_size=100, mutation_count=1,
                        seed=2001+generation, crossover=crossover, top_fraction=fraction,
                        seen_sequences=seen, medium_count=0)
                    history.append(scored)
                histories.append(history)
            self.assertEqual(*histories)


if __name__ == "__main__":
    unittest.main()
