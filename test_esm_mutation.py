"""Operator edge cases using fixed logits; no model loading or GA runs."""

import unittest

import torch

from esm_mutation import select_replacement
from ga import AMINO_ACIDS


class ESMReplacementTests(unittest.TestCase):
    def test_excludes_original_and_noncanonical_tokens_before_argmax(self):
        logits = torch.zeros(33)
        logits[32] = 100  # A special token must never be a replacement.
        logits[0] = 50  # Original residue A must also be excluded.
        logits[1] = 20  # C is the highest eligible residue.
        replacement, event = select_replacement(logits, "A", list(range(20)))
        self.assertEqual(replacement, "C")
        self.assertEqual(event["final_replacement"], "C")
        self.assertEqual(event["score_logit"], 20)
        self.assertNotIn("A", event["eligible_logits"])
        self.assertEqual(len(event["eligible_logits"]), 19)
        self.assertGreater(event["replacement_probability"], 0.99)
        self.assertLess(event["full_vocabulary_probability"], 0.001)

    def test_exact_ties_follow_canonical_order(self):
        for original in AMINO_ACIDS:
            replacement, _ = select_replacement(torch.zeros(33), original, list(range(20)))
            self.assertEqual(replacement, next(aa for aa in AMINO_ACIDS if aa != original))

    def test_rejects_nonfinite_predictions(self):
        for invalid in (float("nan"), float("inf")):
            logits = torch.zeros(33)
            logits[5] = invalid
            with self.assertRaises(ValueError):
                select_replacement(logits, "A", list(range(20)))


if __name__ == "__main__":
    unittest.main()
