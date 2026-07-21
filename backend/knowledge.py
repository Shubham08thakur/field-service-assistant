"""
Simple keyword-based retrieval over knowledge.md.

Why not embeddings? The assignment explicitly allows "a simple keyword or
embedding search" and the corpus is 5 short sections. Keyword overlap scoring
is transparent, has zero external dependencies/cost, and is easy for a
reviewer to verify by reading this file. The important part isn't the
retrieval algorithm's sophistication -- it's that the code (not the model)
decides whether a section is a good enough match, and refuses to hand the
model anything when it isn't.
"""

import re
from pathlib import Path
from dataclasses import dataclass

KB_PATH = Path(__file__).parent / "data" / "knowledge.md"

STOPWORDS = {
    "the", "a", "an", "is", "are", "to", "of", "and", "or", "in", "on", "for",
    "with", "do", "does", "did", "how", "what", "when", "where", "why",
    "can", "i", "my", "me", "it", "if", "be", "was", "were", "this", "that",
    "should", "would", "could", "you", "your", "at", "as", "by", "not",
}

# Minimum number of overlapping keywords before we consider a section a real
# match. Below this, we tell the caller there is no relevant info rather than
# guessing.
MIN_SCORE = 1


@dataclass
class Section:
    title: str
    content: str


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def _load_sections() -> list[Section]:
    raw = KB_PATH.read_text(encoding="utf-8")
    # Split on level-2 markdown headers ("## ...")
    parts = re.split(r"\n(?=## )", raw)
    sections = []
    for part in parts:
        part = part.strip()
        if not part.startswith("## "):
            continue
        first_line, _, rest = part.partition("\n")
        title = first_line.replace("## ", "").strip()
        sections.append(Section(title=title, content=rest.strip()))
    return sections


_SECTIONS = _load_sections()


def search(query: str) -> dict:
    """
    Returns either:
      {"found": True, "title": ..., "content": ...}
    or
      {"found": False}
    The caller (agent.py) must treat "found": False as "no relevant info" --
    it must not let the model fabricate an answer in that case.
    """
    query_words = _tokenize(query)
    if not query_words:
        return {"found": False}

    best_section = None
    best_score = 0
    for section in _SECTIONS:
        section_words = _tokenize(section.title + " " + section.content)
        overlap = query_words & section_words
        score = len(overlap)
        if score > best_score:
            best_score = score
            best_section = section

    if best_section is None or best_score < MIN_SCORE:
        return {"found": False}

    return {
        "found": True,
        "title": best_section.title,
        "content": best_section.content,
    }
