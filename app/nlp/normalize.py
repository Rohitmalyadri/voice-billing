from __future__ import annotations

import re

NUMBER_WORDS = {
    "half": "0.5",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "hundred": "100",
    "okati": "1",
    "rendu": "2",
    "moodu": "3",
    "nalugu": "4",
    "aidu": "5",
    "aaru": "6",
    "edu": "7",
    "enimidi": "8",
    "tommidi": "9",
    "padi": "10",
    "vanda": "100",
}
UNITS = {
    "kg": "kg",
    "kilo": "kg",
    "kilos": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "g": "g",
    "gram": "g",
    "grams": "g",
    "litre": "l",
    "liter": "l",
    "liters": "l",
    "litres": "l",
    "ml": "ml",
    "packet": "pkt",
    "packets": "pkt",
    "piece": "pc",
    "pieces": "pc",
    "pc": "pc",
    "dozen": "dozen",
}


def normalize(text: str) -> str:
    """Create a predictable, parser-friendly form without translating item names."""
    result = text.lower().strip().replace("₹", " rs ")
    result = re.sub(r"\b(rupees?|rs\.?|rupayalu)\b", "rs", result)
    result = re.sub(r"\b(please|give|add|item)\b", " ", result)
    for word, number in NUMBER_WORDS.items():
        result = re.sub(rf"\b{word}\b", number, result)
    return re.sub(r"\s+", " ", result).strip()
