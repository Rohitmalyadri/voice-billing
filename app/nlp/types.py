from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ParsedLine:
    item: str
    quantity: Decimal
    unit: str
    rate: Decimal | None
    line_total: Decimal | None
    confidence: float
    raw: str

    def as_json(self) -> dict[str, str | float | None]:
        value = asdict(self)
        for key in ("quantity", "rate", "line_total"):
            if value[key] is not None:
                value[key] = format(value[key], "f")
        return value
