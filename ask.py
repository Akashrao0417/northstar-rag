"""Ask one question from the terminal.

    python ask.py "Who has to approve a full refund?"
"""
import sys

from rag.answer import answer


def main():
    if len(sys.argv) < 2:
        print('Usage: python ask.py "your question"')
        sys.exit(1)
    result = answer(" ".join(sys.argv[1:]))
    print(result["answer"])
    print("\nRetrieved pieces (smaller distance = closer match):")
    for h in result["sources"]:
        print(f"  {h['distance']:.3f}  {h['source']} p.{h['page']}  {h['text'][:80]}...")


if __name__ == "__main__":
    main()
