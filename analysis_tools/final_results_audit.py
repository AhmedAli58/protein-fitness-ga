"""Audit saved results and rebuild approved artifacts; GA/model execution is blocked."""

import argparse
import ast
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import statistics
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis_tools")]
from check_reproducibility import read_run
from experiments.run_mutation3 import WILD_TYPES
from repository_layout import resolve_recorded_path, verify_saved_file, verify_source_file, verify_reproducibility_controls

SETS = {"random13": ROOT / "results/reproducible_mutations_20260908",
        "random510": ROOT / "results/reproducible_mutations5_10_20260908",
        "esm": ROOT / "results/reproducible_esm_20260908",
        "operators": ROOT / "results/reproducible_operators_20260909"}
METRICS = ("max_fitness", "mean_fitness", "novelty", "diversity")
AA = "ACDEFGHIKLMNPQRSTVWY"
HASHES = {}
ARCHIVED_SOURCE = {}


def digest(path):
    path = Path(path).resolve()
    if path not in HASHES:
        with path.open("rb") as handle:
            HASHES[path] = hashlib.file_digest(handle, "sha256").hexdigest()
    return HASHES[path]


def archived_source(commit, name):
    if (commit,name) not in ARCHIVED_SOURCE:
        ARCHIVED_SOURCE[(commit,name)] = subprocess.check_output(["git","show",f"{commit}:{name}"],cwd=ROOT)
    return ARCHIVED_SOURCE[(commit,name)]


def verify_source(config, path):
    provenance = config["provenance"]
    rows = []
    for name in ("ga.py","experiment.py","oracle.py","reproducibility.py","run_mutation3.py"):
        saved_hash = provenance["source_sha256"][name]
        original = archived_source(provenance["git_commit"],name)
        assert hashlib.sha256(original).hexdigest() == saved_hash
        if name == "oracle.py":
            assert digest(ROOT/name) == saved_hash
        elif name == "reproducibility.py":
            verify_reproducibility_controls(saved_hash)
        elif name == "run_mutation3.py":
            # The entry-point bootstrap changed; WT/preset constants did not.
            old_tree, new_tree = ast.parse(original), ast.parse(resolve_recorded_path(name).read_text())
            assignments = lambda tree: [ast.dump(n) for n in tree.body if isinstance(n,ast.Assign)]
            assert assignments(old_tree) == assignments(new_tree)
        rows.append(dict(run=str(path.relative_to(ROOT)),file=name,recorded_commit=provenance["git_commit"],
                         saved_sha256=saved_hash,archived_hash_matches=True,current_hash_matches=digest(resolve_recorded_path(name))==saved_hash))
    # The sole GA integration change is an optional operator hook. Normalize that
    # hook away and prove the Random path has the same syntax tree as the baseline.
    original = ast.parse(archived_source(provenance["git_commit"],"ga.py"))
    for node in original.body:
        if isinstance(node,ast.FunctionDef) and node.name == "create_next_generation":
            if node.args.args[-1].arg == "mutation_operator":
                node.args.args.pop();node.args.defaults.pop()
            for child in ast.walk(node):
                if isinstance(child,ast.Call) and isinstance(child.func,ast.IfExp):
                    expected = ast.parse("mutate if mutation_operator is None else mutation_operator",mode="eval").body
                    assert ast.dump(child.func) == ast.dump(expected)
                    child.func = ast.Name(id="mutate",ctx=ast.Load())
    baseline = ast.parse(archived_source("f2ca6e9","ga.py"))
    assert ast.dump(original) == ast.dump(baseline)
    return rows


def read_csv(path):
    with Path(path).open(newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    with path.open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    with path.open("x") as handle:
        json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def key(config):
    e = config["experiment"]
    return (e["task"], "ESM" if "mutation_operator" in config else "Random",
            e["mutation_count"], e["crossover"], e["top_fraction"], e["seed"])


def inventory():
    runs = []
    for group, counts in (("random13", (1,3)), ("random510", (5,10)), ("esm", (1,5,10))):
        method = "ESM" if group == "esm" else "Random"
        for task in WILD_TYPES:
            for mutation in counts:
                for seed in (1,2,3):
                    parent = SETS[group] / "raw"
                    if method == "Random":
                        parent /= f"mutation{mutation}"
                    runs.append((group, parent / f"{task}_mutation{mutation}_seed{seed}",
                                 (task, method, mutation, True, 0.5, seed)))
    manifest = json.loads((SETS["operators"] / "execution_manifest.json").read_text())
    assert Counter(j["variant"] for j in manifest["jobs"]) == {"reference":6,"crossover_off":12,"selection20":12}
    for job in manifest["jobs"]:
        variant = job["variant"]
        runs.append(("operators", ROOT / job["output"], (job["task"],job["method"],1,
                     variant != "crossover_off", 0.2 if variant == "selection20" else 0.5, job["seed"])))
    assert len(runs) == 72
    return runs


def independent_distances(sequences, wt):
    assert len(sequences) == 100 and all(len(s) == len(wt) and set(s) <= set(AA) for s in sequences)
    novelty = sum(sum(a != b for a,b in zip(s,wt)) for s in sequences) / 100
    mismatch_sum = sum((10000 - sum(n*n for n in Counter(column).values())) // 2
                       for column in zip(*sequences))
    encoded = np.frombuffer("".join(sequences).encode(),dtype=np.uint8).reshape(100,len(wt))
    direct = np.count_nonzero(encoded[:,None,:] != encoded[None,:,:],axis=2)
    assert int(direct[np.triu_indices(100,k=1)].sum()) == mismatch_sum
    return novelty, mismatch_sum / 4950


def check_events(path, count):
    records = events = 0
    with gzip.open(path,"rt") as handle:
        for line in handle:
            r = json.loads(line)
            assert r["mutation_count"] == count and len(r["events"]) == count
            positions = random.Random(r["mutation_seed"]).sample(range(len(r["input_sequence"])),count)
            assert positions == [e["position_0based"] for e in r["events"]]
            seq = list(r["input_sequence"])
            for e in r["events"]:
                p = e["position_0based"]
                assert e["context_before"] == "".join(seq) and e["original_residue"] == seq[p]
                eligible = [a for a in AA if a != seq[p]]
                assert set(e["eligible_logits"]) == set(eligible)
                top = max(eligible,key=e["eligible_logits"].__getitem__)
                assert top == e["esm_top_prediction"] == e["final_replacement"]
                assert e["score_logit"] == e["eligible_logits"][top]
                probability = 1 / math.fsum(math.exp(s-e["score_logit"]) for s in e["eligible_logits"].values())
                assert math.isclose(probability,e["replacement_probability"],rel_tol=1e-6,abs_tol=1e-8)
                seq[p] = top
            assert "".join(seq) == r["output_sequence"]
            assert sum(a!=b for a,b in zip(seq,r["input_sequence"])) == count
            records += 1
            events += count
    return records, events


def aggregate(group_runs):
    result = []
    for generation in range(11):
        row = {"generation":generation,"n_seeds":3}
        for metric in METRICS:
            values = [r["metrics"][generation][metric] for r in group_runs]
            row[metric+"_mean"] = float(np.mean(values))
            row[metric+"_sd_ddof0"] = float(np.std(values,ddof=0))
            assert math.isclose(row[metric+"_mean"],statistics.mean(values),rel_tol=1e-14,abs_tol=1e-15)
            assert math.isclose(row[metric+"_sd_ddof0"],statistics.pstdev(values),rel_tol=1e-14,abs_tol=1e-15)
        result.append(row)
    last = result[-1]
    maxima = [r["metrics"][-1]["max_fitness"] for r in group_runs]
    last.update({f"seed{s}_final_max":v for s,v in zip((1,2,3),maxima)})
    last["worst_seed_final_max"] = min(maxima)
    last["highest_individual_score"] = max(r["best"]["score"] for r in group_runs)
    last["highest_individual_seeds"] = ";".join(str(r["key"][-1]) for r in group_runs
        if r["best"]["score"] == last["highest_individual_score"])
    last["seeds_beating_wt"] = sum(v>r["config"]["oracle"]["wt_fitness"] for v,r in zip(maxima,group_runs))
    last["seeds_improving_generation0"] = sum(v>r["metrics"][0]["max_fitness"] for v,r in zip(maxima,group_runs))
    return result


def row_key(group, row):
    task, method = row["task"],row.get("method","Random")
    mutation, cross, fraction = int(row.get("mutation_count",1)),True,0.5
    if group == "operators":
        if "comparison" in row and "setting" in row:
            if row["comparison"] == "crossover":cross = row["setting"] == "ON"
            else:fraction = float(row["setting"].rstrip("%"))/100
        elif "setting" in row:
            m,c,s = row["setting"].split(" / ")
            mutation,cross,fraction = int(m.split()[1]),c=="ON",float(s.rstrip("%"))/100
    return task,method,mutation,cross,fraction


def number_equal(value, expected):
    if isinstance(expected,bool):return value == str(expected)
    if isinstance(expected,str):return value == expected
    return float(value) == expected


def validate_tables(canonical, groups):
    checks, tables = [], {}
    for group, root in SETS.items():
        table_dir = root / "analysis"
        for path in sorted(table_dir.glob("*.csv")):
            rows = read_csv(path)
            name = path.name
            if name.startswith("historical") or name in ("initial_selection_boundary_diagnostics.csv","run_audit.csv","mutation_log_audit.csv","reference_rerun_checks.csv"):
                continue
            cells = 0
            for row in rows:
                if "compact_mean_fitness" in name:
                    task = "Pab1" if "Pab1" in name else "AMIE"
                    generation = int(row["generation"])
                    for field,value in row.items():
                        if field == "generation":continue
                        method,setting = field.split("_",1)
                        mutation,cross,fraction = 1,True,0.5
                        if group == "esm":mutation = int(setting)
                        elif name.startswith("crossover"):cross = setting == "ON"
                        else:fraction = float(setting.rstrip("%"))/100
                        a = groups[(task,method,mutation,cross,fraction)][generation]
                        assert value == f"{a['mean_fitness_mean']:.6f} ± {a['mean_fitness_sd_ddof0']:.6f}",str(path)
                        cells += 1
                    continue
                if name == "paired_differences.csv":
                    k = row_key(group,row)
                    seed,generation = int(row["seed"]),int(row["generation"])
                    if group == "esm":
                        a = (k[0],"Random",k[2],True,0.5,seed)
                        b = (k[0],"ESM",k[2],True,0.5,seed)
                        suffix = "_esm_minus_random"
                    else:
                        a = (k[0],k[1],1,True,0.5,seed)
                        b = (k[0],k[1],1,row["comparison"]!="crossover",0.2 if row["comparison"]=="selection" else 0.5,seed)
                        suffix = "_difference"
                    for m in METRICS:
                        assert float(row[m+suffix]) == canonical[b]["metrics"][generation][m]-canonical[a]["metrics"][generation][m]
                        cells += 1
                    continue
                if name == "factor_effects.csv":
                    a = (row["task"],row["method"],1,True,0.5)
                    b = (a[0],a[1],1,row["comparison"]!="crossover",0.2 if row["comparison"]=="selection" else 0.5)
                    for m in METRICS:
                        assert float(row[m+"_difference"]) == groups[b][-1][m+"_mean"]-groups[a][-1][m+"_mean"]
                        cells += 1
                    differences = [canonical[(*b,s)]["metrics"][-1]["max_fitness"]-canonical[(*a,s)]["metrics"][-1]["max_fitness"] for s in (1,2,3)]
                    assert [int(row[n]) for n in ("wins","ties","losses")] == [sum(v>0 for v in differences),sum(v==0 for v in differences),sum(v<0 for v in differences)]
                    continue
                k = row_key(group,row)
                generation = int(row.get("generation",10))
                if "seed" in row:
                    run = canonical[(*k,int(row["seed"]))]
                    expected = dict(run["metrics"][generation])
                    expected.update(generation0_max=run["metrics"][0]["max_fitness"],
                        beats_wt=expected["max_fitness"]>run["config"]["oracle"]["wt_fitness"],
                        improves_generation0=expected["max_fitness"]>run["metrics"][0]["max_fitness"])
                    if name.startswith("highest_individual"):
                        expected.update(run["best"])
                else:
                    expected = groups[k][generation]
                for field,value in row.items():
                    if field in expected:
                        assert number_equal(value,expected[field]),f"{path}: {k} {field}: {value} != {expected[field]}"
                        cells += 1
                assert cells > 0,str(path)
            checks.append({"file":str(path.relative_to(ROOT)),"rows":len(rows),"numeric_or_extreme_cells_checked":cells,"status":"PASS","sha256":digest(path)})
            tables[(group,name)] = rows
    return checks,tables


def cast_rows(rows):
    def convert(k,v):
        if k in ("task","method","comparison","setting","highest_individual_seeds"):return v
        if k in ("generation","n_seeds","mutation_count","seed","seeds_beating_wt","seeds_improving_generation0","attempts","events","wins","ties","losses"):return int(v)
        if v in ("True","False"):return v=="True"
        try:return float(v)
        except ValueError:return v
    return [{k:convert(k,v) for k,v in row.items()} for row in rows]


def compare_rebuild(new,old):
    if new.suffix == ".pdf":
        normalize = lambda b:re.sub(rb"/(CreationDate|ModDate)\s*\(D:[^)]*\)",b"/TIMESTAMP",b)
        same = normalize(new.read_bytes()) == normalize(old.read_bytes())
        mode = "all PDF bytes except CreationDate/ModDate metadata"
    elif new.suffix == ".md":
        same = [l for l in new.read_text().splitlines() if l.startswith("|")] == [l for l in old.read_text().splitlines() if l.startswith("|")]
        mode = "all Markdown table rows exactly; command output paths excluded"
    else:
        same,mode = digest(new)==digest(old),"byte-identical"
    assert same,f"Artifact regeneration differs: {old}"
    return {"original":str(old.relative_to(ROOT)),"rebuilt":str(new.relative_to(ROOT)),"comparison":mode,"status":"PASS"}


def block_model_and_ga_execution():
    # These guards make accidental model construction or GA execution fail immediately.
    import ga,experiment,oracle,esm_mutation
    def forbidden(*args,**kwargs):raise RuntimeError("GA/model execution forbidden in final data-only audit")
    ga.create_next_generation = ga.create_initial_population = ga.mutate = forbidden
    experiment.run_experiment = forbidden
    oracle.TapeOracle.__init__ = esm_mutation.ESMGuidedMutator.__init__ = forbidden


def rebuild(output,tables,thresholds,groups):
    block_model_and_ga_execution()
    from analysis_tools.analyze_random_vs_esm import plots as esm_plots,write_report as esm_report
    from analysis_tools.analyze_operators import make_plots as operator_plots,report as operator_report
    from analyze_mutation_5_10 import plot_metrics
    from analysis_tools.analyze_random_mutations import plots as legacy_plots
    rows = []
    approved = output / "approved"
    approved.mkdir()
    for group in ("random510","esm","operators"):
        dest = approved / group
        dest.mkdir()
        summaries = cast_rows(tables[(group,"generation_summary.csv")])
        if group == "random510":
            plot_metrics(dest,summaries)
        elif group == "esm":
            finals = cast_rows(tables[(group,"final_summary.csv")])
            audits = cast_rows(read_csv(SETS[group]/"analysis/mutation_log_audit.csv"))
            esm_plots(dest,summaries,thresholds)
            esm_report(dest,SETS[group].relative_to(ROOT),summaries,finals,thresholds,audits)
        else:
            finals = cast_rows(tables[(group,"final_summary.csv")])
            contrasts = cast_rows(tables[(group,"factor_effects.csv")])
            checks = cast_rows(read_csv(SETS[group]/"analysis/reference_rerun_checks.csv"))
            operator_plots(dest,summaries,thresholds)
            operator_report(dest,SETS[group],summaries,finals,contrasts,tables[("esm","final_summary.csv")],checks)
        for path in sorted(dest.iterdir()):
            rows.append(compare_rebuild(path,SETS[group]/"analysis"/path.name))
        # Companion tables were independently reconciled above, not regenerated here.
        for (table_group,name),_ in tables.items():
            if table_group == group and not (dest/name).exists():
                (dest/name).write_bytes((SETS[group]/"analysis"/name).read_bytes())
        if (dest/"REPORT.md").exists():
            report_path = dest/"REPORT.md"
            relative_source = os.path.relpath(SETS[group], dest)
            note = ("\n\nThis is a data-only rebuild of the completed batch report. Experiment commands above are provenance, "
                    "not instructions needed to regenerate these tables. Source logs, configurations and execution manifest "
                    f"remain in the [original batch directory]({relative_source}). "
                    "Use `analysis_tools/final_results_audit.py --output-dir results/final_audit_NEW_DIRECTORY` "
                    "with the project Python to rebuild without running the GA.\n")
            report_path.write_text(report_path.read_text()+note)
    # Rebuild the explicitly historical overlay for audit evidence, never for final use.
    excluded = output / "excluded_rebuilds" / "random13"
    excluded.mkdir(parents=True)
    historical = cast_rows(read_csv(SETS["random13"]/"analysis/historical_aggregate_comparison.csv"))
    legacy_plots(excluded,cast_rows(tables[("random13","generation_summary.csv")]),historical)
    for path in sorted(excluded.iterdir()):
        rows.append(compare_rebuild(path,SETS["random13"]/"analysis"/path.name))
    # A clean replacement is computed only from audited reproducible populations.
    import matplotlib.pyplot as plt
    dest = approved / "random13"
    dest.mkdir()
    for name,metrics in (("fitness_trajectories_reproducible_only",METRICS[:2]),("novelty_diversity_reproducible_only",METRICS[2:])):
        fig,axes = plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
        for i,task in enumerate(WILD_TYPES):
            for ax,m in zip(axes[i],metrics):
                for count,color in ((1,"#0072B2"),(3,"#D55E00")):
                    data = groups[(task,"Random",count,True,0.5)]
                    x=np.arange(11); y=np.array([r[m+"_mean"] for r in data]);sd=np.array([r[m+"_sd_ddof0"] for r in data])
                    ax.plot(x,y,marker="o",markersize=3,color=color,label=f"Mutation {count}")
                    ax.fill_between(x,y-sd,y+sd,color=color,alpha=0.15)
                ax.set(title=f"{task} · {m.replace('_',' ')}",xlabel="Generation",xticks=range(11),ylabel="Oracle fitness" if "fitness" in m else "Residue mismatches")
                ax.grid(alpha=0.2);ax.legend()
        fig.suptitle("Reproducible Random mutation 1/3 only\nSeeds 1–3: mean ± descriptive SD (ddof=0)")
        for ext in ("png","pdf"):fig.savefig(dest/f"{name}.{ext}",dpi=180)
        plt.close(fig)
    return rows


def export_results(output,canonical,groups,physical,duplicates,checks,rebuilt,source_files,protected):
    run_rows=[];generation_rows=[];summaries=[];finals=[];per_seed=[]
    for r in physical:
        task,method,mutation,cross,fraction,seed=r["key"]
        run_rows.append(dict(task=task,method=method,mutation_count=mutation,crossover=cross,
            top_fraction=fraction,seed=seed,canonical=r is canonical[r["key"]],
            directory=str(r["path"].relative_to(ROOT)),config_file=str((r["path"]/"config.json").relative_to(ROOT)),
            config_sha256=digest(r["path"]/"config.json"),population_file=str((r["path"]/"populations.csv").relative_to(ROOT)),
            population_sha256=digest(r["path"]/"populations.csv"),population_records=1100,esm_events=r["events"]))
    for k,r in sorted(canonical.items()):
        task,method,mutation,cross,fraction,seed=k
        prefix=dict(task=task,method=method,mutation_count=mutation,crossover=cross,top_fraction=fraction,seed=seed,
                    source_run=str(r["path"].relative_to(ROOT)))
        generation_rows.extend({**prefix,**m} for m in r["metrics"])
        per_seed.append({**prefix,**r["metrics"][-1],"generation0_max":r["metrics"][0]["max_fitness"],
                         "improves_generation0":r["metrics"][-1]["max_fitness"]>r["metrics"][0]["max_fitness"],**r["best"]})
    for k,data in sorted(groups.items()):
        task,method,mutation,cross,fraction=k
        prefix=dict(task=task,method=method,mutation_count=mutation,crossover=cross,top_fraction=fraction)
        for r in data:
            summaries.append({**prefix,**{f:r[f] for f in ("generation","n_seeds",*[m+s for m in METRICS for s in ("_mean","_sd_ddof0")])}})
        finals.append({**prefix,**data[-1]})
    assert len(generation_rows)==726 and len(summaries)==242 and len(finals)==22
    highest=[];best_config=[]
    for task in WILD_TYPES:
        for method in ("Random","ESM"):
            for scope in ("all_audited_counts_including_random3","matched_counts_1_5_10_and_operator_variants"):
                eligible=[r for k,r in canonical.items() if k[0]==task and k[1]==method and (scope.startswith("all_") or k[2]!=3)]
                score=max(r["best"]["score"] for r in eligible)
                for r in eligible:
                    if r["best"]["score"]==score:
                        highest.append(dict(scope=scope,task=task,method=method,mutation_count=r["key"][2],crossover=r["key"][3],
                            top_fraction=r["key"][4],seed=r["key"][5],**r["best"],source_run=str(r["path"].relative_to(ROOT))))
            candidates=[r for r in finals if r["task"]==task and r["method"]==method]
            best_config.append(max(candidates,key=lambda r:r["max_fitness_mean"]))
    for name,rows in (("run_inventory",run_rows),("canonical_per_run_generation_metrics",generation_rows),
                      ("canonical_generation_summary",summaries),("canonical_final_summary",finals),
                      ("canonical_final_per_seed",per_seed),("highest_individuals_by_scope",highest),
                      ("best_tested_configurations",best_config)):
        write_csv(output/f"{name}.csv",rows)
    lines=["# Final reproducible results summary","",
        "Generation 10; mean ± descriptive SD over seeds 1–3 (`ddof=0`). Fitness is raw oracle output. "
        "All values below trace to the canonical reproducible populations listed in run_inventory.csv. "
        "Six identical reference reruns are counted once; historical runs are excluded.","",
        "| Protein | Mutation / crossover / selection | Random max ± SD | ESM max ± SD | Random population mean ± SD | ESM population mean ± SD |",
        "|---|---|---:|---:|---:|---:|"]
    compact=[]
    for task in WILD_TYPES:
        for mutation,cross,fraction in ((1,True,0.5),(5,True,0.5),(10,True,0.5),(1,False,0.5),(1,True,0.2)):
            a,b=[groups[(task,method,mutation,cross,fraction)][-1] for method in ("Random","ESM")]
            setting=f"{mutation} / {'ON' if cross else 'OFF'} / {fraction:.0%}"
            cells=[f"{r[m+'_mean']:.6f} ± {r[m+'_sd_ddof0']:.6f}" for m in METRICS[:2] for r in (a,b)]
            lines.append(f"| {task} | {setting} | "+" | ".join(cells)+" |")
            compact.append(dict(task=task,setting=setting,random_max=cells[0],esm_max=cells[1],random_population_mean=cells[2],esm_population_mean=cells[3]))
    write_csv(output/"compact_final_results.csv",compact)
    lines += ["","Mutation-range rows use crossover ON and selection 50%. Crossover and selection comparisons use mutation 1. "
        "Random mutation 3 is audited and retained in canonical_final_summary.csv; no ESM mutation-3 experiment exists, so no matched ESM value is implied.","",
        "## Best tested configuration by mean final maximum","",
        "| Protein | Strategy | Mutation | Crossover | Selection | Maximum mean ± SD | Worst-seed maximum |",
        "|---|---|---:|---|---:|---:|---:|"]
    for r in best_config:
        lines.append(f"| {r['task']} | {r['method']} | {r['mutation_count']} | {'ON' if r['crossover'] else 'OFF'} | {r['top_fraction']:.0%} | "
                     f"{r['max_fitness_mean']:.6f} ± {r['max_fitness_sd_ddof0']:.6f} | {r['worst_seed_final_max']:.6f} |")
    lines += ["","## Highest individual across all audited configurations","",
        "This scope includes Random mutation 3, unlike the restricted Random-vs-ESM mutation-1/5/10 comparison.","",
        "| Protein | Strategy | Score | Mutation | Crossover | Selection | Seed | First generation |",
        "|---|---|---:|---:|---|---:|---:|---:|"]
    for r in highest:
        if not r["scope"].startswith("all_"):continue
        lines.append(f"| {r['task']} | {r['method']} | {r['score']:.6f} | {r['mutation_count']} | {'ON' if r['crossover'] else 'OFF'} | "
                     f"{r['top_fraction']:.0%} | {r['seed']} | {r['first_generation']} |")
    lines += ["","## Concise interpretation","",
        "- Mutation 1 gives the largest average final maximum among 1/5/10 for each protein and strategy under the original ON/50% controls. ESM has higher aggregate max and population-mean fitness in all ten matched settings in the table.",
        "- Crossover ON beats OFF in all six matched Random seeds for final maximum. ESM is mixed: OFF slightly raises the Pab1 mean maximum with higher SD, while AMIE favors ON on average.",
        "- Selection 20% increases average final maximum in all four protein/strategy groups, but decreases diversity in all four. Population mean improves for Pab1 and slightly declines for AMIE.",
        "- The best tested configuration by average final maximum is mutation 1 / ON / 20% for both strategies and proteins. This does not imply that it is optimal outside the tested settings.",
        "- Highest individual and strongest average are different criteria: Random Pab1 mutation 3 seed 2 reaches 1.744896, while its three-seed mean is 1.271315 ± 0.336009. The restricted 1/5/10-plus-operators maximum is 1.556005 at mutation 1 / ON / 20%, seed 2.","",
        "These are descriptive results from three seeds, not significance tests or measured biological function. Mutation 5/10 interactions with crossover OFF or selection 20% were not tested. "
        "Novelty/diversity use unnormalized residue counts and should not be compared directly between proteins of different lengths.","",
        "Full precision, per-seed maxima, highest sequences, generation-wise metrics, novelty/diversity and worst-seed scores are in the canonical CSVs. "
        "Use only the approved artifacts listed in recommended_sources.json for final reporting.",""]
    (output/"FINAL_RESULTS_SUMMARY.md").write_text("\n".join(lines))
    excluded=[]
    def exclude(path,reason):
        excluded.append(dict(file=str(path.relative_to(ROOT)),reason=reason,sha256=digest(path)))
    for path in sorted((ROOT/"results").glob("*.csv")):exclude(path,"Historical summary-only run; no reproducible full-population provenance")
    for parent in (ROOT,ROOT/"plots",ROOT/"docs/legacy/figures"):
        for path in sorted(parent.glob("*.png")):exclude(path,"Legacy image from historical results/*.csv plotting workflow; not a final reproducible figure")
    for parent in (ROOT,ROOT/"docs/legacy/scripts"):
        for path in sorted(parent.glob("plot_*.py")):exclude(path,"Legacy plotting entry point reads historical results/*.csv; do not use to rebuild final results")
    for group in ("random13","random510"):
        for path in sorted((SETS[group]/"analysis").glob("historical*.csv")):exclude(path,"Explicit historical comparison/availability audit; not a final reproducible result source")
        exclude(SETS[group]/"analysis/REPORT.md","Archival batch report contains historical-comparison context; use the final audit/summary for final reporting")
    exclude(SETS["random13"]/"analysis/initial_selection_boundary_diagnostics.csv","Contains historical delta columns; diagnostic evidence only")
    for ext in ("png","pdf"):
        exclude(SETS["random13"]/f"analysis/fitness_trajectories.{ext}","Intentionally overlays historical max/mean curves; replaced by approved/random13/fitness_trajectories_reproducible_only")
    write_csv(output/"do_not_use_for_final_results.csv",excluded)
    for c in checks:source_files.append(dict(file=c["file"],sha256=c["sha256"],role="audited derived reproducible table"))
    for path in sorted((ROOT/"analysis_tools").glob("*.py")):
        source_files.append(dict(file=str(path.relative_to(ROOT)),sha256=digest(path),role="audit/plot source code; never an experimental result"))
    write_csv(output/"exact_files_audited.csv",source_files)
    allowed=[str(p.relative_to(ROOT)) for p in sorted((output/"approved").rglob("*")) if p.is_file()]
    allowed += [str((output/name).relative_to(ROOT)) for name in ("FINAL_RESULTS_SUMMARY.md","compact_final_results.csv","canonical_per_run_generation_metrics.csv",
                "canonical_generation_summary.csv","canonical_final_summary.csv","canonical_final_per_seed.csv","highest_individuals_by_scope.csv","best_tested_configurations.csv")]
    write_json(output/"recommended_sources.json",{
        "purpose":"Explicit final-report allowlist: no historical run, table or overlay is a final numeric source",
        "artifacts":[dict(file=p,sha256=digest(ROOT/p)) for p in allowed],
        "canonical_raw_inputs":[dict(directory=str(r["path"].relative_to(ROOT)),files_sha256={n:digest(r["path"]/n) for n in ("config.json","populations.csv","summary.csv")}) for r in canonical.values()],
        "scope":"66 unique configurations, three seeds per group; mutation3 Random only is supplementary",
        "excluded_rebuilds":"Audit evidence only; not approved final figures"})
    old_stamp=json.loads((SETS["esm"]/"analysis/validation.json").read_text())["analysis_script_sha256"]
    archived=subprocess.check_output(["git","show","452edf1:analysis_tools/analyze_random_vs_esm.py"],cwd=ROOT)
    assert hashlib.sha256(archived).hexdigest()==old_stamp
    current=digest(ROOT/"analysis_tools/analyze_random_vs_esm.py")
    status=[
        (1,"Intended run configurations","PASS","PASS","72 saved directories checked against the explicit requested matrix, WT, oracle hashes and deterministic settings."),
        (2,"Fair matching of comparisons","PASS","PASS","Scientific settings/oracles and ordered generation 0 match; operator pairs have exact runtime equality. Cross-strategy environment caveats below are disclosed."),
        (3,"Final metrics trace to reproducible populations","PASS","PASS",f"All {len(checks)} numeric result tables reconciled to raw populations; all final canonical metrics independently rebuilt."),
        (4,"No historical data in final plots/tables","FAIL","PASS","The archived Random 1/3 fitness plot overlays historical curves. It is excluded and replaced with a clean figure. Later ESM/operator results contain no historical numeric input."),
        (5,"Mean and descriptive SD, ddof=0","PASS","PASS","All seed aggregates independently checked with statistics.mean/pstdev; exactly three seeds, never duplicate reruns."),
        (6,"Consistent novelty/diversity definitions","PASS","PASS","Mean raw Hamming distance from WT; mean over 4,950 unordered non-self pairs. Direct pairwise and column-count calculations agree."),
        (7,"Highest and worst-seed scores match raw populations","PASS","PASS","Every saved per-setting extreme matches raw data. The all-audited-scope Pab1 Random record is 1.744896, not the restricted-subset record 1.556005."),
        (8,"Rebuild without GA or model inference","PASS","PASS",f"{len(rebuilt)} existing artifacts rebuilt and compared; PNG/CSV bytes and all Markdown table rows match, PDF metadata dates excluded. GA/model entry points blocked.")]
    write_csv(output/"checks.csv",[dict(check=i,description=d,existing_collection=s,approved_final_bundle=f,evidence=e) for i,d,s,f,e in status])
    audit=["# Final reproducibility and results audit","",
        "**The approved final bundle passes all eight checks. The existing archive fails the historical-free figure check:** "
        "Random mutation-1/3 fitness_trajectories intentionally includes historical overlays. No accidental historical numeric contamination was found in the later Random-vs-ESM or operator comparisons. "
        "No GA run, oracle inference, ESM inference, model download or behavior change was performed.","",
        "| Check | Existing collection | Approved final bundle | Evidence |","|---|---|---|---|"]
    audit += [f"| {i}. {d} | {s} | {f} | {e} |" for i,d,s,f,e in status]
    audit += ["","## Audited scope and exact sources","",
        "- 72 physical saved runs, 79,200 population rows. Six current-environment Random mutation-1 references are identical copies of earlier reproducible runs, leaving 66 unique configurations and 72,600 canonical population rows.",
        "- Random mutation 1/3: results/reproducible_mutations_20260908/raw; Random 5/10: results/reproducible_mutations5_10_20260908/raw.",
        "- ESM mutation 1/5/10: results/reproducible_esm_20260908/raw; crossover/selection variants and refreshed Random controls: results/reproducible_operators_20260909/raw.",
        "- [run_inventory.csv](run_inventory.csv) names every exact configuration/population file and identifies canonical copies. [exact_files_audited.csv](exact_files_audited.csv) records paths and SHA-256 hashes. [recommended_sources.json](recommended_sources.json) is the final reporting allowlist.","",
        "## Findings and inconsistencies","",
        "1. **Historical overlay:** results/reproducible_mutations_20260908/analysis/fitness_trajectories.png and .pdf deliberately mix labeled historical and reproducible curves. Their presence in a reproducible-named directory makes them unsafe as final reproducible-only figures. The clean replacements are approved/random13/fitness_trajectories_reproducible_only.png and .pdf. The old files were preserved.",
        "2. **Extreme-score scope:** prior operator-summary statements refer to mutation 1/5/10 plus operator variants. Across that subset the Pab1 Random maximum is 1.556005, selection 20%, seed 2. Across all now-audited sets, including Random mutation 3, the maximum is 1.744896, mutation 3, seed 2. Both subset values match raw populations; unqualified global wording should use the latter. The final summary makes the scopes explicit.",
        "3. **Runtime caveat:** Random and ESM preserve different PYTHONHASHSEED settings (unset versus 1). Older Random 3/5/10 environments also lack seven subsequently added ESM dependencies; common package versions, Torch build/thread settings, deterministic settings, WT/oracle configuration and paired generation-0 sequences/fitness agree. Scientific comparisons are matched; complete cross-strategy environment identity is not claimed. Within each crossover/selection strategy comparison, runtime configurations match exactly.",
        "4. **Duplicate references:** six Random mutation-1 reruns must not be counted as six extra biological/computational replicates. They have identical population and summary CSVs, are documented in duplicate_reproducible_runs.csv, and are deduplicated in canonical tables.",
        f"5. **Versioned analysis stamp:** the old ESM validation records analysis SHA {old_stamp}; the current helper SHA is {current}. The archived SHA matches Git commit 452edf1. The later helper extension reads crossover/selection from configuration; current regenerated ESM figures/tables still match. This is a versioned-source difference, not a raw-result discrepancy.",
        "6. **Historical 5/10 unavailable:** the old 5/10 comparison artifact records missing historical files; no historical values were substituted. This does not affect the reproducible 5/10 baselines.",
        "7. **Versioned runner/GA sources:** all saved core-source hashes match their recorded Git commits. The oracle remains byte-identical; RNG/runtime controls and WT/preset constants remain unchanged after entry-point relocation and source-inventory metadata updates. The GA syntax trees match the original reproducible baseline after removing the optional ESM mutation hook; Random mutation logic is unchanged. Runner differences add the hook/metadata and CLI acceptance of counts 5/10. See source_version_checks.csv. Every saved per-run metrics.csv also agrees exactly with its raw population.","",
        "## Stale/historical files to avoid","",
        "[do_not_use_for_final_results.csv](do_not_use_for_final_results.csv) lists every excluded file individually with its reason and hash: the 30 results/*.csv historical summaries; legacy root/plots images and plot_*.py entry points; historical comparison/diagnostic CSVs; archival mixed-context reports; and the Random 1/3 historical-overlay figure. "
        "These files remain preserved as historical evidence. excluded_rebuilds/ is also audit evidence only, not an approved result source.","",
        "## Recommended reporting sources","",
        "Use FINAL_RESULTS_SUMMARY.md and the canonical CSVs for the final narrative and tables. Use approved/esm/ for mutation 1/5/10 comparisons, approved/operators/ for crossover and selection, approved/random510/ for Random 5/10 trajectories, and approved/random13/ for clean Random 1/3 figures. "
        "The regenerated ESM/operator reports include the compact mean-fitness tables, per-seed extrema and novelty/diversity. Their highest-score scope is their named comparison; use highest_individuals_by_scope.csv for the all-audited-set record.","",
        "## Rebuild command and limits","","```sh",
        f".venv/bin/python -B analysis_tools/final_results_audit.py --output-dir results/final_audit_NEW_DIRECTORY","```","",
        "The command requires a new directory, reads saved data, verifies every numeric source, regenerates artifacts and blocks GA/model execution. "
        "The excluded historical overlay is rebuilt separately solely to verify its provenance; it never contributes to approved final metrics. "
        "Population fitness/maxima use exact saved floats. Seed-aggregate checks reproduce NumPy mean/std(ddof=0), with an independent statistics implementation checked to 1e-14 relative / 1e-15 absolute tolerance. "
        "PDF CreationDate/ModDate metadata is ignored when comparing regenerated bytes; all other PDF bytes are checked. "
        "This audit verifies saved-data integrity and regeneration, not a new independent end-to-end experiment repeat or biological validation. No branch was merged.",""]
    (output/"FINAL_AUDIT_REPORT.md").write_text("\n".join(audit))
    HASHES.clear()
    assert all(digest(ROOT/p)==h for p,h in protected.items()),"A pre-existing artifact changed"
    write_json(output/"audit_validation.json",dict(physical_runs=72,canonical_runs=66,
        physical_population_rows=79200,canonical_population_rows=72600,groups=22,seed_sd_ddof=0,
        checked_existing_tables=len(checks),rebuilt_artifacts=len(rebuilt),historical_free_existing_collection=False,
        approved_bundle_all_checks_pass=True,preexisting_files_unchanged=len(protected),
        mutation_events_checked=sum(r["events"] for r in physical),ga_and_model_execution_blocked=True,
        source_sha256=digest(Path(__file__)),source_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()))
    print("AUDIT COMPLETE",output,flush=True)


def check_final_bundle(canonical, groups):
    """Read-only validation of the published bundle, including relocated evidence."""
    saved = ROOT / "results/final_audit_20260909"
    manifest = json.loads((saved/"recommended_sources.json").read_text())
    for entry in manifest["artifacts"]:
        verify_saved_file(entry["file"], entry["sha256"])
    for run in manifest["canonical_raw_inputs"]:
        for name, expected in run["files_sha256"].items():
            verify_saved_file(Path(run["directory"])/name, expected)
    for entry in read_csv(saved/"exact_files_audited.csv"):
        if entry["file"].endswith(".py"):
            verify_source_file(entry["file"], entry["sha256"])
        else:
            verify_saved_file(entry["file"], entry["sha256"])
    for entry in read_csv(saved/"do_not_use_for_final_results.csv"):
        verify_saved_file(entry["file"], entry["sha256"])
    stamp = json.loads((saved/"audit_validation.json").read_text())
    assert stamp["approved_bundle_all_checks_pass"] and stamp["canonical_runs"] == 66
    verify_source_file("analysis_tools/final_results_audit.py", stamp["source_sha256"])

    def group_key(row):
        return (row["task"], row["method"], int(row["mutation_count"]),
                row["crossover"] == "True", float(row["top_fraction"]))
    expected_counts = {"canonical_generation_summary.csv":242, "canonical_final_summary.csv":22,
                       "canonical_per_run_generation_metrics.csv":726, "canonical_final_per_seed.csv":66,
                       "best_tested_configurations.csv":4}
    for name, count in expected_counts.items():
        rows = read_csv(saved/name)
        assert len(rows) == count
        for row in rows:
            k = group_key(row)
            generation = int(row.get("generation", 10))
            if "seed" in row:
                run = canonical[(*k,int(row["seed"]))]
                expected = {**run["metrics"][generation], **run["best"],
                            "source_run":str(run["path"].relative_to(ROOT)),
                            "generation0_max":run["metrics"][0]["max_fitness"],
                            "improves_generation0":run["metrics"][-1]["max_fitness"]>run["metrics"][0]["max_fitness"]}
            else:
                expected = groups[k][generation]
            for field, value in row.items():
                if field in expected:
                    assert number_equal(value,expected[field]), (name,k,field)
            if name == "best_tested_configurations.csv":
                assert float(row["max_fitness_mean"]) == max(v[-1]["max_fitness_mean"] for key,v in groups.items() if key[:2]==k[:2])
    for row in read_csv(saved/"highest_individuals_by_scope.csv"):
        k=group_key(row);run=canonical[(*k,int(row["seed"]))]
        for field,value in run["best"].items():assert number_equal(row[field],value)
        eligible=[r for key,r in canonical.items() if key[:2]==k[:2] and
                  (row["scope"].startswith("all_") or key[2]!=3)]
        assert float(row["score"])==max(r["best"]["score"] for r in eligible)
    for row in read_csv(saved/"compact_final_results.csv"):
        mutation,crossover,selection=row["setting"].split(" / ")
        for method in ("Random","ESM"):
            final=groups[(row["task"],method,int(mutation),crossover=="ON",float(selection.rstrip("%"))/100)][-1]
            for field,metric in (("max","max_fitness"),("population_mean","mean_fitness")):
                assert row[method.lower()+"_"+field]==f"{final[metric+'_mean']:.6f} ± {final[metric+'_sd_ddof0']:.6f}"
    return len(manifest["artifacts"])


def main():
    if not __debug__:
        raise SystemExit("Verification requires assertions; do not use python -O or PYTHONOPTIMIZE.")
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output-dir",type=Path)
    mode.add_argument("--check-only",action="store_true",help="Strict full audit: verify saved data AND local oracle/ESM files; no writes or inference")
    mode.add_argument("--saved-data-only",action="store_true",help="Verify saved data, tables and provenance without accessing model files; no writes or inference")
    args=parser.parse_args();output=args.output_dir.resolve() if args.output_dir else None
    read_only = args.check_only or args.saved_data_only
    if read_only:
        block_model_and_ga_execution()
    if output is not None:
        assert output.is_relative_to(ROOT) and not output.exists()
    protected = {str(p.relative_to(ROOT)):digest(p) for parent in (ROOT/"results",ROOT/"plots",ROOT/"esm_validation",ROOT/"reproducibility_tests") for p in parent.rglob("*") if p.is_file()}
    protected.update({str(p.relative_to(ROOT)):digest(p) for p in ROOT.glob("*.png")})
    if output is not None:
        output.mkdir(parents=True)
    physical,canonical,duplicates,source_files = [],{},[],[]
    source_checks,raw_metric_checks = [],[]
    oracle_configs = {}
    for group,path,expected_key in inventory():
        config,summary,populations = read_run(path)
        source_checks.extend(verify_source(config,path))
        k=key(config);assert k==expected_key
        e=config["experiment"]
        assert all(e[n]==v for n,v in {"population_size":100,"generations":10,"elite_count":1,"medium_count":0,"children_per_generation":99,"wild_type":WILD_TYPES[k[0]],"initial_mutation_count":1,"initial_population_seed":k[-1]}.items())
        assert e["generation_seeds"] == [k[-1]*1000+g+1 for g in range(10)]
        assert e["amino_acids"]==AA and e["fitness"]=="raw TAPE value prediction; no normalization"
        for name,expected in {
            "selection":"fitness >= WT; stable descending sort; ceil(eligible * top_fraction), minimum 1",
            "crossover_method":"one point; cut uniformly in [1, sequence length - 1]",
            "initial_population":"WT plus unique single mutants",
            "parent_sampling":"uniform; distinct parent sequences for crossover",
            "duplicate_policy":"reject previously evaluated sequences and duplicate children",
            "replacement":"elite, medium survivors, then highest-fitness children",
            "child_seed_range_inclusive":[0,1000000],
            "mutation_method":("distinct random positions; sequential ESM top-1 excluding current residue" if k[1]=="ESM"
                               else "distinct positions; uniform amino acid excluding current residue"),
        }.items():assert e[name]==expected
        oracle_configs.setdefault(k[0],config["oracle"]);assert config["oracle"]==oracle_configs[k[0]]
        assert config["oracle"]["eval_mode"] and config["oracle"]["device"]=="cpu"
        assert config["oracle"]["batch_size"]==32 and config["oracle"]["wt_batch_size"]==1
        assert config["runtime"]["deterministic_algorithms"] and not config["runtime"]["deterministic_warn_only"]
        if not args.saved_data_only:
            for name,h in config["oracle"]["files_sha256"].items():assert digest(ROOT/config["oracle"]["path"]/name)==h
        events=0
        for marker in ("esm_completed.json","operator_completed.json"):
            if (path/marker).exists():
                completed=json.loads((path/marker).read_text())
                for name,h in completed["files_sha256"].items():assert digest(path/name)==h
        if k[1]=="ESM":
            assert config["mutation_operator"]["operator_sha256"]==digest(ROOT/"esm_mutation.py")
            assert config["mutation_operator"]["device"]=="cpu"
            checkpoint=config["mutation_operator"]["checkpoint"]
            assert checkpoint["model_id"]=="facebook/esm2_t30_150M_UR50D"
            assert checkpoint["revision"]=="a695f6045e2e32885fa60af20c13cb35398ce30c"
            if not args.saved_data_only:
                for name,info in checkpoint["files"].items():assert digest(ROOT/checkpoint["snapshot_path"]/name)==info["sha256"]
            attempts,events=check_events(path/"esm_mutations.jsonl.gz",k[2])
            assert (attempts,events)==(completed["attempts"],completed["mutation_events"])
        metrics=[]
        for g,pop in enumerate(populations):
            seqs=[r["sequence"] for r in pop];assert len(set(seqs))==100
            fitness=[float(r["fitness"]) for r in pop]
            novelty,diversity=independent_distances(seqs,WILD_TYPES[k[0]])
            metrics.append(dict(generation=g,max_fitness=max(fitness),mean_fitness=sum(fitness)/100,
                                novelty=novelty,diversity=diversity,wt_fitness=config["oracle"]["wt_fitness"],population_size=100))
        assert metrics[0]["novelty"]==0.99
        if (path/"metrics.csv").exists():
            saved_metrics=read_csv(path/"metrics.csv")
            assert len(saved_metrics)==11
            for g,row in enumerate(saved_metrics):
                expected={**metrics[g],"task":k[0],"method":k[1],"mutation_count":k[2],"seed":k[-1]}
                for name,value in row.items():
                    if name in expected:assert number_equal(value,expected[name]),f"{path}/metrics.csv: {g} {name}"
            raw_metric_checks.append(dict(file=str((path/"metrics.csv").relative_to(ROOT)),generations=11,status="PASS"))
        assert all(a["max_fitness"]<=b["max_fitness"] for a,b in zip(metrics,metrics[1:]))
        best=max((r for p in populations for r in p),key=lambda r:float(r["fitness"]))
        run=dict(key=k,path=path,config=config,populations=populations,metrics=metrics,
                 best=dict(score=float(best["fitness"]),sequence=best["sequence"],first_generation=int(best["generation"])),events=events)
        if k in canonical:
            old=canonical[k]
            assert old["populations"]==populations
            assert all(digest(old["path"]/n)==digest(path/n) for n in ("populations.csv","summary.csv"))
            duplicates.append(dict(original=str(old["path"].relative_to(ROOT)),recommended=str(path.relative_to(ROOT)),status="identical reproducible copy; count once, not as extra seeds"))
        canonical[k]=run;physical.append(run)
        for f in sorted(path.iterdir()):
            if f.is_file():source_files.append(dict(file=str(f.relative_to(ROOT)),sha256=digest(f),role="saved reproducible run"))
        print("Audited",path.name,flush=True)
    assert len(physical)==72 and len(canonical)==66 and len(duplicates)==6
    grouped=defaultdict(list)
    for k,r in sorted(canonical.items()):grouped[k[:-1]].append(r)
    assert all([r["key"][-1] for r in members]==[1,2,3] for members in grouped.values())
    groups={k:aggregate(v) for k,v in grouped.items()}
    fairness=[]
    for k,r in canonical.items():
        task,method,mutation,cross,fraction,seed=k
        if method=="ESM":
            other=canonical[(task,"Random",mutation,cross,fraction,seed)]
            assert all(v==other["config"]["experiment"][n] for n,v in r["config"]["experiment"].items() if n!="mutation_method")
            assert r["populations"][0]==other["populations"][0]
            a,b=r["config"]["runtime"],other["config"]["runtime"]
            assert all(a[n]==b[n] for n in a if n not in ("packages","environment"))
            assert all(a["packages"][n]==v for n,v in b["packages"].items())
            assert all(a["environment"][n]==b["environment"][n] for n in a["environment"] if n!="PYTHONHASHSEED")
            fairness.append(dict(esm=str(r["path"].relative_to(ROOT)),random=str(other["path"].relative_to(ROOT)),
                scientific_parameters_and_oracle="PASS",generation0="exact",runtime_differences="PYTHONHASHSEED; ESM dependencies absent from older Random environments" if a["packages"]!=b["packages"] else "PYTHONHASHSEED only"))
        if not cross or fraction!=0.5:
            ref=canonical[(task,method,1,True,0.5,seed)]
            assert all(v==ref["config"]["experiment"][n] for n,v in r["config"]["experiment"].items() if n not in ("crossover","top_fraction"))
            for field in ("runtime","oracle","mutation_operator"):assert r["config"].get(field)==ref["config"].get(field)
            assert r["populations"][0]==ref["populations"][0]
    checks,tables=validate_tables(canonical,groups)
    if output is not None:
        write_csv(output/"existing_table_checks.csv",checks)
        write_csv(output/"comparison_matching.csv",fairness)
        write_csv(output/"duplicate_reproducible_runs.csv",duplicates)
        write_csv(output/"source_version_checks.csv",source_checks)
        write_csv(output/"raw_metric_checks.csv",raw_metric_checks)
    for group in ("random13","random510"):
        rows=cast_rows(tables[(group,"final_generation_summary.csv")])
        report=(SETS[group]/"analysis/REPORT.md").read_text()
        for r in rows:
            line=f"| {r['task']} | {r['mutation_count']} | "+" | ".join(f"{r[m+'_mean']:.6f} ± {r[m+'_sd_ddof0']:.6f}" for m in METRICS)+" |"
            assert line in report
    if read_only:
        artifacts=check_final_bundle(canonical,groups)
        HASHES.clear()
        assert all(digest(ROOT/p)==h for p,h in protected.items()), "A pre-existing result changed"
        print(json.dumps({"status":"PASS",
                          "verification_scope":"saved_data_only" if args.saved_data_only else "full_audit_with_model_files",
                          "model_files_verified":not args.saved_data_only,
                          "physical_runs":len(physical),"canonical_runs":len(canonical),
                          "population_rows":sum(len(p) for r in physical for p in r["populations"]),
                          "mutation_events":sum(r["events"] for r in physical),"tables":len(checks),
                          "approved_artifacts":artifacts,"files_written":0,"model_inferences":0},indent=2))
        return
    rebuilt=rebuild(output,tables,{t:o["wt_fitness"] for t,o in oracle_configs.items()},groups)
    write_csv(output/"artifact_rebuild_checks.csv",rebuilt)
    export_results(output,canonical,groups,physical,duplicates,checks,rebuilt,source_files,protected)


if __name__=="__main__":
    main()
