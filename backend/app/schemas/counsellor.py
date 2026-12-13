from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import CasePriority, CaseStatus
from app.schemas.student import (
    BaselineSummary,
    CaseTimelineEntry,
    ExplainabilitySummary,
    FollowUpReminderOut,
    ObservationPoint,
)


class CounsellorCaseSummary(BaseModel):
    id: int
    case_number: str
    student_code: str
    student_name: str
    department_name: str
    academic_year: str
    category: str
    status: str
    priority: str
    assigned_counsellor_id: Optional[int] = None
    assigned_adviser_name: Optional[str] = None
    is_worsening_reported: bool
    servicenow_number: Optional[str] = None
    servicenow_mode: str
    created_at: datetime
    updated_at: datetime


class CounsellorDashboardResponse(BaseModel):
    adviser_name: str
    adviser_title: str
    is_available: bool
    stats: Dict[str, int]
    recent_cases: List[CounsellorCaseSummary]
    due_followups_count: int
    unread_notifications_count: int


class CounsellorNoteOut(BaseModel):
    id: int
    counsellor_id: int
    author_name: str
    note_text: str
    created_at: datetime


class CounsellorNoteCreate(BaseModel):
    note_text: str = Field(..., min_length=2, max_length=2500)


class CounsellorCaseDetail(BaseModel):
    id: int
    case_number: str
    student_code: str
    student_name: str
    student_email: str
    department_name: str
    academic_year: str
    program_name: str
    category: str
    status: str
    priority: str
    preferred_support_type: str
    preferred_contact_method: str
    availability: str
    student_approved_summary: str
    consent_reference: str
    share_engagement_summary: bool
    share_baseline_comparison: bool
    share_explainable_signals: bool
    is_worsening_reported: bool
    assigned_counsellor_id: Optional[int] = None
    assigned_adviser_name: Optional[str] = None
    servicenow_sys_id: Optional[str] = None
    servicenow_number: Optional[str] = None
    servicenow_mode: str
    servicenow_sync_status: str
    servicenow_payload: Dict[str, Any] = {}
    appointment_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    # Consent-gated analytics sections (None unless student explicitly approved sharing)
    engagement_observations: Optional[List[ObservationPoint]] = None
    baseline: Optional[BaselineSummary] = None
    explainability: Optional[ExplainabilitySummary] = None
    timeline: List[CaseTimelineEntry] = []
    followups: List[FollowUpReminderOut] = []
    private_notes: List[CounsellorNoteOut] = []


class CaseActionRequest(BaseModel):
    action: str = Field(
        ...,
        pattern="^(accept|mark_contacted|schedule_appointment|add_followup|update_status|mark_supported|close)$",
    )
    new_status: Optional[CaseStatus] = None
    priority: Optional[CasePriority] = None
    appointment_at: Optional[datetime] = None
    followup_due_at: Optional[datetime] = None
    followup_note: Optional[str] = Field(None, max_length=500)
    message_to_student_en: Optional[str] = Field(None, max_length=600)
    message_to_student_hi: Optional[str] = Field(None, max_length=600)


class CounsellorFollowUpRow(BaseModel):
    id: int
    support_request_id: int
    case_number: str
    student_name: str
    student_code: str
    reminder_type: str
    due_at: datetime
    status: str
    note: Optional[str] = None


class FollowUpUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|sent|completed|cancelled)$")
    note: Optional[str] = Field(None, max_length=500)


class DepartmentTrendItem(BaseModel):
    cohort_label: str
    student_count: int
    avg_attendance_pct: float
    avg_lms_days: float
    active_support_requests: int


class AggregateInsightsResponse(BaseModel):
    min_cohort_threshold: int
    privacy_note_en: str
    privacy_note_hi: str
    by_department: List[DepartmentTrendItem]
    by_academic_year: List[DepartmentTrendItem]
    suppressed_cohorts_count: int


class CounsellorProfileUpdate(BaseModel):
    is_available: Optional[bool] = None
    max_active_cases: Optional[int] = Field(None, ge=1, le=50)
    preferred_language: Optional[str] = Field(None, pattern="^(en|hi)$")
    voice_input_enabled: Optional[bool] = None
