import uuid

from sqlalchemy import Boolean, Date, ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class InstallerAvailability(Base):
    __tablename__ = 'installer_availability'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    installer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('installer.id'), nullable=False)
    date: Mapped[object] = mapped_column(Date, nullable=False)
    start_time: Mapped[object] = mapped_column(Time, nullable=False)
    end_time: Mapped[object] = mapped_column(Time, nullable=False)
    slot_type: Mapped[str] = mapped_column(String, nullable=False)
    is_booked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
