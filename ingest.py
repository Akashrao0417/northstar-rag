"""Run steps 2-5 in one go: load the PDFs, chunk them, embed them, store them.

    python ingest.py              # uses the PDFs in docs/
    python ingest.py path/to/pdfs # or any folder of PDFs you like

Re-run it whenever you add or change documents.
"""
import sys
from pathlib import Path

from rag.chunk import chunk_pages
from rag.load import load_pdfs
from rag.store import DB_PATH, build_index

DOCS = Path(__file__).resolve().parent / "docs"


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS
    pages = load_pdfs(folder)
    print(f"Loaded {len(pages)} pages from {len({p['source'] for p in pages})} PDFs in {folder}")

    chunks = chunk_pages(pages)
    print(f"Cut them into {len(chunks)} chunks (~500 characters each)")

    print("Embedding and storing (first run downloads the embedding model, ~80 MB)...")
    collection = build_index(chunks)
    print(f"Done: {collection.count()} chunks saved to {DB_PATH}")


if __name__ == "__main__":
    main()
