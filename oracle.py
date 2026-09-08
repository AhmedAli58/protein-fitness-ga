from pathlib import Path

import numpy as np
import torch
import tape


ROOT = Path(__file__).resolve().parent
ORACLES_PATH = ROOT / "objectives" / "oracles"


class TapeOracle:
    def __init__(self, task):
        task_path = ORACLES_PATH / task

        self.model, self.loading_info = tape.ProteinBertForValuePrediction.from_pretrained(
            str(task_path), output_loading_info=True,
        )
        if self.loading_info["missing_keys"] or self.loading_info["error_msgs"]:
            raise RuntimeError(f"Incomplete oracle checkpoint: {self.loading_info}")

        self.tokenizer = tape.TAPETokenizer(vocab="iupac")

        self.device = "cpu"
        self.model.to(self.device)
        self.model.eval()

    @torch.no_grad()
    def score(self, sequences, batch_size=32):
        self.model.eval()
        scores = []

        for start in range(0, len(sequences), batch_size):
            batch = sequences[start:start + batch_size]

            encoded = np.stack([
                self.tokenizer.encode(sequence)
                for sequence in batch
            ])

            encoded = torch.tensor(
                encoded,
                dtype=torch.long
            ).to(self.device)

            batch_scores = (
                self.model(encoded)[0]
                .detach()
                .cpu()
                .numpy()
                .reshape(-1)
            )

            scores.extend(batch_scores.tolist())

        return scores
