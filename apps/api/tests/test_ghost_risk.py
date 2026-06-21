from services.ghost_risk import apply_event, compute_cold_start_score


def test_cold_start_score_weights_margin_and_confidence():
    customer = {"competitor_quotes_present": True, "cost_concern_flag": True}
    quote = {"quote_price": 5000, "cost_basis": 3500}
    profile = {"skeptic_score": 50}
    score = compute_cold_start_score(customer, quote, profile, installer_note_confidence=60)
    assert 0 <= score <= 100
    assert round(score, 2) == 75.0


def test_apply_event_opened_reduces_risk():
    assert apply_event(20, "email_or_sms_opened") == 16


def test_apply_event_buying_signal_bands_score():
    assert apply_event(80, "reply_classified_buying_signal") == 15


def test_apply_event_day_7_caps_score():
    assert apply_event(99, "day_7_no_response") == 95
