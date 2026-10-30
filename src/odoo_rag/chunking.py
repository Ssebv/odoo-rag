"""Split RST and Markdown documents into chunks that keep their section path."""
import re
from dataclasses import dataclass

RST_UNDERLINE = re.compile(r"^([=\-~^\"'`#*+])\1{2,}\s*$")
MD_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


@dataclass(frozen=True)
class Chunk:
    source: str
    heading: str
    text: str


def _sections_rst(text: str) -> list[tuple[list[str], str]]:
    lines = text.splitlines()
    levels: list[str] = []  # RST assigns heading levels by order of first appearance
    path: list[str] = []
    sections: list[tuple[list[str], str]] = []
    body: list[str] = []
    i = 0
    while i < len(lines):
        is_heading = (
            i + 1 < len(lines)
            and lines[i].strip()
            and RST_UNDERLINE.match(lines[i + 1])
            and len(lines[i + 1].strip()) >= len(lines[i].strip())
        )
        if not is_heading:
            # An overline belongs to the heading that follows it, not to the body.
            if not (RST_UNDERLINE.match(lines[i]) and i + 2 < len(lines) and RST_UNDERLINE.match(lines[i + 2])):
                body.append(lines[i])
            i += 1
            continue
        sections.append((list(path), "\n".join(body)))
        body = []
        mark = lines[i + 1].strip()[0]
        if mark not in levels:
            levels.append(mark)
        level = levels.index(mark)
        path = path[:level] + [lines[i].strip()]
        i += 2
    sections.append((list(path), "\n".join(body)))
    return sections


def _sections_md(text: str) -> list[tuple[list[str], str]]:
    path: list[str] = []
    sections: list[tuple[list[str], str]] = []
    body: list[str] = []
    in_code = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        match = None if in_code else MD_HEADING.match(line)
        if not match:
            body.append(line)
            continue
        sections.append((list(path), "\n".join(body)))
        body = []
        level = len(match.group(1)) - 1
        path = path[:level] + [match.group(2)]
    sections.append((list(path), "\n".join(body)))
    return sections


def _split(text: str, max_chars: int, overlap: int) -> list[str]:
    """Pack paragraphs up to max_chars; a paragraph that is too long is cut with overlap."""
    pieces: list[str] = []
    current = ""
    for para in re.split(r"\n\s*\n", text):
        para = para.strip("\n")
        if not para.strip():
            continue
        if current and len(current) + len(para) + 2 > max_chars:
            pieces.append(current)
            current = ""
        while len(para) > max_chars:
            pieces.append(para[:max_chars])
            para = para[max_chars - overlap :]
        current = f"{current}\n\n{para}" if current else para
    if current:
        pieces.append(current)
    return pieces


def chunk_document(source: str, text: str, max_chars: int = 1200, overlap: int = 150) -> list[Chunk]:
    sections = _sections_md(text) if source.endswith(".md") else _sections_rst(text)
    chunks = []
    for path, body in sections:
        heading = " > ".join(path)
        for piece in _split(body, max_chars, overlap):
            chunks.append(Chunk(source=source, heading=heading, text=piece))
    return chunks
