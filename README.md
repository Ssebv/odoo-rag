# odoo-rag

A RAG assistant over the Odoo 19 developer docs and my [Odoo 14 → 19 migration field notes](https://github.com/Ssebv/odoo-19-migration-field-notes), with an evaluation suite that measures retrieval and answers instead of assuming they work.

It runs on PostgreSQL with pgvector and local Ollama models. It needs no API keys and has no per-call cost.

```console
$ uv run python -m odoo_rag.ask "¿Cómo ejecuto solo algunos tests desde la línea de comandos?"
Para ejecutar solo algunos tests desde la línea de comandos, puedes utilizar
el comando `odoo-bin --test-tags` con los tags correspondientes.
$ odoo-bin --test-tags '/sale,-slow'

[2] developer_reference_backend_testing.rst | Testing Python code > Test selection > Invocation
[3] developer_reference_backend_testing.rst | Testing Python code > Test selection > Examples

$ uv run python -m odoo_rag.ask "What is the capital of France?"
NOT_IN_DOCS
```

A real run, shortened. The first question is in Spanish and the docs are in English. The second is out of scope, so the assistant refuses. [Project write-up →](https://ssebv.github.io/projects/odoo-rag.html)

## How it works

1. **Ingest:** 14 documents become 341 chunks that keep their section path (`Testing Python code > Test selection > Invocation`).
2. **Retrieve:** vector search (`nomic-embed-text`) and PostgreSQL keyword search are merged with reciprocal rank fusion.
3. **Translate:** Spanish questions are translated to English first, because the corpus is in English.
4. **Answer:** `llama3.2` replies only from the excerpts, cites them as `[n]`, and returns `NOT_IN_DOCS` when they do not answer the question.

## Results

Measured on 45 hand-written questions (35 in English, 10 in Spanish). A hit is a chunk from the expected file that contains the expected phrase. The numbers come from [`evals/results.json`](evals/results.json).

![Recall@5 by retrieval mode. Hybrid with translation scores 0.822 on all questions and 0.900 on Spanish questions.](docs/recall.svg)

| Mode | Recall@1 | Recall@5 | Recall@10 | MRR | Recall@5 (Spanish) |
|---|---|---:|---:|---:|---:|
| Keyword | 0.244 | 0.733 | 0.756 | 0.430 | 0.400 |
| Vector | 0.556 | 0.667 | 0.800 | 0.609 | 0.200 |
| Hybrid | 0.533 | 0.733 | 0.756 | 0.631 | 0.500 |
| **Hybrid + translation** | **0.667** | **0.822** | **0.844** | **0.744** | **0.900** |

Translating the question is what moved the result most: Spanish Recall@5 went from 0.500 to 0.900. English Recall@5 stayed at 0.800.

Answers were measured on 20 questions in scope and 8 out of scope:

| Metric | Result |
|---|---:|
| Answers containing the expected terms | 90% |
| Answers with valid citations | 80% |
| In-scope questions wrongly refused | 0 of 20 |
| Out-of-scope questions refused | 7 of 8 |
| Median time per answer (local, on a laptop) | 20.3 s |
| Tokens per answer | 1,390 |

## Known limits

- **The question set is small and I wrote it** against this same corpus, so these numbers compare modes. They do not predict performance on other questions.
- **The citation metric is structural:** it checks that an answer cites excerpts that exist, not that the excerpt supports the claim.
- **The expected-terms metric can pass a weak answer** and fail a good one worded differently.
- **`llama3.2` is a small model.** It answered "How do I stop a data file from overwriting records that users edited?" with `forcecreate` instead of `noupdate`, and it answered one out-of-scope question (the 2022 World Cup) instead of refusing. Both remain open and are listed under `failures` in the results file.

## Run it

Requires Docker, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com).

```bash
uv sync
bash scripts/fetch_corpus.sh
docker compose up -d
ollama pull nomic-embed-text && ollama pull llama3.2

uv run python -m odoo_rag.ingest
uv run python -m odoo_rag.ask "How do I select which tests run from the command line?"
```

```bash
uv run pytest -q                            # no network, database or models
uv run python evals/run_eval.py             # full evaluation, slow
uv run python evals/run_eval.py --retrieval-only
```

## Licenses

The code is under the [MIT license](LICENSE). The Odoo documentation is CC BY-SA 4.0: it is downloaded by `scripts/fetch_corpus.sh` and is not redistributed in this repo.
