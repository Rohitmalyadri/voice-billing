from decimal import Decimal

from app.nlp.parser import parse


def first(text: str):
    return parse(text)[0]


def test_standard_item():
    line = first("surf excel 1 kg 162 rupees")
    assert (line.item, line.quantity, line.unit, line.rate, line.line_total) == (
        "Surf Excel",
        Decimal(1),
        "kg",
        Decimal(162),
        Decimal(162),
    )


def test_telugu_spelling_is_preserved_in_english_letters():
    line = first("kandipappu 2 kilo 140 rupees")
    assert (line.item, line.quantity, line.unit, line.line_total) == (
        "Kandi Pappu",
        Decimal(2),
        "kg",
        Decimal(280),
    )


def test_grams_rate_is_line_price():
    line = first("tea powder 250 gram 60 rupees")
    assert line.line_total == Decimal(60)


def test_chained_items():
    lines = parse("sugar half kg 22 rupees and face wash 1 piece 70 rupees")
    assert len(lines) == 2
    assert lines[0].line_total == Decimal(11)
    assert lines[1].line_total == Decimal(70)
