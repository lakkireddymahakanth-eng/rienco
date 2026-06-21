import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class SequenceState(Base):
    __tablename__ = 'sequence_state'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('customer.id'), nullable=False, unique=True)
    current_state: Mapped[str] = mapped_column(String, nullable=False)
    sequence_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_touch_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_touch_channel: Mapped[str | None] = mapped_column(String, nullable=True)
    next_touch_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ghosted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    won_lost: Mapped[str | None] = mapped_column(String, nullable=True)
    won_lost_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
