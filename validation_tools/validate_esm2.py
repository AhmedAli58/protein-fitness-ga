"""Fixed masked-residue inference validation only; never runs the GA."""

import argparse
import csv
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

POSITIONS = {"Pab1": [10, 40, 65], "AMIE": [30, 170, 300]}
AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"


def write_json(path, data):
    with path.open("x") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def worker(args):
    import torch
    from transformers import AutoModelForMaskedLM, AutoTokenizer
    from reproducibility import runtime_configuration, set_seed, sha256
    from experiments.run_mutation3 import WILD_TYPES

    set_seed(1)
    if args.worker == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS unavailable; no CPU fallback is permitted")
    manifest = json.loads(args.checkpoint.read_text())
    snapshot = ROOT / manifest["snapshot_path"]
    for name, metadata in manifest["files"].items():
        if sha256(snapshot / name) != metadata["sha256"]:
            raise RuntimeError(f"Checkpoint hash mismatch: {name}")
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
    model, loading = AutoModelForMaskedLM.from_pretrained(
        snapshot, local_files_only=True, dtype=torch.float32,
        attn_implementation="eager", output_loading_info=True,
    )
    if any(loading.get(key) for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
        raise RuntimeError(f"Checkpoint did not load exactly: {loading}")
    model.to(args.worker).eval()
    assert not any(module.training for module in model.modules())
    assert all(p.dtype == torch.float32 for p in model.parameters())
    aa_ids = tokenizer.convert_tokens_to_ids(list(AMINO_ACIDS))
    assert len(set(aa_ids)) == 20 and tokenizer.unk_token_id not in aa_ids
    cases = []
    for protein, positions in POSITIONS.items():
        sequence = WILD_TYPES[protein]
        for position in positions:
            encoded = tokenizer(sequence, return_tensors="pt")
            expected = tokenizer.convert_tokens_to_ids(list(sequence))
            assert encoded["input_ids"][0, 1:-1].tolist() == expected
            assert encoded["input_ids"].shape[1] == len(sequence) + 2
            original = sequence[position - 1]
            encoded["input_ids"][0, position] = tokenizer.mask_token_id
            assert int((encoded["input_ids"] == tokenizer.mask_token_id).sum()) == 1
            cases.append((protein, position, original,
                          {k: v.to(args.worker) for k, v in encoded.items()}))

    def synchronize():
        if args.worker == "mps":
            torch.mps.synchronize()

    timings = {protein: [] for protein in POSITIONS}
    records = []
    warmed = set()
    with torch.inference_mode():
        for protein, position, original, inputs in cases:
            if protein not in warmed:
                model(**inputs)
                synchronize()
                warmed.add(protein)
            samples = []
            logits = None
            for _ in range(3):
                synchronize()
                started = time.perf_counter()
                output = model(**inputs).logits
                synchronize()
                samples.append(time.perf_counter() - started)
                current = output[0, position].cpu().clone()
                if logits is not None and not torch.equal(logits, current):
                    raise RuntimeError(f"Within-process logits differ: {protein}:{position}")
                logits = current
            # Identical CPU float32 postprocessing for both inference devices.
            raw_probs = logits.softmax(dim=-1)
            allowed = [(aa, idx) for aa, idx in zip(AMINO_ACIDS, aa_ids) if aa != original]
            conditional = logits[[idx for _, idx in allowed]].softmax(dim=-1)
            ranked = sorted(range(19), key=lambda i: (-float(conditional[i]), allowed[i][0]))
            top3 = [{"amino_acid": allowed[i][0],
                     "replacement_probability": float(conditional[i]),
                     "full_vocabulary_probability": float(raw_probs[allowed[i][1]])}
                    for i in ranked[:3]]
            records.append({"protein": protein, "position_1based": position,
                            "original": original, "top3": top3,
                            "masked_logits_full_vocabulary": logits.tolist(),
                            "replacement_probabilities": {
                                aa: float(conditional[i]) for i, (aa, _) in enumerate(allowed)},
                            "forward_seconds": samples,
                            "within_process_exact": True})
            timings[protein].extend(samples)
            print(f"{args.worker} {protein}:{position} {original} -> {top3}", flush=True)
    write_json(args.output, {
        "device": args.worker, "seed": 1, "dtype": "float32", "batch_size": 1,
        "attention": "eager", "eval_mode": True, "inference_mode": True,
        "checkpoint": manifest, "model_config": model.config.to_dict(),
        "model_parameter_count": sum(p.numel() for p in model.parameters()),
        "wild_types": WILD_TYPES, "positions_1based": POSITIONS,
        "probability_definition": "Softmax over the 19 canonical amino acids excluding the original; raw 33-token softmax probabilities also saved. Both computed on CPU in float32.",
        "timing_definition": "Forward only, batch 1, synchronized, 1 warmup per protein length, 3 trials per position; excludes loading, tokenization and CPU postprocessing.",
        "median_forward_seconds": {p: statistics.median(t) for p, t in timings.items()},
        "runtime": runtime_configuration(), "script_sha256": sha256(Path(__file__)),
        "command": [sys.executable, *sys.argv], "records": records,
    })


def compare(directory):
    runs = {f"{device}_{i}": json.loads((directory / f"{device}_{i}.json").read_text())
            for device in ("cpu", "mps") for i in (1, 2)}
    comparisons = {}
    for left, right in (("cpu_1", "cpu_2"), ("mps_1", "mps_2"), ("cpu_1", "mps_1")):
        cases = []
        for a, b in zip(runs[left]["records"], runs[right]["records"], strict=True):
            assert (a["protein"], a["position_1based"], a["original"]) == (b["protein"], b["position_1based"], b["original"])
            cases.append({"protein": a["protein"], "position_1based": a["position_1based"],
                          "logits_exact": a["masked_logits_full_vocabulary"] == b["masked_logits_full_vocabulary"],
                          "probabilities_exact": a["replacement_probabilities"] == b["replacement_probabilities"],
                          "top3_ranking_equal": [t["amino_acid"] for t in a["top3"]] == [t["amino_acid"] for t in b["top3"]],
                          "max_abs_logit_difference": max(abs(x-y) for x, y in zip(a["masked_logits_full_vocabulary"], b["masked_logits_full_vocabulary"], strict=True)),
                          "max_abs_replacement_probability_difference": max(abs(v-b["replacement_probabilities"][k]) for k, v in a["replacement_probabilities"].items())})
        comparisons[f"{left}_vs_{right}"] = cases
    timings = {}
    for protein in POSITIONS:
        medians = {d: statistics.median(t for i in (1, 2) for r in runs[f"{d}_{i}"]["records"] if r["protein"] == protein for t in r["forward_seconds"])
                   for d in ("cpu", "mps")}
        timings[protein] = {"cpu_median_seconds": medians["cpu"], "mps_median_seconds": medians["mps"], "cpu_over_mps_speed_ratio": medians["cpu"] / medians["mps"]}
    write_json(directory / "comparison.json", {"comparisons": comparisons, "timings": timings})
    with (directory / "predictions.csv").open("x", newline="") as handle:
        fields = ["device", "repeat", "protein", "position_1based", "original", "rank", "amino_acid", "replacement_probability", "full_vocabulary_probability"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for key, run in runs.items():
            for record in run["records"]:
                for rank, top in enumerate(record["top3"], 1):
                    writer.writerow(dict(device=run["device"], repeat=key[-1], protein=record["protein"], position_1based=record["position_1based"], original=record["original"], rank=rank, **top))
    print(json.dumps({"comparisons": comparisons, "timings": timings}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--worker", choices=["cpu", "mps"])
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return
    args.output.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "PYTHONHASHSEED": "1", "HF_HUB_OFFLINE": "1",
           "HF_HUB_DISABLE_TELEMETRY": "1", "PYTORCH_ENABLE_MPS_FALLBACK": "0",
           "HF_HOME": str(ROOT / ".cache/huggingface")}
    for device in ("cpu", "mps"):
        for repeat in (1, 2):
            command = [sys.executable, "-B", str(Path(__file__).resolve()),
                       "--checkpoint", str(args.checkpoint.resolve()), "--worker", device,
                       "--output", str((args.output / f"{device}_{repeat}.json").resolve())]
            with (args.output / f"{device}_{repeat}.txt").open("x") as log:
                subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            print(f"Completed {device} repeat {repeat}", flush=True)
    compare(args.output)


if __name__ == "__main__":
    main()
