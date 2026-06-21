from __future__ import annotations

from typing import Any

from services.states import SequenceStatus


def compute_cold_start_score(customer: dict[str, Any], quote: dict[str, Any], profile: dict[str, Any], installer_note_confidence: float) -> float:
    competitor_quotes_present = 100.0 if customer.get('competitor_quotes_present') else 0.0
    cost_concern_flag = 100.0 if customer.get('cost_concern_flag') else 0.0
    skeptic_score = float(profile.get('skeptic_score', 0.0))
    quote_price = float(quote.get('quote_price', 0.0) or 0.0)
    cost_basis = float(quote.get('cost_basis', 0.0) or 0.0)
    margin_ratio = 0.0 if quote_price <= 0 else max(0.0, min(100.0, 100.0 * (1.0 - ((quote_price - cost_basis) / quote_price))))
    confidence = max(0.0, min(100.0, float(installer_note_confidence)))
    score = (
        0.25 * competitor_quotes_present
        + 0.20 * cost_concern_flag
        + 0.20 * skeptic_score
        + 0.20 * margin_ratio
        + 0.15 * (100.0 - confidence)
    )
    return max(0.0, min(100.0, score))


def apply_event(current_score: float, event: str) -> float:
    if event == 'email_or_sms_opened':
        return _clamp(current_score - 4)
    if event == 'link_clicked':
        return _clamp(current_score - 10)
    if event == 'no_open_after_24h_on_a_touch':
        return _clamp(current_score + 8)
    if event == 'reply_received_any_content':
        return _clamp(current_score - 15)
    if event == 'reply_classified_price_objection':
        return _clamp(current_score + 10)
    if event == 'reply_classified_buying_signal':
        return max(5.0, min(15.0, current_score))
    if event == 'appointment_booked':
        return max(0.0, min(10.0, current_score))
    if event == 'day_7_no_response':
        return min(current_score, 95.0)
    return _clamp(current_score)


def _clamp(score: float) -> float:
    return max(0.0, min(100.0, score))
