import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class AppointmentBooking(Base):
    __tablename__ = 'appointment_booking'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('customer.id'), nullable=False)
    availability_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('installer_availability.id'), nullable=False)
    slot_type: Mapped[str] = mapped_column(String, nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    calendar_invite_sent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
