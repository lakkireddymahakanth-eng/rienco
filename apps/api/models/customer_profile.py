import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class CustomerProfile(Base):
    __tablename__ = 'customer_profile'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('customer.id'), nullable=False, unique=True)
    family_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    investor_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    environmentalist_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    skeptic_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    ghost_risk: Mapped[float | None] = mapped_column(Float, nullable=True)
    close_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_state: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
