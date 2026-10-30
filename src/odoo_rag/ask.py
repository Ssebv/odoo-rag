"""Ask a question from the command line: uv run python -m odoo_rag.ask "your question"."""
import sys

from .answer import answer
from .retrieve import connect, search


def main() -> None:
    question = " ".join(sys.argv[1:])
    if not question:
        sys.exit('usage: python -m odoo_rag.ask "your question"')
    with connect() as conn:
        hits = search(conn, question)
    result = answer(question, hits)
    print(result["text"], "\n")
    for n, hit in enumerate(hits, start=1):
        print(f"[{n}] {hit.source} | {hit.heading}")


if __name__ == "__main__":
    main()
