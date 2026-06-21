from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from models import (  # noqa: F401
    Customer,
    CustomerProfile,
    CustomerProfileHistory,
    InboundMessage,
    Installer,
    Quote,
    SequenceState,
)
from models.base import Base
from services.inbound_service import process_classified_inbound
from services.states import SequenceStatus


def _make_session():
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, future=True)()


def _seed_customer(session):
    installer_id = uuid4()
    customer_id = uuid4()
    session.add(Installer(id=installer_id, name='Installer', email='inst@example.com', phone='123'))
    session.add(Customer(
        id=customer_id,
        name='Customer',
        email='c@example.com',
        phone='456',
        address='Street 1',
        city='Utrecht',
        country='NL',
        house_size_m2=120,
        roof_size_m2=75,
        roof_orientation='south',
        annual_energy_usage=4100,
        assigned_installer_id=installer_id,
        created_at=datetime.now(timezone.utc),
    ))
    session.add(Quote(
        id=uuid4(),
        customer_id=customer_id,
        system_size_kw=8.0,
        battery_included=True,
        quote_price=5000,
        cost_basis=3500,
        estimated_roi=12.5,
        payback_years=6.0,
        annual_savings=900,
        co2_offset=2000,
        created_at=datetime.now(timezone.utc),
    ))
    session.add(CustomerProfile(
        id=uuid4(),
        customer_id=customer_id,
        family_score=50,
        investor_score=50,
        environmentalist_score=50,
        skeptic_score=50,
        confidence=50,
        ghost_risk=25,
        close_probability=45,
        current_state=SequenceStatus.QUOTE_SENT.value,
        updated_at=datetime.now(timezone.utc),
    ))
    session.add(SequenceState(
        id=uuid4(),
        customer_id=customer_id,
        current_state=SequenceStatus.QUOTE_SENT.value,
        sequence_day=0,
        last_touch_at=datetime.now(timezone.utc),
        last_touch_channel='email',
        next_touch_due_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    ))
    session.commit()
    return customer_id


def test_process_classified_inbound_price_objection_updates_state_and_history():
    session = _make_session()
    customer_id = _seed_customer(session)

    result = process_classified_inbound(session, customer_id, 'sms', 'too expensive', 'price_objection', {})

    profile = session.scalar(select(CustomerProfile).where(CustomerProfile.customer_id == customer_id))
    sequence_state = session.scalar(select(SequenceState).where(SequenceState.customer_id == customer_id))
    inbound = session.scalar(select(InboundMessage).where(InboundMessage.customer_id == customer_id))
    history_rows = session.scalars(select(CustomerProfileHistory).where(CustomerProfileHistory.customer_id == customer_id)).all()

    assert result['drafted_reply']
    assert profile is not None and profile.current_state == SequenceStatus.OBJECTION_RAISED.value
    assert sequence_state is not None and sequence_state.current_state == SequenceStatus.OBJECTION_RAISED.value
    assert inbound is not None and inbound.classified_intent == 'price_objection'
    assert any(row.field_changed == 'ghost_risk' for row in history_rows)
    assert any(row.field_changed == 'investor_score' for row in history_rows)


def test_process_classified_inbound_unclear_routes_to_human_handoff():
    session = _make_session()
    customer_id = _seed_customer(session)

    result = process_classified_inbound(session, customer_id, 'email', 'not sure', 'unclear', {})

    profile = session.scalar(select(CustomerProfile).where(CustomerProfile.customer_id == customer_id))
    sequence_state = session.scalar(select(SequenceState).where(SequenceState.customer_id == customer_id))
    inbound = session.scalar(select(InboundMessage).where(InboundMessage.customer_id == customer_id))

    assert result['drafted_reply'] == ''
    assert profile is not None and profile.current_state == SequenceStatus.HUMAN_HANDOFF.value
    assert sequence_state is not None and sequence_state.current_state == SequenceStatus.HUMAN_HANDOFF.value
    assert inbound is not None and inbound.classified_intent == 'unclear'
