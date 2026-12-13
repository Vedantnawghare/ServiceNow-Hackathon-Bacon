from collections import defaultdict
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import CaseStatus, UserRole
from app.database.session import get_db
from app.models.engagement import AnomalyDetection, EngagementObservation, PersonalBaseline
from app.models.support import CounsellorNote, FollowUpReminder, InAppNotification, SupportRequest
from app.models.users import Counsellor, Department, Student, User
from app.schemas.counsellor import (
    AggregateInsightsResponse,
    CaseActionRequest,
    CounsellorCaseDetail,
    CounsellorCaseSummary,
    CounsellorDashboardResponse,
    CounsellorFollowUpRow,
    CounsellorNoteCreate,
    CounsellorNoteOut,
    CounsellorProfileUpdate,
    DepartmentTrendItem,
    FollowUpUpdateRequest,
)
from app.schemas.student import (
    BaselineSummary,
    CaseTimelineEntry,
    ExplainabilitySummary,
    FollowUpReminderOut,
    NotificationOut,
    ObservationPoint,
)
from app.security.dependencies import require_counsellor
from app.services.audit_service import record_audit_log
from app.services.support_service import apply_counsellor_case_action

router = APIRouter(prefix="/counsellor", tags=["Counsellor"])


def _can_access_case(counsellor: Counsellor, sr: SupportRequest) -> bool:
    return sr.assigned_counsellor_id is None or sr.assigned_counsellor_id == counsellor.id


def _serialize_case_summary(sr: SupportRequest) -> CounsellorCaseSummary:
    return CounsellorCaseSummary(
        id=sr.id,
        case_number=sr.case_number,
        student_code=sr.student.student_code if sr.student else "UNKNOWN",
        student_name=sr.student.user.full_name if sr.student and sr.student.user else "Student",
        department_name=sr.department.name if sr.department else "General",
        academic_year=sr.student.academic_year if sr.student else "",
        category=sr.category,
        status=sr.status,
        priority=sr.priority,
        assigned_counsellor_id=sr.assigned_counsellor_id,
        assigned_adviser_name=(
            sr.assigned_counsellor.user.full_name if sr.assigned_counsellor and sr.assigned_counsellor.user else None
        ),
        is_worsening_reported=sr.is_worsening_reported,
        servicenow_number=sr.servicenow_number,
        servicenow_mode=sr.servicenow_mode,
        created_at=sr.created_at,
        updated_at=sr.updated_at,
    )


def _serialize_case_detail(db: Session, sr: SupportRequest) -> CounsellorCaseDetail:
    student = sr.student

    # Respect student's explicit sharing toggles on this request!
    observations_out = None
    if sr.share_engagement_summary and student:
        obs = (
            db.query(EngagementObservation)
            .filter(EngagementObservation.student_id == student.id)
            .order_by(EngagementObservation.period_index.asc())
            .all()
        )
        observations_out = [
            ObservationPoint(
                period_index=o.period_index,
                period_label=o.period_label,
                period_start=o.period_start,
                period_end=o.period_end,
                attendance_pct=o.attendance_pct,
                lms_active_days=o.lms_active_days,
                lms_sessions=o.lms_sessions,
                assignments_due=o.assignments_due,
                assignments_submitted=o.assignments_submitted,
                assignments_missed=o.assignments_missed,
                participation_score=o.participation_score,
            )
            for o in obs
        ]

    baseline_out = None
    if sr.share_baseline_comparison and student and student.baseline:
        b = student.baseline
        baseline_out = BaselineSummary(
            baseline_attendance_pct=b.baseline_attendance_pct,
            baseline_lms_days=b.baseline_lms_days,
            baseline_missed_assignments=b.baseline_missed_assignments,
            baseline_participation_score=b.baseline_participation_score,
            observation_count=b.observation_count,
            confidence_level=b.confidence_level,
            updated_at=b.updated_at,
        )

    explain_out = None
    if sr.share_explainable_signals and student:
        det = (
            db.query(AnomalyDetection)
            .filter(AnomalyDetection.student_id == student.id)
            .order_by(AnomalyDetection.detected_at.desc())
            .first()
        )
        if det and det.explainability:
            exp = det.explainability
            explain_out = ExplainabilitySummary(
                warning_level=det.warning_level,
                level_label=det.level_label,
                summary_en=exp.summary_en,
                summary_hi=exp.summary_hi,
                what_changed=exp.what_changed,
                normal_pattern=exp.normal_pattern,
                current_pattern=exp.current_pattern,
                duration_text=exp.duration_text,
                why_initiated=exp.why_initiated,
                contributing_indicators=exp.contributing_indicators_json or [],
                detected_at=det.detected_at,
            )

    notes_out = [
        CounsellorNoteOut(
            id=n.id,
            counsellor_id=n.counsellor_id,
            author_name=sr.assigned_counsellor.user.full_name if sr.assigned_counsellor and sr.assigned_counsellor.user else "Adviser",
            note_text=n.note_text,
            created_at=n.created_at,
        )
        for n in sorted(sr.counsellor_notes, key=lambda x: x.created_at, reverse=True)
    ]

    timeline = [
        CaseTimelineEntry(
            id=act.id,
            actor_role=act.actor_role,
            action_type=act.action_type,
            previous_status=act.previous_status,
            new_status=act.new_status,
            message_en=act.message_en,
            message_hi=act.message_hi,
            created_at=act.created_at,
        )
        for act in sorted(sr.activities, key=lambda a: a.created_at)
    ]

    followups = [
        FollowUpReminderOut(
            id=fu.id,
            reminder_type=fu.reminder_type,
            due_at=fu.due_at,
            status=fu.status,
            note=fu.note,
        )
        for fu in sorted(sr.followups, key=lambda f: f.due_at)
    ]

    return CounsellorCaseDetail(
        id=sr.id,
        case_number=sr.case_number,
        student_code=student.student_code if student else "",
        student_name=student.user.full_name if student and student.user else "Student",
        student_email=student.user.email if student and student.user else "",
        department_name=sr.department.name if sr.department else "General",
        academic_year=student.academic_year if student else "",
        program_name=student.program_name if student else "",
        category=sr.category,
        status=sr.status,
        priority=sr.priority,
        preferred_support_type=sr.preferred_support_type,
        preferred_contact_method=sr.preferred_contact_method,
        availability=sr.availability,
        student_approved_summary=sr.student_approved_summary,
        consent_reference=sr.consent_reference,
        share_engagement_summary=sr.share_engagement_summary,
        share_baseline_comparison=sr.share_baseline_comparison,
        share_explainable_signals=sr.share_explainable_signals,
        is_worsening_reported=sr.is_worsening_reported,
        assigned_counsellor_id=sr.assigned_counsellor_id,
        assigned_adviser_name=(
            sr.assigned_counsellor.user.full_name if sr.assigned_counsellor and sr.assigned_counsellor.user else None
        ),
        servicenow_sys_id=sr.servicenow_sys_id,
        servicenow_number=sr.servicenow_number,
        servicenow_mode=sr.servicenow_mode,
        servicenow_sync_status=sr.servicenow_sync_status,
        servicenow_payload=sr.servicenow_payload_json or {},
        appointment_at=sr.appointment_at,
        created_at=sr.created_at,
        updated_at=sr.updated_at,
        engagement_observations=observations_out,
        baseline=baseline_out,
        explainability=explain_out,
        timeline=timeline,
        followups=followups,
        private_notes=notes_out,
    )


@router.get("/dashboard", response_model=CounsellorDashboardResponse)
def get_counsellor_dashboard(
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> CounsellorDashboardResponse:
    user, counsellor = auth

    accessible_cases = (
        db.query(SupportRequest)
        .filter(
            or_(
                SupportRequest.assigned_counsellor_id == counsellor.id,
                SupportRequest.assigned_counsellor_id.is_(None),
            )
        )
        .order_by(SupportRequest.updated_at.desc())
        .all()
    )

    assigned = [c for c in accessible_cases if c.assigned_counsellor_id == counsellor.id and c.status != CaseStatus.CLOSED.value]
    new_requests = [
        c
        for c in accessible_cases
        if c.status in (CaseStatus.SUBMITTED.value, CaseStatus.ADVISER_ASSIGNED.value)
    ]
    awaiting_contact = [
        c
        for c in accessible_cases
        if c.status in (CaseStatus.ADVISER_ASSIGNED.value, CaseStatus.INITIAL_CONTACT_PENDING.value)
    ]
    completed = [c for c in accessible_cases if c.assigned_counsellor_id == counsellor.id and c.status == CaseStatus.CLOSED.value]

    due_followups = (
        db.query(FollowUpReminder)
        .filter(
            FollowUpReminder.counsellor_id == counsellor.id,
            FollowUpReminder.status == "pending",
        )
        .count()
    )

    unread_notifs = (
        db.query(InAppNotification)
        .filter(InAppNotification.user_id == user.id, InAppNotification.is_read.is_(False))
        .count()
    )

    return CounsellorDashboardResponse(
        adviser_name=user.full_name,
        adviser_title=counsellor.title,
        is_available=counsellor.is_available,
        stats={
            "assigned_cases": len(assigned),
            "new_requests": len(new_requests),
            "awaiting_contact": len(awaiting_contact),
            "followups_due": due_followups,
            "completed_requests": len(completed),
        },
        recent_cases=[_serialize_case_summary(c) for c in accessible_cases[:8]],
        due_followups_count=due_followups,
        unread_notifications_count=unread_notifs,
    )


@router.get("/cases", response_model=List[CounsellorCaseSummary])
def list_counsellor_cases(
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> List[CounsellorCaseSummary]:
    _, counsellor = auth

    query = db.query(SupportRequest).filter(
        or_(
            SupportRequest.assigned_counsellor_id == counsellor.id,
            SupportRequest.assigned_counsellor_id.is_(None),
        )
    )
    if status_filter and status_filter != "all":
        query = query.filter(SupportRequest.status == status_filter)
    if priority and priority != "all":
        query = query.filter(SupportRequest.priority == priority)
    if department_id:
        query = query.filter(SupportRequest.department_id == department_id)

    cases = query.order_by(SupportRequest.updated_at.desc()).all()

    if search and search.strip():
        q = search.strip().lower()
        cases = [
            c
            for c in cases
            if q in c.case_number.lower()
            or (c.student and q in c.student.student_code.lower())
            or (c.student and c.student.user and q in c.student.user.full_name.lower())
            or q in c.category.lower()
        ]

    return [_serialize_case_summary(c) for c in cases]


@router.get("/cases/{case_id}", response_model=CounsellorCaseDetail)
def get_counsellor_case_detail(
    case_id: int,
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> CounsellorCaseDetail:
    user, counsellor = auth
    sr = db.query(SupportRequest).filter(SupportRequest.id == case_id).first()
    if not sr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    if not _can_access_case(counsellor, sr):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorised to view a case assigned to another adviser.",
        )

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.COUNSELLOR.value,
        action="counsellor_viewed_case",
        resource_type="support_request",
        resource_id=str(sr.id),
    )
    db.commit()
    return _serialize_case_detail(db, sr)


@router.post("/cases/{case_id}/action", response_model=CounsellorCaseDetail)
def perform_case_action(
    case_id: int,
    payload: CaseActionRequest,
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> CounsellorCaseDetail:
    user, counsellor = auth
    sr = db.query(SupportRequest).filter(SupportRequest.id == case_id).first()
    if not sr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")

    updated = apply_counsellor_case_action(db, user=user, counsellor=counsellor, sr=sr, req=payload)
    return _serialize_case_detail(db, updated)


@router.post("/cases/{case_id}/notes", response_model=CounsellorNoteOut, status_code=status.HTTP_201_CREATED)
def add_private_counsellor_note(
    case_id: int,
    payload: CounsellorNoteCreate,
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> CounsellorNoteOut:
    user, counsellor = auth
    sr = db.query(SupportRequest).filter(SupportRequest.id == case_id).first()
    if not sr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    if not _can_access_case(counsellor, sr):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised for this case.")

    note = CounsellorNote(
        support_request_id=sr.id,
        counsellor_id=counsellor.id,
        note_text=payload.note_text.strip(),
    )
    db.add(note)
    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.COUNSELLOR.value,
        action="counsellor_added_private_note",
        resource_type="support_request",
        resource_id=str(sr.id),
    )
    db.commit()
    db.refresh(note)

    return CounsellorNoteOut(
        id=note.id,
        counsellor_id=note.counsellor_id,
        author_name=user.full_name,
        note_text=note.note_text,
        created_at=note.created_at,
    )


@router.get("/followups", response_model=List[CounsellorFollowUpRow])
def list_counsellor_followups(
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> List[CounsellorFollowUpRow]:
    _, counsellor = auth
    items = (
        db.query(FollowUpReminder)
        .filter(FollowUpReminder.counsellor_id == counsellor.id)
        .order_by(FollowUpReminder.due_at.asc())
        .all()
    )
    rows = []
    for fu in items:
        sr = fu.support_request
        student = sr.student if sr else None
        rows.append(
            CounsellorFollowUpRow(
                id=fu.id,
                support_request_id=fu.support_request_id,
                case_number=sr.case_number if sr else "",
                student_name=student.user.full_name if student and student.user else "Student",
                student_code=student.student_code if student else "",
                reminder_type=fu.reminder_type,
                due_at=fu.due_at,
                status=fu.status,
                note=fu.note,
            )
        )
    return rows


@router.patch("/followups/{followup_id}", response_model=FollowUpReminderOut)
def update_followup(
    followup_id: int,
    payload: FollowUpUpdateRequest,
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> FollowUpReminderOut:
    _, counsellor = auth
    fu = db.query(FollowUpReminder).filter(FollowUpReminder.id == followup_id).first()
    if not fu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
    if fu.counsellor_id != counsellor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised.")
    fu.status = payload.status
    if payload.note is not None:
        fu.note = payload.note
    db.commit()
    db.refresh(fu)
    return FollowUpReminderOut(
        id=fu.id,
        reminder_type=fu.reminder_type,
        due_at=fu.due_at,
        status=fu.status,
        note=fu.note,
    )


@router.get("/insights", response_model=AggregateInsightsResponse)
def get_anonymised_university_insights(
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> AggregateInsightsResponse:
    """
    Anonymised university-wide aggregate trends by department and academic year.
    Strictly suppresses any cohort below MIN_AGGREGATE_COHORT_SIZE to prevent re-identification.
    """
    settings = get_settings()
    threshold = settings.MIN_AGGREGATE_COHORT_SIZE

    students = db.query(Student).all()
    dept_groups = defaultdict(list)
    year_groups = defaultdict(list)

    for s in students:
        latest_obs = (
            db.query(EngagementObservation)
            .filter(EngagementObservation.student_id == s.id)
            .order_by(EngagementObservation.period_index.desc())
            .first()
        )
        active_reqs = (
            db.query(SupportRequest)
            .filter(SupportRequest.student_id == s.id, SupportRequest.status != CaseStatus.CLOSED.value)
            .count()
        )
        entry = (
            latest_obs.attendance_pct if latest_obs else 0.0,
            float(latest_obs.lms_active_days) if latest_obs else 0.0,
            active_reqs,
        )
        dept_label = s.department.name if s.department else "Other"
        dept_groups[dept_label].append(entry)
        year_groups[s.academic_year].append(entry)

    suppressed = 0
    by_department: List[DepartmentTrendItem] = []
    for label, entries in sorted(dept_groups.items()):
        if len(entries) < threshold:
            suppressed += 1
            continue
        by_department.append(
            DepartmentTrendItem(
                cohort_label=label,
                student_count=len(entries),
                avg_attendance_pct=round(sum(e[0] for e in entries) / len(entries), 1),
                avg_lms_days=round(sum(e[1] for e in entries) / len(entries), 1),
                active_support_requests=sum(e[2] for e in entries),
            )
        )

    by_year: List[DepartmentTrendItem] = []
    for label, entries in sorted(year_groups.items()):
        if len(entries) < threshold:
            suppressed += 1
            continue
        by_year.append(
            DepartmentTrendItem(
                cohort_label=label,
                student_count=len(entries),
                avg_attendance_pct=round(sum(e[0] for e in entries) / len(entries), 1),
                avg_lms_days=round(sum(e[1] for e in entries) / len(entries), 1),
                active_support_requests=sum(e[2] for e in entries),
            )
        )

    return AggregateInsightsResponse(
        min_cohort_threshold=threshold,
        privacy_note_en=(
            f"Cohorts with fewer than {threshold} students are automatically suppressed to protect student anonymity. "
            "Individual engagement signals are never visible here."
        ),
        privacy_note_hi=(
            f"छात्रों की गोपनीयता की रक्षा के लिए {threshold} से कम छात्रों वाले समूह स्वचालित रूप से छिपा दिए जाते हैं। "
            "यहाँ व्यक्तिगत गतिविधि संकेत कभी नहीं दिखाए जाते।"
        ),
        by_department=by_department,
        by_academic_year=by_year,
        suppressed_cohorts_count=suppressed,
    )


@router.get("/notifications", response_model=List[NotificationOut])
def get_counsellor_notifications(
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> List[NotificationOut]:
    user, _ = auth
    items = (
        db.query(InAppNotification)
        .filter(InAppNotification.user_id == user.id)
        .order_by(InAppNotification.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        NotificationOut(
            id=n.id,
            title_en=n.title_en,
            title_hi=n.title_hi,
            body_en=n.body_en,
            body_hi=n.body_hi,
            link_path=n.link_path,
            is_read=n.is_read,
            created_at=n.created_at,
        )
        for n in items
    ]


@router.post("/notifications/{notification_id}/read")
def mark_counsellor_notification_read(
    notification_id: int,
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> dict:
    user, _ = auth
    notif = (
        db.query(InAppNotification)
        .filter(InAppNotification.id == notification_id, InAppNotification.user_id == user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return {"status": "ok"}


@router.patch("/profile")
def update_counsellor_profile(
    payload: CounsellorProfileUpdate,
    auth: tuple[User, Counsellor] = Depends(require_counsellor),
    db: Session = Depends(get_db),
) -> dict:
    user, counsellor = auth
    if payload.is_available is not None:
        counsellor.is_available = payload.is_available
    if payload.max_active_cases is not None:
        counsellor.max_active_cases = payload.max_active_cases
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language
    if payload.voice_input_enabled is not None:
        user.voice_input_enabled = payload.voice_input_enabled
    db.commit()
    return {
        "is_available": counsellor.is_available,
        "max_active_cases": counsellor.max_active_cases,
        "preferred_language": user.preferred_language,
        "voice_input_enabled": user.voice_input_enabled,
    }
