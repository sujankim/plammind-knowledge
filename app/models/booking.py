from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class InterviewBooking(Base):
    """Database model for interview booking requests."""

    __tablename__ = "interview_bookings"

    __table_args__ = (
        CheckConstraint(
            "length(trim(candidate_name)) > 0",
            name="ck_booking_candidate_name",
        ),
        CheckConstraint(
            "length(trim(candidate_email)) > 0",
            name="ck_booking_candidate_email",
        ),
        CheckConstraint(
            "status IN ('REQUESTED', 'CONFIRMED', 'CANCELLED')",
            name="ck_booking_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    candidate_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    candidate_email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
    )

    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    timezone: Mapped[str] = mapped_column(
        String(64),
        default="Asia/Kathmandu",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="REQUESTED",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )