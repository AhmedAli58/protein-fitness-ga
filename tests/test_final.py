"""Lightweight scientific and handover checks; no weights, network or experiments."""
import ast
import gzip
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import torch
import ga
from experiment import run_experiment
from oracle import TapeOracle
from reproducibility import ROOT, set_seed
from experiments import run
from inputs.verify_setup import verify_files


class FinalTests(unittest.TestCase):
    def test_scientific_implementation_preserved(self):
        record = json.loads((ROOT / 'results/final/provenance.json').read_text())
        for name, expected in record['scientific_code_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(), expected, name)
        bodies = {n.name: hashlib.sha256(ast.dump(n, include_attributes=False).encode()).hexdigest()
                  for n in ast.parse((ROOT/'esm_mutation.py').read_text()).body
                  if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        self.assertEqual(bodies, record['esm_functions_ast_sha256'])

    def test_synthetic_ga_trajectories_match_before_cleanup(self):
        class Oracle:
            def score(self, sequences):
                return [float(sum(map(ord, s))) for s in sequences]
        fixtures = json.loads((ROOT / 'tests/ga_fixtures.json').read_text())
        for case in fixtures['cases']:
            initial = ga.create_initial_population('ACDEFGHIKLMNPQRSTVWY', 100, seed=2)
            scored = ga.score_population(initial, Oracle())
            wt = min(f for _, f in scored)
            seen, history = set(initial), [scored]
            for generation in range(3):
                scored = ga.create_next_generation(scored, Oracle(), wt, population_size=100,
                    mutation_count=case['mutation'], seed=2001+generation, top_fraction=case['selection'],
                    crossover=case['crossover'], seen_sequences=seen, medium_count=0)
                history.append(scored)
            self.assertEqual(hashlib.sha256(json.dumps(history).encode()).hexdigest(), case['history_sha256'])

    def test_global_rngs_and_unseeded_helpers_repeat(self):
        def sample():
            return (random.random(), np.random.random(), torch.rand(3).tolist(),
                    ga.mutate('ACDEFGHIK'), ga.one_point_crossover('AAAAAAAA', 'CCCCCCCC'))
        set_seed(1)
        first = sample()
        sample()
        set_seed(1)
        self.assertEqual(first, sample())
        set_seed(2)
        self.assertNotEqual(first, sample())
        self.assertTrue(torch.are_deterministic_algorithms_enabled())

    def test_same_60_settings_and_parameters_reach_unchanged_runner(self):
        records = json.loads((ROOT / 'results/final/provenance.json').read_text())['runs']
        settings = list(run.settings())
        self.assertEqual(len(settings), 60)
        expected = {(r['experiment']['task'], 'ESM' if 'ESM' in r['experiment']['mutation_method'] else 'Random',
                     r['experiment']['mutation_count'], r['experiment']['crossover'], r['experiment']['top_fraction'],
                     r['experiment']['seed']) for r in records.values()}
        self.assertEqual(set(settings), expected)
        with patch('experiment.run_experiment') as execute, patch('experiment.write_json'), \
             patch('reproducibility.sha256', return_value='test'), patch('esm_mutation.ESMGuidedMutator') as model:
            for task, method, mutation, crossover, selection, seed in settings:
                output = ROOT / 'results/local/test-not-written'
                run.run(task, method, mutation, crossover, selection, seed, output)
                args = execute.call_args.kwargs
                self.assertEqual({k: args[k] for k in ('task','wild_type','seed','output_dir','population_size',
                    'generations','mutation_count','top_fraction','crossover','medium_count')},
                    dict(task=task,wild_type=run.wild_types()[task],seed=seed,output_dir=output,population_size=100,
                         generations=10,mutation_count=mutation,top_fraction=selection,crossover=crossover,medium_count=0))
                self.assertEqual(args['generation_mutation_factory'] is not None, method == 'ESM')
                if method == 'ESM':
                    self.assertEqual(args['mutation_metadata']['checkpoint']['model_id'], 'facebook/esm2_t30_150M_UR50D')
            model.assert_not_called()
        for record in records.values():
            self.assertEqual(run.wild_types()[record['experiment']['task']], record['experiment']['wild_type'])

    def test_esm_adapter_preserves_event_records_and_duplicate_status(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'run'
            def fake_run(**kwargs):
                output.mkdir()
                mutation = kwargs['generation_mutation_factory'](1, {'CCCCC'})
                for seed in (123, 124, 125):
                    mutation('AAAAA', mutation_count=5, seed=seed)
                return output
            responses = iter(('CCCCC', 'DDDDD', 'DDDDD'))
            def fake_mutation(sequence, mutation_count, seed, *, events):
                self.assertEqual((sequence, mutation_count), ('AAAAA', 5))
                result = next(responses)
                events.extend({'position_0based': i, 'final_replacement': result[i]} for i in range(5))
                return result
            with patch('experiment.run_experiment', side_effect=fake_run), patch('esm_mutation.ESMGuidedMutator') as model:
                model.return_value.mutate.side_effect = fake_mutation
                run.run('Pab1', 'ESM', 5, True, .5, 1, output)
                self.assertEqual(model.call_count, 1)
            with gzip.open(output / 'esm_mutations.jsonl.gz', 'rt') as handle:
                events = [json.loads(line) for line in handle]
            self.assertEqual([r['status'] for r in events], ['rejected_previously_seen', 'accepted', 'rejected_duplicate_child'])
            self.assertEqual([r['mutation_seed'] for r in events], [123, 124, 125])
            self.assertTrue(all(r['mutation_count'] == 5 and len(r['events']) == 5 for r in events))
            self.assertEqual(json.loads((output / 'esm_completed.json').read_text())['mutation_events'], 15)

    def test_hashseed_environment_matches_saved_design(self):
        self.assertNotIn('PYTHONHASHSEED', run.environment('Random'))
        self.assertEqual(run.environment('ESM')['PYTHONHASHSEED'], '1')

    def test_refuses_existing_output_before_model_loading(self):
        with patch('experiment.TapeOracle') as model:
            with self.assertRaises(FileExistsError):
                run_experiment(task='Pab1', wild_type='ACD', seed=1, output_dir=ROOT / 'results')
            model.assert_not_called()
        p = subprocess.run([sys.executable, '-B', 'experiments/run.py', '--output-dir', 'results/final/new'],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('outside the final results/figures', p.stderr)

    def test_scoring_reasserts_eval_mode(self):
        oracle = TapeOracle.__new__(TapeOracle)
        oracle.model = torch.nn.Sequential(torch.nn.Dropout(.5))
        oracle.model.train()
        self.assertEqual(oracle.score([]), [])
        self.assertTrue(all(not module.training for module in oracle.model.modules()))

    def test_models_reject_changed_or_missing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'weights.bin'
            path.write_bytes(b'synthetic checkpoint')
            expected = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()}
            self.assertEqual(verify_files(path.parent, expected), 1)
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                verify_files(path.parent, expected)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                verify_files(path.parent, expected)

    def test_final_verification_without_models_or_network(self):
        code = '''
import os, sys, runpy
from pathlib import Path
root = Path.cwd().resolve()
def guard(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise AssertionError('No network allowed')
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = Path(os.fsdecode(args[0])).resolve()
        if any(path.is_relative_to(root / d) for d in ('objectives', '.cache/huggingface')):
            raise AssertionError('No model files allowed')
sys.addaudithook(guard)
sys.argv = ['report_figures/figures.py', '--verify']
runpy.run_path(sys.argv[0], run_name='__main__')
'''
        p = subprocess.run([sys.executable, '-B', '-c', code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)['plotted_points'], 308)
        p = subprocess.run([sys.executable, '-B', '-O', 'report_figures/figures.py', '--verify'],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('Verification requires assertions', p.stderr)

    def test_cli_help_and_pinned_download_arguments(self):
        for script in ('experiments/run.py','report_figures/figures.py','inputs/verify_setup.py','inputs/setup_esm.py'):
            p = subprocess.run([sys.executable, '-B', script, '--help'], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
        from inputs import setup_esm, verify_setup
        with patch.dict(sys.modules, {'verify_setup': verify_setup}), patch('huggingface_hub.snapshot_download') as download, \
             patch('inputs.verify_setup.verify_esm', return_value=5), patch.object(sys, 'argv', ['setup_esm.py']), patch.dict('os.environ'):
            setup_esm.main()
        manifest = json.loads((ROOT / 'inputs/esm_checkpoint.json').read_text())
        download.assert_called_once_with(manifest['model_id'], revision=manifest['revision'], allow_patterns=list(manifest['files']))


if __name__ == '__main__':
    unittest.main()
