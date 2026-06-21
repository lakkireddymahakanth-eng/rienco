from datetime import datetime, timezone
from types import SimpleNamespace

from services.sequence_engine import advance_sequence_day, due_sequence_touches, plan_for_day
from services.states import SequenceStatus


def test_day_three_prefers_engaged_sms_channel():
    plan = plan_for_day(3, engagement_channel='whatsapp')
    assert plan.channel == 'whatsapp'
    assert plan.ghost_risk_delta == 6


def test_day_six_is_human_call_only():
    plan = plan_for_day(6)
    assert plan.channel == 'phone'
    assert plan.automated is False


def test_day_seven_stops_sequence():
    plan = plan_for_day(7)
    assert plan.stop_sequence is True
    assert plan.channel is None


def test_due_sequence_touches_filters_only_due_states():
    now = datetime(2026, 6, 21, tzinfo=timezone.utc)
    due_state = SimpleNamespace(customer_id='1', next_touch_due_at=now, current_state=SequenceStatus.AWAITING_RESPONSE.value, sequence_day=1, last_touch_channel='email')
    future_state = SimpleNamespace(customer_id='2', next_touch_due_at=now.replace(day=22), current_state=SequenceStatus.AWAITING_RESPONSE.value, sequence_day=2, last_touch_channel='email')
    stopped_state = SimpleNamespace(customer_id='3', next_touch_due_at=now, current_state=SequenceStatus.GHOSTED.value, sequence_day=7, last_touch_channel='email')
    due_events = due_sequence_touches(now, [due_state, future_state, stopped_state])
    assert len(due_events) == 1
    assert due_events[0].plan.day == 1


def test_advance_sequence_day_moves_to_next_day_and_sets_followup():
    now = datetime(2026, 6, 21, tzinfo=timezone.utc)
    state = SimpleNamespace(current_state=SequenceStatus.QUOTE_SENT.value, sequence_day=0, last_touch_at=None, last_touch_channel=None, next_touch_due_at=None, ghosted_at=None, updated_at=None)
    plan = advance_sequence_day(state, now=now)
    assert plan.day == 0
    assert state.current_state == SequenceStatus.AWAITING_RESPONSE.value
    assert state.sequence_day == 1
    assert state.next_touch_due_at == now.replace(day=22)
