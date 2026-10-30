import json
from pathlib import Path

import pytest

from odoo_rag.answer import cited_numbers, is_refusal
from odoo_rag.chunking import chunk_document
from odoo_rag.metrics import mrr, normalize, rank_of_hit, recall_at
from odoo_rag.retrieve import SPANISH, Hit, rrf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def test_rst_headings_build_a_path():
    text = "Title\n=====\n\nIntro.\n\nSection\n-------\n\nBody.\n\nOther\n=====\n\nMore.\n"
    chunks = chunk_document("a.rst", text)
    assert [(c.heading, c.text) for c in chunks] == [
        ("Title", "Intro."),
        ("Title > Section", "Body."),
        ("Other", "More."),
    ]


def test_rst_overline_is_not_body_text():
    chunks = chunk_document("a.rst", "=====\nTitle\n=====\n\nBody.\n")
    assert [(c.heading, c.text) for c in chunks] == [("Title", "Body.")]


def test_markdown_ignores_hashes_inside_code():
    text = "# One\n\n```bash\n# a comment\n```\n\n## Two\n\nBody.\n"
    chunks = chunk_document("a.md", text)
    assert chunks[0].heading == "One" and "# a comment" in chunks[0].text
    assert chunks[1].heading == "One > Two"


def test_long_paragraph_is_cut_with_overlap_and_loses_nothing():
    text = "# T\n\n" + "".join(f"{i:04d}" for i in range(1000))
    chunks = chunk_document("a.md", text, max_chars=500, overlap=50)
    assert all(len(c.text) <= 500 for c in chunks)
    assert chunks[1].text.startswith(chunks[0].text[-50:])
    assert "0999" in chunks[-1].text


def test_rrf_rewards_agreement_between_rankings():
    assert rrf([[1, 2, 3], [4, 2, 5]])[0] == 2
    assert rrf([[1, 2], [2, 1]]) == [1, 2]  # tie resolved by id, so results are stable
    assert rrf([[5], []]) == [5]


def test_only_spanish_questions_are_translated():
    assert SPANISH.search("¿Cómo programo un método?")
    assert SPANISH.search("que campo muestra el numero")
    assert not SPANISH.search("How do I declare a constraint?")


def test_citations_and_refusal_parsing():
    assert cited_numbers("A [2], B [1] and again [2].") == [1, 2]
    assert is_refusal("NOT_IN_DOCS")
    assert not is_refusal("It is in [1].")


def test_hit_requires_source_and_phrase():
    hits = [Hit(1, "a.rst", "H", "other"), Hit(2, "b.rst", "H", "The  Phrase\nhere"), Hit(3, "a.rst", "H", "the phrase")]
    assert rank_of_hit(hits, "a.rst", "the phrase") == 3
    assert rank_of_hit(hits, "b.rst", "phrase here") == 2
    assert rank_of_hit(hits, "c.rst", "the phrase") is None


def test_metrics():
    ranks = [1, 2, None, 5]
    assert recall_at(ranks, 1) == 0.25
    assert recall_at(ranks, 5) == 0.75
    assert mrr(ranks) == pytest.approx((1 + 0.5 + 0.2) / 4)
    assert normalize(" A\n b ") == "a b"


@pytest.mark.skipif(not RAW.exists(), reason="corpus not downloaded")
def test_every_golden_phrase_exists_in_its_source():
    """A wrong phrase would count as a retrieval failure forever, so the set itself is checked."""
    for line in (ROOT / "evals" / "golden.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        chunks = chunk_document(item["source"], (RAW / item["source"]).read_text(encoding="utf-8"))
        wanted = normalize(item["phrase"])
        assert any(wanted in normalize(f"{c.heading} {c.text}") for c in chunks), item["q"]
