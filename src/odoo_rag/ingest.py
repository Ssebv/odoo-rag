"""Load the documents in data/raw into PostgreSQL. Safe to run again: it rebuilds the table."""
from pathlib import Path

from .chunking import chunk_document
from .ollama import embed
from .retrieve import SCHEMA, connect

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
BATCH = 32


def main() -> None:
    chunks = []
    for path in sorted(RAW.iterdir()):
        chunks += chunk_document(path.name, path.read_text(encoding="utf-8"))
    with connect() as conn:
        conn.execute("DROP TABLE IF EXISTS chunks")
        conn.execute(SCHEMA)
        for start in range(0, len(chunks), BATCH):
            batch = chunks[start : start + BATCH]
            vectors = embed([f"{c.heading}\n{c.text}" for c in batch], "document")
            for chunk, vector in zip(batch, vectors):
                conn.execute(
                    "INSERT INTO chunks (source, heading, text, embedding) VALUES (%s, %s, %s, %s::vector)",
                    (chunk.source, chunk.heading, chunk.text, str(vector)),
                )
    print(f"{len(chunks)} chunks from {len(list(RAW.iterdir()))} documents")


if __name__ == "__main__":
    main()
