import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Strategy(Base):
    __tablename__ = 'strategy'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('customer.id'), nullable=False)
    recommended_strategy: Mapped[str] = mapped_column(String, nullable=False)
    option1: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    option2: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    option3: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
