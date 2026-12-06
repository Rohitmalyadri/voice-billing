from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from app.nlp.normalize import UNITS, normalize
from app.nlp.spelling import display_item
from app.nlp.types import ParsedLine

NUMBER = r"\d+(?:\.\d+)?"


def parse(text: str) -> list[ParsedLine]:
    prepared = normalize(text)
    segments = re.split(r"\s+(?:and|next|then|aur)\s+", prepared)
    return [parse_segment(segment, text) for segment in segments if segment.strip()]


def parse_segment(segment: str, raw: str | None = None) -> ParsedLine:
    value = segment.strip()
    rate_match = re.search(rf"(?:{NUMBER}\s*rs|rs\s*{NUMBER})", value)
    rate: Decimal | None = None
    if rate_match:
        digits = re.search(NUMBER, rate_match.group(0))
        rate = Decimal(digits.group(0)) if digits else None
        value = value[: rate_match.start()] + " " + value[rate_match.end() :]
    qty, unit = Decimal(1), "pc"
    quantity_match = re.search(rf"\b({NUMBER})\s*({'|'.join(UNITS)})\b", value)
    if quantity_match:
        qty = Decimal(quantity_match.group(1))
        unit = UNITS[quantity_match.group(2)]
        value = value[: quantity_match.start()] + " " + value[quantity_match.end() :]
    elif rate is None:
        numbers = list(re.finditer(NUMBER, value))
        if numbers:
            try:
                rate = Decimal(numbers[-1].group(0))
                number = numbers[-1]
                value = value[: number.start()] + " " + value[number.end() :]
            except InvalidOperation:
                pass
    item, known = display_item(" ".join(value.split()))
    total = rate if unit == "g" and rate is not None else (qty * rate if rate is not None else None)
    confidence = 0.96
    if rate is None:
        confidence -= 0.45
    if not item:
        confidence -= 0.35
    if not known:
        confidence -= 0.12
    return ParsedLine(item, qty, unit, rate, total, max(confidence, 0), raw or segment)
