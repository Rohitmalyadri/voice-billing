from __future__ import annotations

from rapidfuzz import fuzz, process

TERMS = {
    "kandipappu": "Kandi Pappu",
    "kandi pappu": "Kandi Pappu",
    "biyyam": "Biyyam",
    "nune": "Nune",
    "uppu": "Uppu",
    "pancadara": "Pancadara",
}


def display_item(value: str) -> tuple[str, bool]:
    """Return a consistent English-letter spelling and whether it was known."""
    cleaned = " ".join(value.split()).lower()
    if cleaned in TERMS:
        return TERMS[cleaned], True
    match = process.extractOne(cleaned, TERMS.keys(), scorer=fuzz.ratio, score_cutoff=88)
    if match:
        return TERMS[match[0]], True
    return cleaned.title(), False
