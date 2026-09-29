"""Render approved saved results only. Refuses to overwrite any output directory."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import tempfile
from collections import defaultdict

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo', type=Path, default=Path('/Users/ahmedali/Documents/Internship/protein-fitness-ga'))
parser.add_argument('--output', type=Path)
args = parser.parse_args()
repo = args.repo.resolve()
out = (args.output or repo / 'report_figures').resolve()
if out.exists():
    raise SystemExit(f'Refusing to overwrite existing output: {out}')
if out.is_relative_to(repo / 'results'):
    raise SystemExit('Output must be outside existing results.')
audit = 'results/final_audit_20260909'
source = f'{audit}/canonical_generation_summary.csv'
seed_source = f'{audit}/canonical_per_run_generation_metrics.csv'
final_source = f'{audit}/canonical_final_summary.csv'
allowlist_path = f'{audit}/recommended_sources.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def snapshot():
    return {str(p.relative_to(repo)): {'sha256': sha(p), 'mtime_ns': p.stat().st_mtime_ns}
            for p in sorted((repo / 'results').rglob('*')) if p.is_file()}

def rows(path):
    with (repo / path).open(newline='') as f:
        return list(csv.DictReader(f))

def key(row):
    return (row['task'], row['method'], int(row['mutation_count']),
            row['crossover'] == 'True', float(row['top_fraction']), int(row['generation']))

def close(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-14, abs_tol=1e-15), (actual, expected)

before = snapshot()
allowlist = json.loads((repo / allowlist_path).read_text())
approved = {a['file']: a['sha256'] for a in allowlist['artifacts']}
for path, expected in approved.items():
    assert sha(repo / path) == expected, f'Approved artifact checksum mismatch: {path}'
for path in (source, seed_source, final_source):
    assert path in approved
summaries = {key(r): r for r in rows(source)}
assert len(summaries) == len(rows(source))
seed_rows = defaultdict(list)
for row in rows(seed_source):
    seed_rows[key(row)].append(row)
finals = {key(r): r for r in rows(final_source)}
raw_allowlist = {r['directory']: r['files_sha256'] for r in allowlist['canonical_raw_inputs']}
source_rows = {key(r): i for i, r in enumerate(rows(source), start=2)}
specs = []
for family in ('Mutation', 'Crossover', 'Selection'):
    for method in ('Random', 'ESM'):
        for protein in ('Pab1', 'AMIE'):
            settings = ([(f'Mutation {m}', m, True, 0.5) for m in (1, 5, 10)] if family == 'Mutation'
                        else [('Crossover ON', 1, True, 0.5), ('Crossover OFF', 1, False, 0.5)] if family == 'Crossover'
                        else [('Selection 50%', 1, True, 0.5), ('Selection 20%', 1, True, 0.2)])
            stem = f'{len(specs)+1:02d}_{protein}_{method}_{family}'
            specs.append(dict(stem=stem, protein=protein, method=method, family=family, settings=settings))

# Independent checks from saved per-seed metrics and hash-verified raw populations.
raw_maxima = {}
checked_keys = set()
validation = []
wt_by_protein = defaultdict(set)
for spec in specs:
    for label, mutation, crossover, selection in spec['settings']:
        for generation in range(11):
            k = (spec['protein'], spec['method'], mutation, crossover, selection, generation)
            r = summaries[k]
            sr = sorted(seed_rows[k], key=lambda r: int(r['seed']))
            assert [int(s['seed']) for s in sr] == [1, 2, 3]
            assert int(r['n_seeds']) == 3
            seed_values = []
            for s in sr:
                run = s['source_run']
                assert run in raw_allowlist, run
                if run not in raw_maxima:
                    for filename, expected in raw_allowlist[run].items():
                        assert sha(repo / run / filename) == expected, (run, filename)
                    populations = rows(f'{run}/populations.csv')
                    grouped = defaultdict(list)
                    for p in populations:
                        assert int(p['seed']) == int(s['seed'])
                        grouped[int(p['generation'])].append(float(p['fitness']))
                    assert set(grouped) == set(range(11))
                    assert all(len(v) == 100 for v in grouped.values())
                    raw_maxima[run] = {g: max(v) for g, v in grouped.items()}
                value = float(s['max_fitness'])
                assert value == raw_maxima[run][generation]
                seed_values.append(value)
                wt_by_protein[spec['protein']].add(float(s['wt_fitness']))
            mean, sd = float(r['max_fitness_mean']), float(r['max_fitness_sd_ddof0'])
            close(mean, statistics.mean(seed_values))
            close(sd, statistics.pstdev(seed_values))
            if generation == 10:
                assert mean == float(finals[k]['max_fitness_mean'])
                assert sd == float(finals[k]['max_fitness_sd_ddof0'])
            checked_keys.add(k)
            validation.append(dict(graph=spec['stem'], series=label, protein=k[0], method=k[1],
                mutation_count=mutation, crossover=crossover, top_fraction=selection, generation=generation,
                mean=mean, sd_ddof0=sd, lower=mean-sd, upper=mean+sd,
                seed1=seed_values[0], seed2=seed_values[1], seed3=seed_values[2],
                wt_fitness=float(sr[0]['wt_fitness']), source_csv=source, source_csv_line=source_rows[k],
                seed_source_csv=seed_source, raw_runs=';'.join(s['source_run'] for s in sr), status='PASS'))
assert len(validation) == 308 and len(checked_keys) == 220 and len(raw_maxima) == 60
assert all(len(v) == 1 for v in wt_by_protein.values())
wt = {p: next(iter(v)) for p, v in wt_by_protein.items()}

# Static renderer only; no project modules, GA code, or model libraries are imported.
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
interpretations = {
 ('Mutation','Pab1','Random'): 'Mutation 1 finishes with the highest average maximum fitness; mutation 5 and 10 finish lower. Mutation 10 shows no improvement in the mean maximum over these generations.',
 ('Mutation','AMIE','Random'): 'Mutation 1 finishes highest, followed by mutation 5 and mutation 10. Mutation 10 retains its initial mean maximum throughout the run.',
 ('Mutation','Pab1','ESM'): 'Mutation 1 finishes with the highest average maximum fitness, followed by mutation 5 and mutation 10. Larger mutation counts produce lower final maxima in this comparison.',
 ('Mutation','AMIE','ESM'): 'Mutation 1 finishes highest, followed by mutation 5 and mutation 10. The shaded bands describe variation across the three seeds; they are not confidence intervals.',
 ('Crossover','Pab1','Random'): 'Crossover ON finishes with a higher average maximum fitness than OFF. The ON curve gains more during the later generations.',
 ('Crossover','AMIE','Random'): 'Crossover ON finishes with a higher average maximum fitness than OFF. The advantage is modest in absolute oracle-fitness units.',
 ('Crossover','Pab1','ESM'): 'Crossover OFF finishes slightly higher on average than ON, with greater variation across seeds. The difference is descriptive and does not establish statistical significance.',
 ('Crossover','AMIE','ESM'): 'Crossover ON finishes with a higher average maximum fitness than OFF. Both settings improve over their initial mean maximum.',
 ('Selection','Pab1','Random'): 'Selection 20% finishes with a higher average maximum fitness than 50%, with greater variation across seeds. The graph describes maximum fitness only, not population mean or diversity.',
 ('Selection','AMIE','Random'): 'Selection 20% finishes with a higher average maximum fitness than 50%. This is a descriptive comparison of three seeds.',
 ('Selection','Pab1','ESM'): 'Selection 20% finishes with a higher average maximum fitness than 50%. The largest late improvement for selection 20% occurs at generation 10.',
 ('Selection','AMIE','ESM'): 'Selection 20% finishes with a higher average maximum fitness than 50%. Both curves improve during the run.'}
out.mkdir(parents=True, exist_ok=False)
shutil.copyfile(__file__, out / 'generate_figures.py')
index = ['# Final maximum-fitness figures', '', f'Repository: `{repo}`', '',
 'These 12 new figures visualize existing approved reproducible data; no experiments or model inference were run. '
 'The new layouts are derived exports, not artifacts already listed in the original audit allowlist.', '',
 f'Approval authority: `{allowlist_path}`. All 58 approved artifact hashes match. Historical data, excluded rebuilds, '
 'legacy figures and mutation 1/3 comparisons are excluded.', '',
 '**Metric:** at each generation, take the maximum raw oracle fitness in each seed’s population, then average over seeds 1–3. '
 'Shading is ±1 descriptive population SD (`ddof=0`), not SEM or a confidence interval. WT is the saved wild-type oracle score.', '',
 '**Style:** identical 8 × 5.6 inch layouts, DejaVu Sans fonts, generation ticks 0–10, line/marker encodings, '
 'and blue/orange/olive palette. The y-axis is fixed at 0.80–1.62 for all Pab1 figures and 0.220–0.270 for all AMIE figures. '
 'These focused scales do not start at zero. Protein-specific ranges preserve visibility without changing scales between comparisons for a protein.', '',
 '**Chart contract:** 12 static line charts, each comparing trajectories over 11 saved generations. '
 'Each mutation figure has three series; each operator figure has two. Lines are appropriate throughout because every figure compares generation trajectories. '
 'PNG exports are 300 dpi; PDF exports retain vector lines and embedded fonts.', '',
 f'**Exact common sources:** mean and SD: `{source}`; per-seed validation and WT: `{seed_source}`; '
 f'final-value cross-check: `{final_source}`. `PLOTTED_VALUES.csv` records every source row, plotted bound, seed value and raw run.', '',
 '**Reproduce into a fresh directory:**', '', '```sh',
 f'.venv/bin/python -B report_figures/generate_figures.py --repo "{repo}" --output /tmp/GA_report_figures_reproduced',
 '```', '', 'The generator refuses existing output directories and outputs under `results/`.', '']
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
    index += [f'## {spec["stem"]}', '',
        f'- Files: [{spec["stem"]}.png]({spec["stem"]}.png) · [{spec["stem"]}.pdf]({spec["stem"]}.pdf)',
        f'- Exact plotted mean/SD source: `{source}`.',
        f'- Exact WT/per-seed source: `{seed_source}`.',
        f'- Exact final-value check source: `{final_source}`.',
        f'- Comparison: {protein}, {method}; {comparison[family]}; controls: {controls[family]}.',
        '- Lines: ' + '; '.join(f'{label} ({style[0]}, {style[1]} line, {style[2]} marker)' for (label, *_), style in zip(spec['settings'], styles)) + f'; grey dotted WT = {wt[protein]:.17g}.',
        '- Each setting line is the mean of the three per-seed population maxima. Shading is ±1 descriptive SD (`ddof=0`).',
        '- Generation 10: ' + '; '.join(final_values) + '.',
        '- Interpretation: ' + interpretations[(family, protein, method)], '']
assert artist_checks == 308
with (out / 'PLOTTED_VALUES.csv').open('x', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(validation[0]))
    writer.writeheader()
    writer.writerows(validation)
(out / 'GRAPH_INDEX.md').write_text('\n'.join(index))
assert snapshot() == before, 'An existing result changed during generation.'
manifest = {'status': 'PASS', 'allowlist': allowlist_path, 'allowlist_sha256': sha(repo / allowlist_path),
    'approved_artifacts_hash_verified': len(approved), 'source_sha256': {p: approved[p] for p in (source, seed_source, final_source)},
    'graphs': 12, 'png_files': 12, 'pdf_files': 12, 'plotted_series_generation_points_checked': 308,
    'unique_setting_generation_points_checked': 220, 'unique_seed_generation_maxima_checked': 660,
    'raw_runs_hash_verified': 60, 'seeds': [1,2,3], 'generations': list(range(11)), 'sd_ddof': 0,
    'float_tolerance': {'relative': 1e-14, 'absolute': 1e-15},
    'rendered_line_and_band_vertices_checked': 308, 'wt_lines_checked': 12, 'wt_values': wt,
    'existing_results_unchanged': True, 'existing_result_files_hash_and_mtime_checked': len(before),
    'no_ga_or_model_imports': True, 'python': __import__('sys').version, 'matplotlib': matplotlib.__version__,
    'numpy': np.__version__, 'outputs_sha256': {p.name: sha(p) for p in sorted(out.iterdir()) if p.is_file()}}
(out / 'VALIDATION.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({k:v for k,v in manifest.items() if k not in ('outputs_sha256','source_sha256')}, indent=2))
print(f'Output: {out}')
