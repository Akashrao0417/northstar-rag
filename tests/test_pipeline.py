"""Tests that run offline: no model download, no API key, no credits spent.

A tiny fake embedder (word counts hashed into 256 numbers) stands in for the real
model, so we can check the plumbing: load -> chunk -> store -> search -> prompt.
"""
import hashlib
import math
import re
from pathlib import Path
from types import SimpleNamespace

from chromadb import Documents, EmbeddingFunction, Embeddings

from rag.answer import build_prompt, answer
from rag.chunk import chunk_pages, chunk_text
from rag.load import load_pdfs
from rag.store import build_index

DOCS = Path(__file__).resolve().parents[1] / "docs"


class FakeEmbedder(EmbeddingFunction):
    def __init__(self):
        pass

    def __call__(self, input: Documents) -> Embeddings:
        vectors = []
        for text in input:
            v = [0.0] * 256
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                v[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            vectors.append([x / norm for x in v])
        return vectors

    @staticmethod
    def name():
        return "fake-hash"

    def get_config(self):
        return {}

    @staticmethod
    def build_from_config(config):
        return FakeEmbedder()


def test_load_reads_all_five_sops():
    pages = load_pdfs(DOCS)
    assert {p["source"] for p in pages} == {
        "SOP-CU_customer_update.pdf", "SOP-LD_late_delivery.pdf", "SOP-RA_reassignment.pdf",
        "SOP-RF_refund.pdf", "SOP-SC_safety_check.pdf",
    }
    assert all(p["text"].strip() for p in pages)


def test_chunks_are_small_overlap_and_never_split_words():
    text = " ".join(f"word{i}" for i in range(400))  # ~3,000 characters
    chunks = chunk_text(text, size=500, overlap=100)
    assert len(chunks) > 5
    assert all(len(c) <= 500 for c in chunks)
    words = set(text.split())
    assert all(set(c.split()) <= words for c in chunks)  # no half-words
    assert chunks[0].split()[-1] in chunks[1]            # neighbours overlap
    assert chunks[-1].endswith("word399")                # nothing lost at the end


def test_chunk_ids_are_unique():
    chunks = chunk_pages(load_pdfs(DOCS))
    assert len({c["id"] for c in chunks}) == len(chunks)


def test_search_finds_the_right_sop(tmp_path):
    from rag.search import search

    collection = build_index(chunk_pages(load_pdfs(DOCS)), path=tmp_path, embedder=FakeEmbedder())
    hits = search("full refund manager approval credit", k=4, collection=collection)
    assert hits[0]["source"] == "SOP-RF_refund.pdf"
    assert {"text", "source", "page", "distance"} <= hits[0].keys()


def test_answer_sends_question_and_excerpts_to_the_model(tmp_path):
    collection = build_index(chunk_pages(load_pdfs(DOCS)), path=tmp_path, embedder=FakeEmbedder())
    sent = {}

    class FakeClient:
        class messages:
            @staticmethod
            def create(**kwargs):
                sent.update(kwargs)
                return SimpleNamespace(content=[SimpleNamespace(type="text", text="A manager. [SOP-RF_refund.pdf p.1]")])

    result = answer("Who approves a full refund?", collection=collection, client=FakeClient())
    assert result["answer"].startswith("A manager")
    prompt = sent["messages"][0]["content"]
    assert "Who approves a full refund?" in prompt
    assert "[SOP-RF_refund.pdf p.1]" in prompt
    assert "ONLY" in sent["system"]


def test_prompt_labels_every_excerpt():
    hits = [{"text": "abc", "source": "a.pdf", "page": 2, "distance": 0.1}]
    assert "[a.pdf p.2]\nabc" in build_prompt("q?", hits)
