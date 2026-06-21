from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.customer import Customer
from models.customer_profile import CustomerProfile
from models.customer_profile_history import CustomerProfileHistory
from models.inbound_message import InboundMessage
from models.sequence_state import SequenceState
from services.ghost_risk import apply_event
from services.states import SequenceStatus


SCORE_FIELD_DELTAS: dict[str, dict[str, float]] = {
    'price_objection': {'investor_score': 10.0, 'skeptic_score': 5.0},
    'scheduling_request': {'confidence': 5.0, 'family_score': 3.0},
    'technical_doubt': {'skeptic_score': 10.0, 'confidence': -5.0},
    'buying_signal': {'investor_score': 15.0, 'confidence': 10.0},
    'decline': {'confidence': -20.0, 'ghost_risk': 0.0},
    'unclear': {'confidence': -5.0},
}


def process_classified_inbound(
    session: Session,
    customer_id: UUID,
    channel: str,
    raw_content: str,
    classified_intent: str,
    extracted_entities: dict[str, Any] | None = None,
) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc)
    inbound = InboundMessage(
        customer_id=customer_id,
        channel=channel,
        raw_content=raw_content,
        classified_intent=classified_intent,
        extracted_entities=extracted_entities or {},
        received_at=timestamp,
        processed_at=timestamp,
    )
    session.add(inbound)

    profile = session.scalar(select(CustomerProfile).where(CustomerProfile.customer_id == customer_id))
    sequence_state = session.scalar(select(SequenceState).where(SequenceState.customer_id == customer_id))
    if profile is None or sequence_state is None:
        raise ValueError('Customer profile and sequence state must exist before inbound processing')

    customer = session.scalar(select(Customer).where(Customer.id == customer_id))
    if customer is None:
        raise ValueError('Customer not found')

    result = {'drafted_reply': '', 'should_notify_installer': False, 'intent': classified_intent}
    current_intent = classified_intent

    if current_intent == 'price_objection':
        _apply_state_and_scores(session, profile, sequence_state, customer_id, 'price_objection', SequenceStatus.OBJECTION_RAISED.value, timestamp)
        old_ghost_risk = float(profile.ghost_risk or 0.0)
        profile.ghost_risk = apply_event(old_ghost_risk, 'reply_classified_price_objection')
        _record_history(session, customer_id, 'ghost_risk', old_ghost_risk, profile.ghost_risk, 'reply_classified_price_objection')
        result['drafted_reply'] = 'Thanks for raising that. We can walk through the value case and, if approved, a limited incentive.'
    elif current_intent == 'scheduling_request':
        _apply_state_and_scores(session, profile, sequence_state, customer_id, 'scheduling_request', SequenceStatus.APPOINTMENT_REQUESTED.value, timestamp)
        old_ghost_risk = float(profile.ghost_risk or 0.0)
        profile.ghost_risk = apply_event(old_ghost_risk, 'reply_received_any_content')
        _record_history(session, customer_id, 'ghost_risk', old_ghost_risk, profile.ghost_risk, 'reply_received_any_content')
        result['drafted_reply'] = 'Here are three concrete slots we can hold for you.'
    elif current_intent == 'technical_doubt':
        _apply_state_and_scores(session, profile, sequence_state, customer_id, 'technical_doubt', SequenceStatus.OBJECTION_RAISED.value, timestamp)
        old_ghost_risk = float(profile.ghost_risk or 0.0)
        profile.ghost_risk = apply_event(old_ghost_risk, 'reply_received_any_content')
        _record_history(session, customer_id, 'ghost_risk', old_ghost_risk, profile.ghost_risk, 'reply_received_any_content')
        result['drafted_reply'] = 'We can answer this using the customer-specific property and weather data.'
    elif current_intent == 'buying_signal':
        _apply_state_and_scores(session, profile, sequence_state, customer_id, 'buying_signal', SequenceStatus.READY_TO_CLOSE.value, timestamp)
        old_ghost_risk = float(profile.ghost_risk or 0.0)
        profile.ghost_risk = apply_event(old_ghost_risk, 'reply_classified_buying_signal')
        _record_history(session, customer_id, 'ghost_risk', old_ghost_risk, profile.ghost_risk, 'reply_classified_buying_signal')
        result['drafted_reply'] = 'Great, I will send the final next steps right away.'
        result['should_notify_installer'] = True
    elif current_intent == 'decline':
        _apply_state_and_scores(session, profile, sequence_state, customer_id, 'decline', SequenceStatus.LOST.value, timestamp)
        old_ghost_risk = float(profile.ghost_risk or 0.0)
        profile.ghost_risk = apply_event(old_ghost_risk, 'reply_received_any_content')
        _record_history(session, customer_id, 'ghost_risk', old_ghost_risk, profile.ghost_risk, 'reply_received_any_content')
    else:
        _apply_state_and_scores(session, profile, sequence_state, customer_id, 'unclear', SequenceStatus.HUMAN_HANDOFF.value, timestamp)

    session.commit()
    return result


def _apply_state_and_scores(session: Session, profile: CustomerProfile, sequence_state: SequenceState, customer_id: UUID, intent: str, new_state: str, timestamp: datetime) -> None:
    sequence_state.current_state = new_state
    sequence_state.updated_at = timestamp
    profile.current_state = new_state
    profile.updated_at = timestamp
    for field_name, delta in SCORE_FIELD_DELTAS.get(intent, {}).items():
        current_value = float(getattr(profile, field_name) or 0.0)
        new_value = max(0.0, min(100.0, current_value + delta))
        setattr(profile, field_name, new_value)
        _record_history(session, customer_id, field_name, current_value, new_value, f'reply_classified_{intent}')


def _record_history(session: Session, customer_id: UUID, field_changed: str, old_value: float | None, new_value: float | None, trigger_event: str) -> None:
    session.add(
        CustomerProfileHistory(
            customer_id=customer_id,
            field_changed=field_changed,
            old_value=old_value,
            new_value=new_value,
            trigger_event=trigger_event,
            created_at=datetime.now(timezone.utc),
        )
    )
