from datetime import datetime, timezone, timedelta
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from models import (  # noqa: F401
    Advertisement,
    AppointmentBooking,
    ConsentRecord,
    Customer,
    CustomerProfile,
    CustomerProfileHistory,
    DiscountOffer,
    InboundMessage,
    Installer,
    InstallerAvailability,
    InstallerNotes,
    Quote,
    SequenceState,
    Strategy,
)
from models.base import Base
from services.gdpr import delete_customer_everywhere, withdraw_consent


def _make_session() -> Session:
    engine = create_engine('sqlite+pysqlite:///:memory:', future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, future=True)()


def _seed_customer_graph(session: Session) -> tuple[uuid4, uuid4]:
    installer_id = uuid4()
    customer_id = uuid4()
    quote_id = uuid4()
    availability_id = uuid4()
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
        id=quote_id,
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
        current_state='QUOTE_SENT',
        updated_at=datetime.now(timezone.utc),
    ))
    session.add(CustomerProfileHistory(
        id=uuid4(),
        customer_id=customer_id,
        field_changed='ghost_risk',
        old_value=10,
        new_value=25,
        trigger_event='email_opened',
        created_at=datetime.now(timezone.utc),
    ))
    session.add(InstallerNotes(
        id=uuid4(),
        customer_id=customer_id,
        note='Prefers short calls',
        created_at=datetime.now(timezone.utc),
    ))
    session.add(Strategy(
        id=uuid4(),
        customer_id=customer_id,
        recommended_strategy='email-first',
        option1={'channel': 'email'},
        option2={'channel': 'sms'},
        option3={'channel': 'phone'},
        created_at=datetime.now(timezone.utc),
    ))
    session.add(Advertisement(
        id=uuid4(),
        customer_id=customer_id,
        type='email',
        headline='Headline',
        description='Desc',
        cta='CTA',
        sequence_day=0,
        generated_at=datetime.now(timezone.utc),
    ))
    session.add(SequenceState(
        id=uuid4(),
        customer_id=customer_id,
        current_state='QUOTE_SENT',
        sequence_day=0,
        last_touch_at=datetime.now(timezone.utc),
        last_touch_channel='email',
        next_touch_due_at=datetime.now(timezone.utc) + timedelta(days=1),
        updated_at=datetime.now(timezone.utc),
    ))
    session.add(InboundMessage(
        id=uuid4(),
        customer_id=customer_id,
        channel='email',
        raw_content='Hello',
        classified_intent='unclear',
        extracted_entities={'requested_slot_type': 'site_visit'},
        received_at=datetime.now(timezone.utc),
        processed_at=datetime.now(timezone.utc),
    ))
    session.add(ConsentRecord(
        id=uuid4(),
        customer_id=customer_id,
        channel='email',
        purpose='marketing_followup',
        lawful_basis='consent',
        consent_given_at=datetime.now(timezone.utc),
        consent_source='intake_form_v2',
        withdrawn_at=None,
        cmp_reference_id=None,
    ))
    session.add(DiscountOffer(
        id=uuid4(),
        customer_id=customer_id,
        quote_id=quote_id,
        offer_type='price_discount',
        incentive_detail='€100 off',
        discount_amount=100,
        max_allowed_at_time=1400,
        proposed_by='ai_draft',
        approved_by_installer_id=None,
        approved_at=None,
        sent_at=None,
        created_at=datetime.now(timezone.utc),
    ))
    session.add(InstallerAvailability(
        id=availability_id,
        installer_id=installer_id,
        date=datetime.now(timezone.utc).date(),
        start_time=datetime.now(timezone.utc).time(),
        end_time=datetime.now(timezone.utc).time(),
        slot_type='site_visit',
        is_booked=False,
    ))
    session.add(AppointmentBooking(
        id=uuid4(),
        customer_id=customer_id,
        availability_id=availability_id,
        slot_type='site_visit',
        confirmed_at=datetime.now(timezone.utc),
        calendar_invite_sent=False,
    ))
    session.commit()
    return customer_id, quote_id


def test_withdraw_consent_clears_next_touch_due_at():
    session = _make_session()
    customer_id, _ = _seed_customer_graph(session)

    withdraw_consent(session, customer_id, 'email', 'marketing_followup')

    record = session.scalar(select(ConsentRecord).where(ConsentRecord.customer_id == customer_id))
    sequence_state = session.scalar(select(SequenceState).where(SequenceState.customer_id == customer_id))
    assert record is not None and record.withdrawn_at is not None
    assert sequence_state is not None and sequence_state.next_touch_due_at is None


def test_delete_customer_everywhere_removes_customer_graph():
    session = _make_session()
    customer_id, _ = _seed_customer_graph(session)

    delete_customer_everywhere(session, customer_id)

    assert session.scalar(select(Customer).where(Customer.id == customer_id)) is None
    assert session.scalar(select(Quote).where(Quote.customer_id == customer_id)) is None
    assert session.scalar(select(CustomerProfile).where(CustomerProfile.customer_id == customer_id)) is None
    assert session.scalar(select(CustomerProfileHistory).where(CustomerProfileHistory.customer_id == customer_id)) is None
    assert session.scalar(select(InstallerNotes).where(InstallerNotes.customer_id == customer_id)) is None
    assert session.scalar(select(Strategy).where(Strategy.customer_id == customer_id)) is None
    assert session.scalar(select(Advertisement).where(Advertisement.customer_id == customer_id)) is None
    assert session.scalar(select(SequenceState).where(SequenceState.customer_id == customer_id)) is None
    assert session.scalar(select(InboundMessage).where(InboundMessage.customer_id == customer_id)) is None
    assert session.scalar(select(AppointmentBooking).where(AppointmentBooking.customer_id == customer_id)) is None
    assert session.scalar(select(ConsentRecord).where(ConsentRecord.customer_id == customer_id)) is None
    assert session.scalar(select(DiscountOffer).where(DiscountOffer.customer_id == customer_id)) is None
