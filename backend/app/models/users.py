from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(160), nullable=False)
    support_email: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    students = relationship("Student", back_populates="department")
    counsellors = relationship("Counsellor", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    institutional_id: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(140), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    voice_input_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sso_subject: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    student_profile = relationship("Student", back_populates="user", uselist=False)
    counsellor_profile = relationship("Counsellor", back_populates="user", uselist=False)


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    student_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False, index=True)
    academic_year: Mapped[str] = mapped_column(String(32), nullable=False)
    program_name: Mapped[str] = mapped_column(String(120), nullable=False)
    campus_residence: Mapped[str] = mapped_column(String(80), default="University Campus", nullable=False)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="student_profile")
    department = relationship("Department", back_populates="students")
    consent_record = relationship("ConsentRecord", back_populates="student", uselist=False)
    observations = relationship("EngagementObservation", back_populates="student", cascade="all, delete-orphan")
    baseline = relationship("PersonalBaseline", back_populates="student", uselist=False)
    detections = relationship("AnomalyDetection", back_populates="student", cascade="all, delete-orphan")
    mirror_notifications = relationship("MirrorNotification", back_populates="student", cascade="all, delete-orphan")
    support_requests = relationship("SupportRequest", back_populates="student", cascade="all, delete-orphan")


class Counsellor(Base):
    __tablename__ = "counsellors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    staff_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    specialization: Mapped[str] = mapped_column(String(160), nullable=False)
    languages_spoken: Mapped[str] = mapped_column(String(80), default="English, Hindi", nullable=False)
    max_active_cases: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    office_location: Mapped[str] = mapped_column(String(120), default="Student Wellbeing Centre, Block B", nullable=False)

    user = relationship("User", back_populates="counsellor_profile")
    department = relationship("Department", back_populates="counsellors")
    assigned_requests = relationship("SupportRequest", back_populates="assigned_counsellor")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    engagement_analytics_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    mirror_checkins_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    share_baseline_with_adviser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    share_signals_with_adviser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_followup_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    consent_version: Mapped[str] = mapped_column(String(24), default="v1.0", nullable=False)
    consent_reference: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student = relationship("Student", back_populates="consent_record")
