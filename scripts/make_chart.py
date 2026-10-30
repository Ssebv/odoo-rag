#!/usr/bin/env python3
"""Draws docs/recall.svg from evals/results.json, so the chart cannot drift from the measured numbers."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODES = [("Keyword", "keyword"), ("Vector", "vector"), ("Hybrid", "hybrid"), ("Hybrid + translation", "hybrid_translated")]
PANELS = [("All 45 questions", "recall@5"), ("The 10 Spanish questions", "recall@5_es")]
WIDTH, LABEL, BAR, ROW = 760, 170, 500, 30


def panel(title, key, retrieval, top):
    parts = [f'<text class="head" x="24" y="{top}">{title}</text>']
    for i, (label, mode) in enumerate(MODES):
        value = retrieval[mode][key]
        y = top + 14 + i * ROW
        best = mode == "hybrid_translated"
        parts += [
            f'<text class="{"ink" if best else "muted"}" x="24" y="{y + 14}">{label}</text>',
            f'<rect class="track" x="{LABEL + 24}" y="{y + 3}" width="{BAR}" height="14" rx="4"/>',
            f'<rect class="{"accent" if best else "bar"}" x="{LABEL + 24}" y="{y + 3}" width="{value * BAR:.1f}" height="14" rx="4">'
            f"<title>{label}: {value:.3f}</title></rect>",
            f'<text class="{"ink" if best else "muted"}" x="{LABEL + BAR + 34}" y="{y + 15}">{value:.3f}</text>',
        ]
    return parts


def main():
    retrieval = json.loads((ROOT / "evals/results.json").read_text())["retrieval"]
    height = 52 + 2 * (14 + 4 * ROW + 34)
    body = [f'<text class="title" x="24" y="34">Recall@5 by retrieval mode</text>']
    for n, (title, key) in enumerate(PANELS):
        body += panel(title, key, retrieval, 70 + n * (14 + 4 * ROW + 34))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="Recall at 5 by retrieval mode. Hybrid with query translation is highest on all questions and on Spanish questions.">
<style>
.bg{{fill:#fff;stroke:#d9dde5}}.title{{fill:#14171f;font:600 17px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}
.head{{fill:#14171f;font:600 13px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}
.ink{{fill:#14171f;font:600 13px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}.muted{{fill:#566072;font:13px -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}
.track{{fill:#eef0f4}}.bar{{fill:#8b94a5}}.accent{{fill:#2f5bd7}}
@media (prefers-color-scheme:dark){{.bg{{fill:#0d1117;stroke:#30363d}}.title,.head,.ink{{fill:#eef0f4}}.muted{{fill:#a3acbb}}.track{{fill:#1b2029}}.bar{{fill:#6b7484}}.accent{{fill:#7f9fff}}}}
</style>
<rect class="bg" x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="10"/>
{chr(10).join(body)}
</svg>
"""
    (ROOT / "docs/recall.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
