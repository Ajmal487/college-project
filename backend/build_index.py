from pathlib import Path
import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parents[1]
CHUNKS_PATH = BASE_DIR / "model" / "schemes_chunks.json"
INDEX_PATH = BASE_DIR / "model" / "schemes.faiss"
META_PATH = BASE_DIR / "model" / "schemes_meta.json"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def main():
    chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))

    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True).astype(np.float32)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    faiss.write_index(index, str(INDEX_PATH))
    META_PATH.write_text(
        json.dumps({"model_name": MODEL_NAME, "chunks": chunks}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("FAISS index created successfully ✅")

if __name__ == "__main__":
    main()