from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EngagementObservation(Base):
    __tablename__ = "engagement_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    period_index: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    period_label: Mapped[str] = mapped_column(String(32), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attendance_pct: Mapped[float] = mapped_column(Float, nullable=False)
    lms_active_days: Mapped[int] = mapped_column(Integer, nullable=False)
    lms_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    assignments_due: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    assignments_submitted: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    assignments_missed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    late_submissions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    participation_score: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    student = relationship("Student", back_populates="observations")


class PersonalBaseline(Base):
    __tablename__ = "personal_baselines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    baseline_attendance_pct: Mapped[float] = mapped_column(Float, nullable=False)
    attendance_std: Mapped[float] = mapped_column(Float, default=4.0, nullable=False)
    baseline_lms_days: Mapped[float] = mapped_column(Float, nullable=False)
    lms_std: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)
    baseline_missed_assignments: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    baseline_participation_score: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    observation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(24), default="learning", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="baseline")


class AnomalyDetection(Base):
    __tablename__ = "anomaly_detections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    observation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("engagement_observations.id", ondelete="SET NULL"), nullable=True
    )
    warning_level: Mapped[int] = mapped_column(Integer, default=0, nullable=False, index=True)
    level_label: Mapped[str] = mapped_column(String(48), nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    isolation_forest_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    persistent_periods: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    indicators_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    baseline_confidence: Mapped[str] = mapped_column(String(24), default="provisional", nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    student = relationship("Student", back_populates="detections")
    explainability = relationship("ExplainabilityRecord", back_populates="detection", uselist=False)


class ExplainabilityRecord(Base):
    __tablename__ = "explainability_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    detection_id: Mapped[int] = mapped_column(
        ForeignKey("anomaly_detections.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    summary_hi: Mapped[str] = mapped_column(Text, nullable=False)
    what_changed: Mapped[str] = mapped_column(Text, nullable=False)
    normal_pattern: Mapped[str] = mapped_column(Text, nullable=False)
    current_pattern: Mapped[str] = mapped_column(Text, nullable=False)
    duration_text: Mapped[str] = mapped_column(String(160), nullable=False)
    contributing_indicators_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    why_initiated: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    detection = relationship("AnomalyDetection", back_populates="explainability")


class MirrorNotification(Base):
    __tablename__ = "mirror_notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    detection_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("anomaly_detections.id", ondelete="SET NULL"), nullable=True
    )
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(240), nullable=False)
    message_en: Mapped[str] = mapped_column(Text, nullable=False)
    message_hi: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False, index=True)
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="mirror_notifications")
    responses = relationship("CheckInResponse", back_populates="notification", cascade="all, delete-orphan")


class CheckInResponse(Base):
    __tablename__ = "check_in_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    notification_id: Mapped[int] = mapped_column(
        ForeignKey("mirror_notifications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    choice: Mapped[str] = mapped_column(String(32), nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    snooze_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    notification = relationship("MirrorNotification", back_populates="responses")
