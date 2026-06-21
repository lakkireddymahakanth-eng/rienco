import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Quote(Base):
    __tablename__ = 'quote'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('customer.id'), nullable=False)
    system_size_kw: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_included: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    quote_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    cost_basis: Mapped[float | None] = mapped_column(Float, nullable=True)
    estimated_roi: Mapped[float | None] = mapped_column(Float, nullable=True)
    payback_years: Mapped[float | None] = mapped_column(Float, nullable=True)
    annual_savings: Mapped[float | None] = mapped_column(Float, nullable=True)
    co2_offset: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
