from pathlib import Path
import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parents[1]
INDEX_PATH = BASE_DIR / "model" / "schemes.faiss"
META_PATH = BASE_DIR / "model" / "schemes_meta.json"

meta = json.loads(META_PATH.read_text(encoding="utf-8"))
chunks = meta["chunks"]
model = SentenceTransformer(meta["model_name"])
index = faiss.read_index(str(INDEX_PATH))

def retrieve(query, top_k=10):
    query_vec = model.encode([query], convert_to_numpy=True, normalize_embeddings=True).astype(np.float32)
    scores, indices = index.search(query_vec, top_k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue
        results.append({
            "score": float(score),
            "text": chunks[idx]
        })

    return results