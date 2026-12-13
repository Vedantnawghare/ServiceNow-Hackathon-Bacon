from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SupportRequest(Base):
    __tablename__ = "support_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_counsellor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counsellors.id", ondelete="SET NULL"), nullable=True, index=True
    )
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False, index=True)

    category: Mapped[str] = mapped_column(String(64), nullable=False)
    what_happened: Mapped[str] = mapped_column(Text, nullable=False)
    preferred_support_type: Mapped[str] = mapped_column(String(80), nullable=False)
    preferred_contact_method: Mapped[str] = mapped_column(String(48), nullable=False)
    availability: Mapped[str] = mapped_column(String(160), nullable=False)

    # Explicit student sharing controls
    share_engagement_summary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    share_baseline_comparison: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    share_explainable_signals: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_reference: Mapped[str] = mapped_column(String(64), nullable=False)
    student_approved_summary: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[str] = mapped_column(String(40), default="submitted", nullable=False, index=True)
    priority: Mapped[str] = mapped_column(String(32), default="standard", nullable=False, index=True)
    is_worsening_reported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ServiceNow integration tracking
    servicenow_sys_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    servicenow_number: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    servicenow_mode: Mapped[str] = mapped_column(String(24), default="simulation", nullable=False)
    servicenow_sync_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    servicenow_payload_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    appointment_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="support_requests")
    assigned_counsellor = relationship("Counsellor", back_populates="assigned_requests")
    department = relationship("Department")
    followups = relationship("FollowUpReminder", back_populates="support_request", cascade="all, delete-orphan")
    activities = relationship("CaseActivityHistory", back_populates="support_request", cascade="all, delete-orphan")
    counsellor_notes = relationship("CounsellorNote", back_populates="support_request", cascade="all, delete-orphan")


class FollowUpReminder(Base):
    __tablename__ = "follow_up_reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    support_request_id: Mapped[int] = mapped_column(
        ForeignKey("support_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    counsellor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counsellors.id", ondelete="SET NULL"), nullable=True, index=True
    )
    reminder_type: Mapped[str] = mapped_column(String(32), nullable=False)  # day_3, day_7, adviser_scheduled
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False, index=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    support_request = relationship("SupportRequest", back_populates="followups")


class CaseActivityHistory(Base):
    __tablename__ = "case_activity_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    support_request_id: Mapped[int] = mapped_column(
        ForeignKey("support_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_role: Mapped[str] = mapped_column(String(24), nullable=False)
    action_type: Mapped[str] = mapped_column(String(48), nullable=False)
    previous_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    new_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    message_en: Mapped[str] = mapped_column(Text, nullable=False)
    message_hi: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    support_request = relationship("SupportRequest", back_populates="activities")


class CounsellorNote(Base):
    """Strictly restricted counsellor-only notes separated from student-visible case activity."""

    __tablename__ = "counsellor_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    support_request_id: Mapped[int] = mapped_column(
        ForeignKey("support_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    counsellor_id: Mapped[int] = mapped_column(
        ForeignKey("counsellors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    support_request = relationship("SupportRequest", back_populates="counsellor_notes")


class InAppNotification(Base):
    __tablename__ = "in_app_notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(180), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(220), nullable=False)
    body_en: Mapped[str] = mapped_column(Text, nullable=False)
    body_hi: Mapped[str] = mapped_column(Text, nullable=False)
    link_path: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
