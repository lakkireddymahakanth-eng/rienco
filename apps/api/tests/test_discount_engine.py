from services.discount_engine import max_allowable_discount


def test_discount_ceiling_standard_margin():
    assert max_allowable_discount(5000, 3500) == 1400


def test_discount_ceiling_thin_margin():
    assert max_allowable_discount(5000, 4950) == 0


def test_discount_ceiling_underwater_quote():
    assert max_allowable_discount(5000, 5200) == 0
