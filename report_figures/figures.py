"""Verify final data/figure hashes, or reproduce the 12 plots into a new directory."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / 'results/final'
METRICS = ('max_fitness', 'mean_fitness', 'novelty', 'diversity')


def read(name):
    with (FINAL / name).open(newline='') as handle:
        return list(csv.DictReader(handle))


def key(row):
    return (row['task'], row['method'], int(row['mutation_count']), row['crossover'] == 'True',
            float(row['top_fraction']), int(row.get('generation', 10)))


def specifications():
    specs = []
    for family in ('Mutation', 'Crossover', 'Selection'):
        for method in ('Random', 'ESM'):
            for protein in ('Pab1', 'AMIE'):
                settings = ([(f'Mutation {m}', m, True, .5) for m in (1, 5, 10)] if family == 'Mutation'
                            else [('Crossover ON', 1, True, .5), ('Crossover OFF', 1, False, .5)] if family == 'Crossover'
                            else [('Selection 50%', 1, True, .5), ('Selection 20%', 1, True, .2)])
                specs.append(dict(stem=f'{len(specs)+1:02d}_{protein}_{method}_{family}',
                                  protein=protein, method=method, family=family, settings=settings))
    return specs


def verify():
    if not __debug__:
        raise RuntimeError('Verification requires assertions: do not use -O or PYTHONOPTIMIZE.')
    manifest = json.loads((FINAL / 'provenance.json').read_text())
    for section in ('sources', 'figures', 'scientific_code_sha256', 'inputs_sha256'):
        for path, record in manifest[section].items():
            expected = record['sha256'] if isinstance(record, dict) else record
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
    generations = {key(r): r for r in read('canonical_generation_summary.csv')}
    final = {key(r): r for r in read('canonical_final_summary.csv')}
    assert len(generations) == len(read('canonical_generation_summary.csv')) == 220
    assert len(final) == len(read('canonical_final_summary.csv')) == 20
    per_seed = defaultdict(list)
    rows = read('per_seed_metrics.csv')
    assert len(rows) == 660
    for r in rows:
        assert r['source_run'] in manifest['runs']
        config = manifest['runs'][r['source_run']]['experiment']
        assert (r['task'], int(r['mutation_count']), r['crossover'] == 'True', float(r['top_fraction']), int(r['seed'])) == (
            config['task'], config['mutation_count'], config['crossover'], config['top_fraction'], config['seed'])
        assert int(r['population_size']) == config['population_size'] == 100
        per_seed[key(r)].append(r)
    oracles = json.loads((ROOT / 'inputs/oracle_checkpoints.json').read_text())
    for k, group in per_seed.items():
        assert sorted(int(r['seed']) for r in group) == [1, 2, 3]
        assert all(float(r['wt_fitness']) == oracles[k[0]]['wt_fitness'] for r in group)
        summary = generations[k]
        assert int(summary['n_seeds']) == 3
        for metric in METRICS:
            values = [float(r[metric]) for r in group]
            for suffix, expected in (('_mean', statistics.mean(values)), ('_sd_ddof0', statistics.pstdev(values))):
                assert math.isclose(float(summary[metric+suffix]), expected, rel_tol=1e-14, abs_tol=1e-15), (k, metric)
        if k[-1] == 10:
            for field, value in summary.items():
                assert final[k][field] == value, (k, field)
            maxima = {int(r['seed']): float(r['max_fitness']) for r in group}
            assert float(final[k]['worst_seed_final_max']) == min(maxima.values())
            assert float(final[k]['highest_individual_score']) == max(maxima.values())
            for seed, score in maxima.items():
                assert float(final[k][f'seed{seed}_final_max']) == score
    for name in ('crossover.csv', 'selection.csv', 'novelty_diversity.csv'):
        for r in read(name):
            if 'comparison' in r:
                k = (r['task'], r['method'], 1, r['setting'] != 'OFF',
                     float(r['setting'].rstrip('%')) / 100 if r['comparison'] == 'selection' else .5, 10)
            else:
                k = key(r)
            for field, value in r.items():
                if field in final[k]:
                    assert value == final[k][field], (name, k, field)
    for r in read('random_vs_esm.csv'):
        mutation, crossover, selection = r['setting'].split(' / ')
        for method in ('Random', 'ESM'):
            f = final[(r['task'], method, int(mutation), crossover == 'ON', float(selection.rstrip('%'))/100, 10)]
            for column, metric in (('max', 'max_fitness'), ('population_mean', 'mean_fitness')):
                assert r[method.lower()+'_'+column] == f"{float(f[metric+'_mean']):.6f} ± {float(f[metric+'_sd_ddof0']):.6f}"
    for r in read('highest_individuals.csv'):
        matching = [x for x in rows if x['task'] == r['task'] and x['method'] == r['method']]
        assert float(r['score']) == max(float(x['max_fitness']) for x in matching)
        assert any(x['source_run'] == r['source_run'] and int(x['generation']) == int(r['first_generation'])
                   and float(x['max_fitness']) == float(r['score']) for x in matching)
    specs = specifications()
    expected_keys = {(s['protein'], s['method'], m, c, f, g) for s in specs
                     for _, m, c, f in s['settings'] for g in range(11)}
    assert set(generations) == expected_keys and set(per_seed) == expected_keys
    assert len(manifest['runs']) == 60 and len(manifest['figures']) == 24
    values = []
    for s in specs:
        for label, mutation, crossover, selection in s['settings']:
            for g in range(11):
                r = generations[(s['protein'], s['method'], mutation, crossover, selection, g)]
                mean, sd = float(r['max_fitness_mean']), float(r['max_fitness_sd_ddof0'])
                values.append(dict(graph=s['stem'], series=label, generation=g,
                                   mean=mean, sd_ddof0=sd, lower=mean-sd, upper=mean+sd))
    assert len(values) == 308
    return specs, values, {task: r['wt_fitness'] for task, r in oracles.items()}


def render(out, specs, validation, wt):
    out = out.resolve()
    if out.exists() or out.is_relative_to(ROOT / 'results') or out.is_relative_to(ROOT / 'report_figures'):
        raise ValueError('Choose a new output directory outside results/ and report_figures/.')
    out.mkdir(parents=True, exist_ok=False)
    import os
    import tempfile
    source = 'results/final_audit_20260909/canonical_generation_summary.csv'
    seed_source = 'results/final_audit_20260909/canonical_per_run_generation_metrics.csv'
    os.environ['MPLCONFIGDIR'] = tempfile.mkdtemp(prefix='ga-report-mpl-')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator, FormatStrFormatter
    import numpy as np
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.labelsize': 11,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#555555',
        'text.color': '#222222', 'axes.labelcolor': '#222222', 'xtick.color': '#444444',
        'ytick.color': '#444444', 'pdf.fonttype': 42, 'ps.fonttype': 42, 'savefig.facecolor': 'white'})
    limits = {'Pab1': (0.80, 1.62), 'AMIE': (0.220, 0.270)}
    styles = [('#0072B2', '-', 'o'), ('#D55E00', '--', 's'), ('#8A7800', '-.', '^')]
    controls = {'Mutation': 'Crossover ON · Selection 50%', 'Crossover': 'Mutation 1 · Selection 50%',
                'Selection': 'Mutation 1 · Crossover ON'}
    comparison = {'Mutation': 'Mutation range: 1 / 5 / 10', 'Crossover': 'Crossover: ON vs OFF',
                  'Selection': 'Selection: 50% vs 20%'}
    artist_checks = 0
    for spec in specs:
        protein, method, family = spec['protein'], spec['method'], spec['family']
        fig, ax = plt.subplots(figsize=(8, 5.6))
        fig.subplots_adjust(left=0.13, right=0.97, bottom=0.18, top=0.72)
        fig.text(0.13, 0.945, f'{protein} · {method} | {comparison[family]}', fontsize=15, fontweight='bold', va='top')
        fig.text(0.13, 0.884, controls[family], fontsize=11, va='top', color='#555555')
        final_values = []
        for (label, mutation, crossover, selection), (color, linestyle, marker) in zip(spec['settings'], styles):
            vr = [r for r in validation if r['graph'] == spec['stem'] and r['series'] == label]
            x = np.array([r['generation'] for r in vr])
            y = np.array([r['mean'] for r in vr])
            lower, upper = np.array([r['lower'] for r in vr]), np.array([r['upper'] for r in vr])
            assert np.all(lower > limits[protein][0]) and np.all(upper < limits[protein][1])
            line, = ax.plot(x, y, color=color, linestyle=linestyle, marker=marker,
                            markersize=4.5, markerfacecolor='white', linewidth=1.9, label=label, zorder=3)
            band = ax.fill_between(x, lower, upper, color=color, alpha=0.13, linewidth=0, zorder=2)
            assert np.array_equal(line.get_xdata(), x) and np.array_equal(line.get_ydata(), y)
            vertices = band.get_paths()[0].vertices
            for g, lo, hi in zip(x, lower, upper):
                ys = vertices[vertices[:, 0] == g, 1]
                assert ys.min() == lo and ys.max() == hi
                artist_checks += 1
            final_values.append(f'{label}: **{y[-1]:.6f} ± {vr[-1]["sd_ddof0"]:.6f}**')
        wt_line = ax.axhline(wt[protein], color='#666666', linestyle=':', linewidth=1.7, label='WT', zorder=1)
        assert all(value == wt[protein] for value in wt_line.get_ydata())
        ax.set(xlabel='Generation', ylabel='Maximum oracle fitness', xlim=(-0.15, 10.15), ylim=limits[protein], xticks=range(11))
        ax.yaxis.set_major_locator(MultipleLocator(0.2 if protein == 'Pab1' else 0.01))
        ax.yaxis.set_major_formatter(FormatStrFormatter('%.1f' if protein == 'Pab1' else '%.2f'))
        ax.grid(axis='y', color='#E3E3E3', linewidth=0.7)
        ax.set_axisbelow(True)
        ax.legend(loc='lower left', bbox_to_anchor=(0, 1.025), borderaxespad=0, frameon=False,
                  ncol=4, fontsize=9.5, handlelength=2.4, columnspacing=1.7)
        fig.text(0.13, 0.065, 'Seeds 1–3: mean ± 1 descriptive SD (ddof=0)', fontsize=10, color='#555555')
        fig.text(0.13, 0.026, 'Saved reproducible results · Shared y-scale within protein; axis does not start at zero', fontsize=8.5, color='#666666')
        for extension in ('png', 'pdf'):
            metadata = {'Title': spec['stem'], 'Creator': 'Matplotlib; approved saved CSV data only'} if extension == 'pdf' else {'Description': f'Source: {source}; WT: {seed_source}'}
            fig.savefig(out / f'{spec["stem"]}.{extension}', dpi=300, metadata=metadata)
        plt.close(fig)
    assert artist_checks == 308


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Read-only check; no models required')
    parser.add_argument('--output', type=Path, help='Optional new directory for regenerated figures')
    args = parser.parse_args()
    specs, values, wt = verify()
    if args.output:
        render(args.output, specs, values, wt)
    print(json.dumps({'status': 'PASS', 'settings': 20, 'seed_generation_rows': 660,
                      'figures': 12, 'plotted_points': len(values), 'sd_ddof': 0,
                      'model_inferences': 0, 'figures_written': 24 if args.output else 0}))


if __name__ == '__main__':
    main()
