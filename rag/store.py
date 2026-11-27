"""Steps 4 and 5 — Embed and Store.

Embed: an embedding model turns each piece of text into a list of numbers (a vector)
that captures its meaning. Texts that mean similar things get similar numbers, even
if they use different words ("money back" ends up close to "refund").

Store: ChromaDB saves those vectors in a folder on your Mac (chroma_db/) and can
quickly find the ones closest to a new vector.

The embedding model here is ChromaDB's default, all-MiniLM-L6-v2. It's free, runs on
your laptop, and downloads once (~80 MB) the first time you run ingest.py.
"""
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "chroma_db"
COLLECTION = "northstar_sops"


def get_embedder():
    return embedding_functions.DefaultEmbeddingFunction()


def _client(path):
    return chromadb.PersistentClient(path=str(path))


def build_index(chunks, path=DB_PATH, embedder=None):
    """Embed every chunk and save it. Starts fresh each time so re-running doesn't duplicate."""
    client = _client(path)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass  # nothing to delete on the first run
    collection = client.create_collection(
        name=COLLECTION,
        embedding_function=embedder or get_embedder(),
        metadata={"hnsw:space": "cosine"},  # compare vectors by angle: 0 = same meaning, 2 = opposite
    )
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],  # Chroma calls the embedder on these for us
        metadatas=[{"source": c["source"], "page": c["page"]} for c in chunks],
    )
    return collection


def get_collection(path=DB_PATH, embedder=None):
    """Open the saved index. Raises if ingest.py hasn't been run yet."""
    client = _client(path)
    try:
        return client.get_collection(name=COLLECTION, embedding_function=embedder or get_embedder())
    except Exception as e:
        raise RuntimeError("No index found. Run `python ingest.py` first.") from e
