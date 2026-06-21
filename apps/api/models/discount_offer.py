import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class DiscountOffer(Base):
    __tablename__ = 'discount_offer'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('customer.id'), nullable=False)
    quote_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('quote.id'), nullable=False)
    offer_type: Mapped[str] = mapped_column(String, nullable=False)
    incentive_detail: Mapped[str] = mapped_column(String, nullable=False)
    discount_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_allowed_at_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    proposed_by: Mapped[str] = mapped_column(String, nullable=False)
    approved_by_installer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('installer.id'), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
