# odoo-rag

RAG sobre la documentación de Odoo 19 y notas de migración, con PostgreSQL + pgvector y modelos locales en Ollama.

- Instalar: `uv sync`, `bash scripts/fetch_corpus.sh`, `docker compose up -d`, `ollama pull nomic-embed-text`, `ollama pull llama3.2`.
- Indexar: `uv run python -m odoo_rag.ingest`. Preguntar: `uv run python -m odoo_rag.ask "pregunta"`.
- Probar: `uv run pytest -q` (sin red, base ni modelos). Evaluar: `uv run python evals/run_eval.py` (`--retrieval-only` es rápido).
- No tocar: `data/raw` no va al repo (licencia CC BY-SA de Odoo). Si cambia el código de búsqueda o de respuesta, volver a correr
  la evaluación, actualizar la tabla del README y regenerar el gráfico (`python3 scripts/make_chart.py`): las cifras publicadas
  deben salir de `evals/results.json`.
- El repo no despliega solo.
