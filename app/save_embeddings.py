"""Writes the embeddings of the default index and of the test questions to data/embeddings.npz.

    uv run python -m app.save_embeddings      run it after changing the chunks, the rules or the test questions
"""

import json

import numpy as np

from app.chunk import cut
from app.config import ROOT, settings
from app.embed import SAVED, embed, key, question_text
from app.ingest import load, manifest


def main() -> None:
    model = settings.embed_model
    texts = [c.search_text for info in manifest()
             for c in cut(load(info["rbi_id"])[0], settings.chunk_style, info["short"], info["applies_to"])]
    golden = (ROOT / "evals" / "golden.jsonl").read_text().splitlines()
    texts += [question_text(json.loads(row)["question"], model) for row in golden]
    texts = list(dict.fromkeys(texts))
    vectors = np.array(embed(texts, model), dtype=np.float16)  # half the size, and the scores stay the same
    np.savez_compressed(SAVED, keys=np.array([key(t, model) for t in texts]), vectors=vectors)
    print(f"{len(texts)} embeddings, {SAVED.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
