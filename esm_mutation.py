"""Separate CPU ESM top-1 mutation operator; no GA integration or execution.

Call reproducibility.set_seed(seed) before constructing the model for a run.
Replacements use the evolving sequence, in random.sample's original order.
"""

import json
import random
from pathlib import Path

import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer

from ga import AMINO_ACIDS
from reproducibility import ROOT, sha256


MODEL_ID = "facebook/esm2_t30_150M_UR50D"
MODEL_REVISION = "a695f6045e2e32885fa60af20c13cb35398ce30c"
DEFAULT_CHECKPOINT = ROOT / "esm_validation/esm2_150m_20260908/checkpoint.json"


def select_replacement(logits, original, amino_acid_ids):
    """Highest eligible logit; exact ties follow ga.AMINO_ACIDS order."""
    allowed = [(aa, token) for aa, token in zip(AMINO_ACIDS, amino_acid_ids, strict=True)
               if aa != original]
    scores = logits[[token for _, token in allowed]]
    if not torch.isfinite(logits).all():
        raise ValueError("ESM returned a non-finite logit")
    best = int(scores.argmax())
    replacement, token = allowed[best]
    return replacement, {
        "esm_top_prediction": replacement,
        "score_logit": float(logits[token]),
        "replacement_probability": float(scores.softmax(dim=-1)[best]),
        "full_vocabulary_probability": float(logits.softmax(dim=-1)[token]),
        "eligible_logits": {aa: float(scores[i]) for i, (aa, _) in enumerate(allowed)},
        "final_replacement": replacement,
    }


class ESMGuidedMutator:
    """Load the validated checkpoint once; mutate with the existing seed interface.

    mutate() returns a sequence like ga.mutate(). Pass a list as events to retain
    an ordered audit record for each replacement. No downloads are performed.
    """

    def __init__(self, checkpoint=DEFAULT_CHECKPOINT):
        if not torch.are_deterministic_algorithms_enabled():
            raise RuntimeError("Call reproducibility.set_seed(seed) before model construction")
        self.checkpoint = json.loads(Path(checkpoint).read_text())
        if (self.checkpoint["model_id"], self.checkpoint["revision"]) != (MODEL_ID, MODEL_REVISION):
            raise ValueError("Expected the pinned, validated ESM-2 150M checkpoint")
        snapshot = ROOT / self.checkpoint["snapshot_path"]
        required = {"config.json", "model.safetensors", "vocab.txt",
                    "special_tokens_map.json", "tokenizer_config.json"}
        if not required.issubset(self.checkpoint["files"]):
            raise ValueError("Checkpoint manifest is incomplete")
        for name, metadata in self.checkpoint["files"].items():
            if sha256(snapshot / name) != metadata["sha256"]:
                raise ValueError(f"Checkpoint hash mismatch: {name}")
        self.tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
        # Model construction must not consume the caller's Torch CPU RNG stream.
        with torch.random.fork_rng(devices=[]):
            self.model, loading = AutoModelForMaskedLM.from_pretrained(
                snapshot, local_files_only=True, dtype=torch.float32,
                attn_implementation="eager", output_loading_info=True,
            )
        if any(loading.get(key) for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
            raise RuntimeError(f"Checkpoint did not load exactly: {loading}")
        self.model.to("cpu").eval()
        self.amino_acid_ids = self.tokenizer.convert_tokens_to_ids(list(AMINO_ACIDS))
        if len(set(self.amino_acid_ids)) != 20 or self.tokenizer.unk_token_id in self.amino_acid_ids:
            raise ValueError("Tokenizer does not map canonical amino acids uniquely")

    def mutate(self, sequence, mutation_count=1, seed=None, *, events=None):
        """Sample distinct positions exactly like ga.mutate; replace sequentially.

        A local random.Random(seed), or global random when seed=None, selects
        positions. ESM replacement consumes no random draws and never reseeds.
        Probabilities are over 19 allowed replacements; raw vocabulary scores
        are logged separately. Positions are logged in both index conventions.
        """
        if not isinstance(sequence, str) or not sequence or any(aa not in AMINO_ACIDS for aa in sequence):
            raise ValueError("Expected a nonempty canonical amino-acid sequence")
        rng = random if seed is None else random.Random(seed)
        residues = list(sequence)
        positions = rng.sample(range(len(residues)), mutation_count)
        self.model.eval()
        with torch.inference_mode():
            for step, position in enumerate(positions, 1):
                context = "".join(residues)
                original = residues[position]
                inputs = self.tokenizer(context, return_tensors="pt")
                expected = self.tokenizer.convert_tokens_to_ids(residues)
                if inputs["input_ids"][0, 1:-1].tolist() != expected:
                    raise ValueError("Unexpected residue-to-token alignment")
                inputs["input_ids"][0, position + 1] = self.tokenizer.mask_token_id
                logits = self.model(**inputs).logits[0, position + 1]
                replacement, prediction = select_replacement(logits, original, self.amino_acid_ids)
                residues[position] = replacement
                if events is not None:
                    events.append({"step": step, "position_0based": position,
                                   "position_1based": position + 1,
                                   "original_residue": original,
                                   "context_before": context, **prediction})
        return "".join(residues)
