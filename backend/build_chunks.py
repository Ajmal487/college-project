from pathlib import Path
from docx import Document
import json

BASE_DIR = Path(__file__).resolve().parents[1]
DOCX_PATH = BASE_DIR / "dataset" / "TN_Final_RAG_Dataset_Corrected.docx"
OUT_PATH = BASE_DIR / "model" / "schemes_chunks.json"

def main():
    print("Reading dataset from:", DOCX_PATH)

    if not DOCX_PATH.exists():
        print("Dataset file not found ❌")
        return

    doc = Document(str(DOCX_PATH))
    text = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())

    parts = text.split("Scheme Name:")
    chunks = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        chunks.append("Scheme Name: " + part)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Chunks created successfully ✅ Total: {len(chunks)}")

if __name__ == "__main__":
    main()