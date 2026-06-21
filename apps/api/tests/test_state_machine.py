from services.states import SequenceStatus


def test_sequence_states_include_required_values():
    required = {
        SequenceStatus.QUOTE_SENT,
        SequenceStatus.AWAITING_RESPONSE,
        SequenceStatus.ENGAGED_NO_REPLY,
        SequenceStatus.OBJECTION_RAISED,
        SequenceStatus.APPOINTMENT_REQUESTED,
        SequenceStatus.APPOINTMENT_BOOKED,
        SequenceStatus.READY_TO_CLOSE,
        SequenceStatus.GHOSTED,
        SequenceStatus.HUMAN_HANDOFF,
        SequenceStatus.WON,
        SequenceStatus.LOST,
    }
    assert required == set(SequenceStatus)
