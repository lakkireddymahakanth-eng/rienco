from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable

from services.states import SequenceStatus


@dataclass(frozen=True)
class SequenceTouchPlan:
    day: int
    channel: str | None
    angle: str
    ghost_risk_delta: int
    automated: bool
    stop_sequence: bool = False


DAY_TOUCH_PLANS: dict[int, SequenceTouchPlan] = {
    0: SequenceTouchPlan(0, 'email', 'Personalized quote recap matched to dominant archetype score', 0, True),
    1: SequenceTouchPlan(1, 'sms', 'Short, low-pressure: Did the quote arrive OK?', 8, True),
    2: SequenceTouchPlan(2, 'email', 'Address the #1 stated concern from intake', 6, True),
    3: SequenceTouchPlan(3, 'sms', 'Social proof - a comparable local install, plain numbers', 6, True),
    4: SequenceTouchPlan(4, 'video', 'Personal, ~45 seconds, references their specific roof and quote numbers', 5, True),
    5: SequenceTouchPlan(5, 'email', 'Time-bound check-in with non-price incentive option', 5, True),
    6: SequenceTouchPlan(6, 'phone', 'Phone call task assigned to the human installer', 10, False),
    7: SequenceTouchPlan(7, None, 'Transition to GHOSTED. Stop sequence.', 0, False, True),
}


@dataclass(frozen=True)
class SequenceTouchEvent:
    customer_id: str
    plan: SequenceTouchPlan
    due_at: datetime


def plan_for_day(day: int, engagement_channel: str | None = None) -> SequenceTouchPlan:
    if day == 3 and engagement_channel in {'whatsapp', 'sms'}:
        return SequenceTouchPlan(3, engagement_channel, 'Social proof - a comparable local install, plain numbers', 6, True)
    return DAY_TOUCH_PLANS.get(day, DAY_TOUCH_PLANS[7])


def due_sequence_touches(now: datetime, states: Iterable[object]) -> list[SequenceTouchEvent]:
    due_events: list[SequenceTouchEvent] = []
    for state in states:
        due_at = getattr(state, 'next_touch_due_at', None)
        current_state = getattr(state, 'current_state', None)
        if due_at is None or due_at > now:
            continue
        if current_state in {SequenceStatus.GHOSTED.value, SequenceStatus.WON.value, SequenceStatus.LOST.value, SequenceStatus.APPOINTMENT_BOOKED.value}:
            continue
        plan = plan_for_day(int(getattr(state, 'sequence_day', 0) or 0), getattr(state, 'last_touch_channel', None))
        due_events.append(SequenceTouchEvent(str(getattr(state, 'customer_id')), plan, due_at))
    return due_events


def advance_sequence_day(sequence_state, now: datetime | None = None) -> SequenceTouchPlan:
    timestamp = now or datetime.now(timezone.utc)
    current_day = int(sequence_state.sequence_day or 0)
    next_plan = plan_for_day(current_day)
    sequence_state.last_touch_at = timestamp
    sequence_state.last_touch_channel = next_plan.channel
    if next_plan.stop_sequence:
        sequence_state.current_state = SequenceStatus.GHOSTED.value
        sequence_state.sequence_day = 7
        sequence_state.ghosted_at = timestamp
        sequence_state.next_touch_due_at = None
    else:
        sequence_state.sequence_day = min(current_day + 1, 6)
        sequence_state.next_touch_due_at = timestamp + timedelta(days=1)
        if sequence_state.current_state == SequenceStatus.QUOTE_SENT.value and current_day == 0:
            sequence_state.current_state = SequenceStatus.AWAITING_RESPONSE.value
    sequence_state.updated_at = timestamp
    return next_plan
