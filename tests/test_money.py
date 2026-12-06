from decimal import Decimal

from app.billing.money import from_paise, to_paise


def test_money_uses_paise_and_rounds_half_up():
    assert to_paise(Decimal("12.345")) == 1235
    assert from_paise(1235) == Decimal("12.35")
