import uuid

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


class Customer(Base):
    __tablename__ = 'customer'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str] = mapped_column(String, nullable=False)
    address: Mapped[str] = mapped_column(String, nullable=False)
    city: Mapped[str] = mapped_column(String, nullable=False)
    country: Mapped[str] = mapped_column(String, nullable=False)
    house_size_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    roof_size_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    roof_orientation: Mapped[str | None] = mapped_column(String, nullable=True)
    annual_energy_usage: Mapped[float | None] = mapped_column(Float, nullable=True)
    assigned_installer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('installer.id'), nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
