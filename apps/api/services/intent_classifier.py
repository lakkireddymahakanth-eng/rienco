from __future__ import annotations

from typing import Any

from services.inbound_service import process_classified_inbound


DEFAULT_CONFIDENCE_THRESHOLD = 60


def classify_inbound_message(*args, **kwargs):
    raise NotImplementedError('Hook up ai_client.classify_and_draft_reply first.')


def route_classified_message(
    session,
    customer_id,
    channel: str,
    raw_content: str,
    classification: dict[str, Any],
    extracted_entities: dict[str, Any] | None = None,
) -> dict[str, Any]:
    intent = str(classification.get('classified_intent', 'unclear'))
    confidence = float(classification.get('confidence', 0))
    if confidence < DEFAULT_CONFIDENCE_THRESHOLD:
        intent = 'unclear'
    return process_classified_inbound(session, customer_id, channel, raw_content, intent, extracted_entities or classification.get('extracted_entities') or {})
