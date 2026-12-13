from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import CaseStatus, ContactMethod, MirrorChoice, SupportCategory


class ObservationPoint(BaseModel):
    period_index: int
    period_label: str
    period_start: datetime
    period_end: datetime
    attendance_pct: float
    lms_active_days: int
    lms_sessions: int
    assignments_due: int
    assignments_submitted: int
    assignments_missed: int
    participation_score: float


class BaselineSummary(BaseModel):
    baseline_attendance_pct: float
    baseline_lms_days: float
    baseline_missed_assignments: float
    baseline_participation_score: float
    observation_count: int
    confidence_level: str
    updated_at: datetime


class ExplainabilitySummary(BaseModel):
    warning_level: int
    level_label: str
    summary_en: str
    summary_hi: str
    what_changed: str
    normal_pattern: str
    current_pattern: str
    duration_text: str
    why_initiated: str
    contributing_indicators: List[Dict[str, Any]]
    detected_at: datetime


class MirrorNotificationOut(BaseModel):
    id: int
    title_en: str
    title_hi: str
    message_en: str
    message_hi: str
    evidence: List[Dict[str, Any]]
    status: str
    snoozed_until: Optional[datetime] = None
    created_at: datetime


class MirrorRespondRequest(BaseModel):
    choice: MirrorChoice
    note: Optional[str] = Field(None, max_length=1500)
    snooze_days: int = Field(7, ge=1, le=14)


class ConsentOut(BaseModel):
    engagement_analytics_enabled: bool
    mirror_checkins_enabled: bool
    share_baseline_with_adviser: bool
    share_signals_with_adviser: bool
    allow_followup_reminders: bool
    consent_version: str
    consent_reference: str
    updated_at: datetime


class ConsentUpdateRequest(BaseModel):
    engagement_analytics_enabled: Optional[bool] = None
    mirror_checkins_enabled: Optional[bool] = None
    share_baseline_with_adviser: Optional[bool] = None
    share_signals_with_adviser: Optional[bool] = None
    allow_followup_reminders: Optional[bool] = None


class StudentDashboardResponse(BaseModel):
    student_name: str
    first_name: str
    student_code: str
    department_name: str
    department_name_hi: str
    academic_year: str
    program_name: str
    current_metrics: Dict[str, Any]
    baseline: Optional[BaselineSummary] = None
    observations: List[ObservationPoint]
    active_mirror: Optional[MirrorNotificationOut] = None
    active_cases_count: int
    unread_notifications_count: int
    consent: ConsentOut


class MyPatternResponse(BaseModel):
    baseline: Optional[BaselineSummary] = None
    observations: List[ObservationPoint]
    latest_explanation: Optional[ExplainabilitySummary] = None
    disclaimer_en: str
    disclaimer_hi: str


class SupportRequestCreate(BaseModel):
    category: SupportCategory
    what_happened: str = Field(..., min_length=5, max_length=3000)
    preferred_support_type: str = Field(..., min_length=2, max_length=120)
    preferred_contact_method: ContactMethod
    availability: str = Field(..., min_length=2, max_length=200)
    share_engagement_summary: bool = False
    share_baseline_comparison: bool = False
    share_explainable_signals: bool = False
    consent_confirmed: bool
    student_approved_summary: str = Field(..., min_length=5, max_length=3500)
    mirror_notification_id: Optional[int] = None
    urgent_attention_requested: bool = False


class CaseTimelineEntry(BaseModel):
    id: int
    actor_role: str
    action_type: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    message_en: str
    message_hi: str
    created_at: datetime


class FollowUpReminderOut(BaseModel):
    id: int
    reminder_type: str
    due_at: datetime
    status: str
    note: Optional[str] = None


class SupportRequestOut(BaseModel):
    id: int
    case_number: str
    category: str
    status: str
    priority: str
    preferred_support_type: str
    preferred_contact_method: str
    availability: str
    student_approved_summary: str
    share_engagement_summary: bool
    share_baseline_comparison: bool
    share_explainable_signals: bool
    consent_reference: str
    assigned_adviser_name: Optional[str] = None
    assigned_adviser_title: Optional[str] = None
    assigned_adviser_office: Optional[str] = None
    is_worsening_reported: bool
    servicenow_number: Optional[str] = None
    servicenow_mode: str
    servicenow_sync_status: str
    appointment_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    timeline: List[CaseTimelineEntry] = []
    followups: List[FollowUpReminderOut] = []


class WorseningUpdateRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1500)


class NotificationOut(BaseModel):
    id: int
    title_en: str
    title_hi: str
    body_en: str
    body_hi: str
    link_path: Optional[str] = None
    is_read: bool
    created_at: datetime
