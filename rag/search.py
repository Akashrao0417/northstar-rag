"""Step 6 — Search: embed the question and pull the closest pieces.

ChromaDB embeds the question with the same model used for the documents, then
returns the k pieces whose vectors are nearest. `distance` is cosine distance:
smaller = closer in meaning (0 would be identical).
"""
from rag.store import get_collection

TOP_K = 4


def search(question, k=TOP_K, collection=None):
    collection = collection or get_collection()
    result = collection.query(query_texts=[question], n_results=k)
    hits = []
    # Chroma returns one list per question; we asked one question, so take [0].
    for text, meta, distance in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        hits.append({
            "text": text,
            "source": meta["source"],
            "page": meta["page"],
            "distance": round(distance, 3),
        })
    return hits
