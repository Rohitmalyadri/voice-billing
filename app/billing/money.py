from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

PAISE = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def to_paise(value: Decimal) -> int:
    return int(money(value) * 100)


def from_paise(value: int) -> Decimal:
    return Decimal(value) / 100
