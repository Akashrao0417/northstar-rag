"""Step 7 — Ask the LLM: send the question plus the retrieved pieces to Claude,
and tell it to answer only from them.

This is the part that cuts hallucinations: the model isn't asked "what do you know
about refunds?", it's asked "here are 4 excerpts — what do THEY say about refunds?"
"""
import os

from anthropic import Anthropic
from dotenv import load_dotenv

from rag.search import TOP_K, search

load_dotenv()  # reads ANTHROPIC_API_KEY (and optional CLAUDE_MODEL) from .env

# Haiku is the cheapest Claude model and is plenty for short answers from short excerpts.
MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")
IDK = "I don't know based on these documents."

SYSTEM_PROMPT = f"""You answer questions for NorthStar Logistics dispatchers using ONLY the document excerpts provided.
Rules:
- Use only facts stated in the excerpts. Do not use outside knowledge or guess numbers.
- After each fact, cite the excerpt it came from using its label, like [SOP-RF_refund.pdf p.1].
- If the excerpts do not contain the answer, reply with exactly: {IDK}
- Keep it short: 1-4 sentences."""


def build_prompt(question, hits):
    excerpts = "\n\n".join(f"[{h['source']} p.{h['page']}]\n{h['text']}" for h in hits)
    return f"Excerpts:\n{excerpts}\n\nQuestion: {question}"


def answer(question, k=TOP_K, collection=None, client=None):
    """Returns {"answer": str, "sources": [the pieces that were sent to the model]}."""
    hits = search(question, k=k, collection=collection)
    client = client or Anthropic()  # picks up ANTHROPIC_API_KEY automatically
    response = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_prompt(question, hits)}],
    )
    text = "".join(block.text for block in response.content if block.type == "text").strip()
    return {"answer": text, "sources": hits}
