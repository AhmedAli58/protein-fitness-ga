"""Run one saved-design setting, or the complete 60-run final matrix."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def wild_types():
    lines = (ROOT / 'inputs/wildtype_sequences.fasta').read_text().splitlines()
    return {lines[i][1:]: lines[i + 1] for i in range(0, len(lines), 2)}


def settings():
    for task in ('Pab1', 'AMIE'):
        for method in ('Random', 'ESM'):
            for mutation, crossover, selection in ((1, True, .5), (5, True, .5),
                    (10, True, .5), (1, False, .5), (1, True, .2)):
                for seed in (1, 2, 3):
                    yield task, method, mutation, crossover, selection, seed


def environment(method):
    env = dict(os.environ)
    env.pop('PYTHONHASHSEED', None)
    if method == 'ESM':
        env['PYTHONHASHSEED'] = '1'
    env.update(HF_HOME=str(ROOT / '.cache/huggingface'), HF_HUB_OFFLINE='1',
               HF_HUB_DISABLE_TELEMETRY='1')
    return env


def run(task, method, mutation, crossover, selection, seed, output):
    from experiment import run_experiment, write_json
    from reproducibility import sha256
    metadata = None
    mutator = log = None
    stats = []
    if method == 'ESM':
        from esm_mutation import DEFAULT_CHECKPOINT, ESMGuidedMutator
        metadata = {'method': 'distinct random positions; sequential ESM top-1 excluding current residue',
                    'checkpoint': json.loads(DEFAULT_CHECKPOINT.read_text()), 'device': 'cpu',
                    'dtype': 'float32', 'attention': 'eager', 'operator_sha256': sha256(ROOT / 'esm_mutation.py'),
                    'initialization': 'unchanged random WT plus unique single mutants',
                    'tie_break': 'first in ga.AMINO_ACIDS', 'log': 'esm_mutations.jsonl.gz'}

    def factory(generation, seen):
        nonlocal mutator, log
        # Called after run_experiment has seeded and scored generation 0.
        if mutator is None:
            mutator = ESMGuidedMutator()
            log = gzip.open(output / 'esm_mutations.jsonl.gz', 'xt', encoding='utf-8')
        accepted = set()
        entry = {'generation': generation, 'attempts': 0, 'accepted': 0,
                 'rejected_previously_seen': 0, 'rejected_duplicate_child': 0}
        stats.append(entry)
        # Retain the original operator batch's proof-of-exhaustion guard.
        finite_inputs = None
        observed = set()
        if mutation == 1:
            import ga
            with (output / 'populations.csv').open() as handle:
                previous = [(r['sequence'], float(r['fitness'])) for r in csv.DictReader(handle)
                            if int(r['generation']) == generation - 1]
            threshold = json.loads((output / 'config.json').read_text())['oracle']['wt_fitness']
            parents = ga.select_parents(previous, threshold, selection)
            if not crossover or len(parents) == 1:
                finite_inputs = {sequence for sequence, _ in parents}

        def mutate(sequence, mutation_count=1, seed=None):
            events = []
            result = mutator.mutate(sequence, mutation_count, seed, events=events)
            status = ('rejected_previously_seen' if result in seen else
                      'rejected_duplicate_child' if result in accepted else 'accepted')
            if status == 'accepted':
                accepted.add(result)
            entry[status] += 1
            entry['attempts'] += 1
            record = {'generation': generation, 'attempt': entry['attempts'], 'mutation_seed': seed,
                      'input_sequence': sequence, 'output_sequence': result, 'status': status,
                      'mutation_count': mutation_count, 'events': events}
            log.write(json.dumps(record, separators=(',', ':'), allow_nan=False) + '\n')
            log.flush()
            if finite_inputs is not None:
                observed.add((sequence, events[0]['position_0based']))
                if len(accepted) < 99 and len(observed) == sum(map(len, finite_inputs)):
                    write_json(output / 'exhausted_search_space.json', {
                        'generation': generation, 'parent_sequences': sorted(finite_inputs),
                        'all_parent_position_pairs_observed': len(observed),
                        'unique_acceptable_children': len(accepted), 'required_children': 99})
                    raise RuntimeError('Proven finite proposal-space exhaustion; GA rules were not relaxed')
            return result
        return mutate

    try:
        result = run_experiment(task=task, wild_type=wild_types()[task], seed=seed, output_dir=output,
                               population_size=100, generations=10, mutation_count=mutation,
                               top_fraction=selection, crossover=crossover, medium_count=0,
                               generation_mutation_factory=factory if method == 'ESM' else None,
                               mutation_metadata=metadata)
    finally:
        if log is not None:
            log.close()
    if method == 'ESM':
        write_json(output / 'esm_completed.json', {'generations': stats,
                   'attempts': sum(r['attempts'] for r in stats),
                   'mutation_events': mutation * sum(r['attempts'] for r in stats),
                   'files_sha256': {'esm_mutations.jsonl.gz': sha256(output / 'esm_mutations.jsonl.gz')}})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task', choices=('Pab1', 'AMIE'), default='Pab1')
    parser.add_argument('--method', choices=('Random', 'ESM'), default='Random')
    parser.add_argument('--mutation-count', type=int, choices=(1, 5, 10), default=1)
    parser.add_argument('--crossover', choices=('ON', 'OFF'), default='ON')
    parser.add_argument('--selection', type=int, choices=(50, 20), default=50)
    parser.add_argument('--seed', type=int, choices=(1, 2, 3), default=1)
    parser.add_argument('--all-final', action='store_true', help='Run all 60 unique final settings; no duplicate controls')
    parser.add_argument('--output-dir', type=Path, required=True, help='New directory inside this repository')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if not output.is_relative_to(ROOT) or any(output.is_relative_to(ROOT / p)
            for p in ('results/final', 'report_figures', '.git')):
        parser.error('Choose a new output directory inside the repository, outside the final results/figures.')
    if output.exists():
        parser.error('Output directory already exists; choose a new one.')
    if args.all_final:
        output.mkdir(parents=True)
        for task, method, mutation, crossover, selection, seed in settings():
            cross = 'ON' if crossover else 'OFF'
            name = f'{task}_{method}_m{mutation}_{cross}_s{int(selection*100)}_seed{seed}'
            command = [sys.executable, '-B', str(Path(__file__).resolve()), '--task', task,
                       '--method', method, '--mutation-count', str(mutation), '--crossover', cross,
                       '--selection', str(int(selection*100)), '--seed', str(seed),
                       '--output-dir', str(output / name)]
            subprocess.run(command, env=environment(method), check=True)
        return
    setting = (args.task, args.method, args.mutation_count, args.crossover == 'ON', args.selection / 100, args.seed)
    if setting not in set(settings()):
        parser.error('Only the tested final settings are supported: mutation 1/5/10 ON/50%, or mutation 1 OFF/50% or ON/20%.')
    env = environment(args.method)
    if os.environ.get('PYTHONHASHSEED') != env.get('PYTHONHASHSEED'):
        os.execve(sys.executable, [sys.executable, '-B', str(Path(__file__).resolve()), *sys.argv[1:]], env)
    os.environ.update({k: env[k] for k in ('HF_HOME', 'HF_HUB_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY')})
    run(*setting, output)


if __name__ == '__main__':
    main()
