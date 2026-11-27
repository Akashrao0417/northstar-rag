"""Step 9 — Test: ask real questions and check the answers against the documents.

    python eval/run_eval.py                  # full check (calls Claude, costs a fraction of a cent)
    python eval/run_eval.py --retrieval-only # free: only checks that search finds the right PDF

For each question in eval/questions.json it checks two things:
  1. Retrieval: did search pull a piece from the PDF that actually holds the answer?
  2. Answer:    does the answer contain the key fact from that PDF?
                For the trick questions (expected_source = null), the right answer is
                "I don't know" — the model must not make something up.
Every "must_include" entry has to appear; "a|b" means either a or b is fine.
Results are saved to eval/results.json so you can compare runs after changing things.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # so `import rag` works when run as a script

from rag.answer import IDK, answer  # noqa: E402
from rag.search import search  # noqa: E402


def contains_all(text, must_include):
    text = text.lower()
    return all(any(option.lower() in text for option in item.split("|")) for item in must_include)


def main():
    retrieval_only = "--retrieval-only" in sys.argv
    questions = json.loads((ROOT / "eval" / "questions.json").read_text())
    rows, retrieval_ok, answer_ok = [], 0, 0

    for q in questions:
        expected = q["expected_source"]
        if retrieval_only:
            hits, text = search(q["question"]), ""
        else:
            result = answer(q["question"])
            hits, text = result["sources"], result["answer"]

        found = [h["source"] for h in hits]
        r_pass = expected is None or expected in found
        if expected is None:
            a_pass = text.startswith(IDK)
        else:
            a_pass = contains_all(text, q["must_include"]) and not text.startswith(IDK)
        retrieval_ok += r_pass
        answer_ok += a_pass

        mark = "PASS" if (r_pass and (retrieval_only or a_pass)) else "FAIL"
        print(f"[{mark}] {q['question']}")
        retrieved = ", ".join("{} ({:.2f})".format(h["source"], h["distance"]) for h in hits)
        print(f"       retrieved: {retrieved}")
        if not retrieval_only:
            print(f"       answer:    {text}")
        rows.append({**q, "retrieved": found, "answer": text, "retrieval_pass": r_pass, "answer_pass": a_pass})

    n = len(questions)
    print(f"\nRetrieval: {retrieval_ok}/{n} found the right PDF")
    if not retrieval_only:
        print(f"Answers:   {answer_ok}/{n} correct (including saying 'I don't know' to the trick questions)")
        (ROOT / "eval" / "results.json").write_text(json.dumps(rows, indent=2))
        print("Saved details to eval/results.json")


if __name__ == "__main__":
    main()
