"""Ensure the optional mutation hook preserves the existing generation logic."""
import unittest
import ga


class IntegrationTests(unittest.TestCase):
    def test_forwarding_random_operator_leaves_generation_exact(self):
        class Oracle:
            def score(self, sequences):
                return [float(sum(map(ord, sequence))) for sequence in sequences]

        oracle = Oracle()
        initial = ga.create_initial_population("ACDEFGHIKLMNPQRSTVWY", 100, seed=2)
        scored = ga.score_population(initial, oracle)
        for mutation in (1, 5, 10):
            calls = []
            def forwarding(sequence, mutation_count=1, seed=None):
                calls.append((sequence, mutation_count, seed))
                return ga.mutate(sequence, mutation_count, seed)
            kwargs = dict(scored_population=scored, oracle=oracle, wild_type_fitness=min(s for _, s in scored),
                          population_size=100, mutation_count=mutation, seed=2001,
                          top_fraction=0.5, crossover=True, medium_count=0)
            a = ga.create_next_generation(**kwargs, seen_sequences=set(initial))
            b = ga.create_next_generation(**kwargs, seen_sequences=set(initial), mutation_operator=forwarding)
            self.assertEqual(a, b)
            self.assertGreaterEqual(len(calls), 99)
            self.assertTrue(all(count == mutation for _, count, _ in calls))


if __name__ == "__main__":
    unittest.main()
