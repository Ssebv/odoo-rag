"""Vector, keyword and hybrid retrieval over PostgreSQL with pgvector."""
import os
import re
from dataclasses import dataclass

import psycopg

from .ollama import EMBED_DIM, chat, embed

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://rag:rag@127.0.0.1:5544/rag")
RRF_K = 60
CANDIDATES = 30
SPANISH = re.compile(r"[¿áéíóúñ]|\b(cómo|qué|por|para|una|los|las|del|que)\b", re.IGNORECASE)

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
  id        bigserial PRIMARY KEY,
  source    text NOT NULL,
  heading   text NOT NULL,
  text      text NOT NULL,
  embedding vector({EMBED_DIM}) NOT NULL,
  tsv       tsvector GENERATED ALWAYS AS (to_tsvector('english', heading || ' ' || text)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv);
"""


@dataclass(frozen=True)
class Hit:
    id: int
    source: str
    heading: str
    text: str


def connect() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL)


def rrf(rankings: list[list[int]], k: int = RRF_K) -> list[int]:
    """Reciprocal Rank Fusion: merges rankings without having to compare their scores."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))


def _vector_ids(conn: psycopg.Connection, question: str, limit: int) -> list[int]:
    vector = str(embed([question], "query")[0])
    rows = conn.execute(
        "SELECT id FROM chunks ORDER BY embedding <=> %s::vector LIMIT %s", (vector, limit)
    ).fetchall()
    return [row[0] for row in rows]


def _keyword_ids(conn: psycopg.Connection, question: str, limit: int) -> list[int]:
    # plainto_tsquery requires every term; a natural question needs any of them to match.
    query = "replace(plainto_tsquery('english', %s)::text, '&', '|')"
    rows = conn.execute(
        f"""
        SELECT id FROM chunks
        WHERE {query} <> '' AND tsv @@ ({query})::tsquery
        ORDER BY ts_rank_cd(tsv, ({query})::tsquery) DESC, id
        LIMIT %s
        """,
        (question, question, question, limit),
    ).fetchall()
    return [row[0] for row in rows]


def _load(conn: psycopg.Connection, ids: list[int]) -> list[Hit]:
    rows = conn.execute(
        "SELECT id, source, heading, text FROM chunks WHERE id = ANY(%s)", (ids,)
    ).fetchall()
    by_id = {row[0]: Hit(*row) for row in rows}
    return [by_id[i] for i in ids]


def to_english(question: str) -> str:
    """The corpus is in English, so a Spanish question is translated before searching."""
    if not SPANISH.search(question):
        return question
    system = (
        "You are a translator. You never answer questions, you only translate them from Spanish to English. "
        "Keep code identifiers unchanged and reply with the English question only.\n"
        "Spanish: ¿Cómo creo un módulo nuevo?\nEnglish: How do I create a new module?"
    )
    translated = chat(system, f"Spanish: {question}\nEnglish:")["text"].strip().splitlines()
    return translated[0].strip() if translated and translated[0].strip() else question


def search(conn: psycopg.Connection, question: str, mode: str = "hybrid_translated", k: int = 5) -> list[Hit]:
    if mode == "hybrid_translated":
        return search(conn, to_english(question), "hybrid", k)
    if mode == "vector":
        ids = _vector_ids(conn, question, k)
    elif mode == "keyword":
        ids = _keyword_ids(conn, question, k)
    elif mode == "hybrid":
        ids = rrf([_vector_ids(conn, question, CANDIDATES), _keyword_ids(conn, question, CANDIDATES)])[:k]
    else:
        raise ValueError(f"unknown mode: {mode}")
    return _load(conn, ids)
