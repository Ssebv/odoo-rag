"""Minimal Ollama client: embeddings and chat generation, with no API keys."""
import os

import httpx

BASE_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "llama3.2")
EMBED_DIM = 768


def embed(texts: list[str], kind: str) -> list[list[float]]:
    """kind is 'document' or 'query': nomic-embed-text expects a task prefix."""
    prefixed = [f"search_{kind}: {t}" for t in texts]
    response = httpx.post(
        f"{BASE_URL}/api/embed", json={"model": EMBED_MODEL, "input": prefixed}, timeout=300
    )
    response.raise_for_status()
    return response.json()["embeddings"]


def chat(system: str, user: str) -> dict:
    response = httpx.post(
        f"{BASE_URL}/api/chat",
        json={
            "model": CHAT_MODEL,
            "stream": False,
            "options": {"temperature": 0, "seed": 7},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        },
        timeout=300,
    )
    response.raise_for_status()
    data = response.json()
    return {
        "text": data["message"]["content"],
        "seconds": data.get("total_duration", 0) / 1e9,
        "input_tokens": data.get("prompt_eval_count", 0),
        "output_tokens": data.get("eval_count", 0),
    }
