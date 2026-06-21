from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from models.appointment_booking import AppointmentBooking
from models.advertisement import Advertisement
from models.consent_record import ConsentRecord
from models.customer import Customer
from models.customer_profile import CustomerProfile
from models.customer_profile_history import CustomerProfileHistory
from models.discount_offer import DiscountOffer
from models.inbound_message import InboundMessage
from models.installer_notes import InstallerNotes
from models.quote import Quote
from models.sequence_state import SequenceState
from models.strategy import Strategy


ERASURE_TABLES = (
    AppointmentBooking,
    Advertisement,
    ConsentRecord,
    CustomerProfileHistory,
    CustomerProfile,
    DiscountOffer,
    InboundMessage,
    InstallerNotes,
    Quote,
    SequenceState,
    Strategy,
)


def withdraw_consent(session: Session, customer_id: UUID, channel: str, purpose: str, withdrawn_at: datetime | None = None) -> None:
    timestamp = withdrawn_at or datetime.now(timezone.utc)
    record = session.scalar(
        select(ConsentRecord).where(
            ConsentRecord.customer_id == customer_id,
            ConsentRecord.channel == channel,
            ConsentRecord.purpose == purpose,
            ConsentRecord.withdrawn_at.is_(None),
        )
    )
    if record is None:
        return

    record.withdrawn_at = timestamp

    sequence_state = session.scalar(select(SequenceState).where(SequenceState.customer_id == customer_id))
    if sequence_state is not None:
        sequence_state.next_touch_due_at = None
        sequence_state.updated_at = timestamp

    session.commit()


def delete_customer_everywhere(session: Session, customer_id: UUID) -> None:
    for model in ERASURE_TABLES:
        session.execute(delete(model).where(model.customer_id == customer_id))
    session.execute(delete(Customer).where(Customer.id == customer_id))
    session.commit()
