from datetime import datetime, timedelta, timezone
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.analytics.pipeline import recompute_student_analytics
from app.core.constants import CasePriority, CaseStatus, MirrorChoice, MirrorStatus, UserRole
from app.database.session import get_db
from app.integrations.servicenow import ServiceNowAdapter
from app.models.engagement import (
    AnomalyDetection,
    CheckInResponse,
    EngagementObservation,
    ExplainabilityRecord,
    MirrorNotification,
    PersonalBaseline,
)
from app.models.support import CaseActivityHistory, InAppNotification, SupportRequest
from app.models.users import ConsentRecord, Student, User
from app.schemas.student import (
    BaselineSummary,
    CaseTimelineEntry,
    ConsentOut,
    ConsentUpdateRequest,
    ExplainabilitySummary,
    FollowUpReminderOut,
    MirrorNotificationOut,
    MirrorRespondRequest,
    MyPatternResponse,
    NotificationOut,
    ObservationPoint,
    StudentDashboardResponse,
    SupportRequestCreate,
    SupportRequestOut,
    WorseningUpdateRequest,
)
from app.security.dependencies import require_student
from app.services.audit_service import create_in_app_notification, record_audit_log
from app.services.support_service import create_student_support_request

router = APIRouter(prefix="/student", tags=["Student"])


def _get_or_create_consent(db: Session, student: Student) -> ConsentRecord:
    consent = db.query(ConsentRecord).filter(ConsentRecord.student_id == student.id).first()
    if not consent:
        consent = ConsentRecord(
            student_id=student.id,
            consent_reference=f"CNS-{student.student_code}-{uuid.uuid4().hex[:6].upper()}",
        )
        db.add(consent)
        db.commit()
        db.refresh(consent)
    return consent


def _get_active_mirror(db: Session, student_id: int) -> Optional[MirrorNotification]:
    now = datetime.now(timezone.utc)
    mirrors = (
        db.query(MirrorNotification)
        .filter(MirrorNotification.student_id == student_id)
        .order_by(MirrorNotification.created_at.desc())
        .all()
    )
    for m in mirrors:
        if m.status == MirrorStatus.ACTIVE.value:
            return m
        if m.status == MirrorStatus.SNOOZED.value and m.snoozed_until:
            snooze_dt = m.snoozed_until
            if snooze_dt.tzinfo is None:
                snooze_dt = snooze_dt.replace(tzinfo=timezone.utc)
            if snooze_dt <= now:
                m.status = MirrorStatus.ACTIVE.value
                db.commit()
                return m
    return None


def _serialize_mirror(m: MirrorNotification) -> MirrorNotificationOut:
    return MirrorNotificationOut(
        id=m.id,
        title_en=m.title_en,
        title_hi=m.title_hi,
        message_en=m.message_en,
        message_hi=m.message_hi,
        evidence=m.evidence_json or [],
        status=m.status,
        snoozed_until=m.snoozed_until,
        created_at=m.created_at,
    )


def _serialize_support_request(sr: SupportRequest) -> SupportRequestOut:
    adviser_name = None
    adviser_title = None
    adviser_office = None
    if sr.assigned_counsellor and sr.assigned_counsellor.user:
        adviser_name = sr.assigned_counsellor.user.full_name
        adviser_title = sr.assigned_counsellor.title
        adviser_office = sr.assigned_counsellor.office_location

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

    return SupportRequestOut(
        id=sr.id,
        case_number=sr.case_number,
        category=sr.category,
        status=sr.status,
        priority=sr.priority,
        preferred_support_type=sr.preferred_support_type,
        preferred_contact_method=sr.preferred_contact_method,
        availability=sr.availability,
        student_approved_summary=sr.student_approved_summary,
        share_engagement_summary=sr.share_engagement_summary,
        share_baseline_comparison=sr.share_baseline_comparison,
        share_explainable_signals=sr.share_explainable_signals,
        consent_reference=sr.consent_reference,
        assigned_adviser_name=adviser_name,
        assigned_adviser_title=adviser_title,
        assigned_adviser_office=adviser_office,
        is_worsening_reported=sr.is_worsening_reported,
        servicenow_number=sr.servicenow_number,
        servicenow_mode=sr.servicenow_mode,
        servicenow_sync_status=sr.servicenow_sync_status,
        appointment_at=sr.appointment_at,
        created_at=sr.created_at,
        updated_at=sr.updated_at,
        timeline=timeline,
        followups=followups,
    )


@router.get("/dashboard", response_model=StudentDashboardResponse)
def get_student_dashboard(
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentDashboardResponse:
    user, student = auth
    consent = _get_or_create_consent(db, student)

    observations = (
        db.query(EngagementObservation)
        .filter(EngagementObservation.student_id == student.id)
        .order_by(EngagementObservation.period_index.asc())
        .all()
    )
    baseline = db.query(PersonalBaseline).filter(PersonalBaseline.student_id == student.id).first()
    active_mirror = _get_active_mirror(db, student.id) if consent.mirror_checkins_enabled else None

    latest = observations[-1] if observations else None
    recent_2 = observations[-2:] if len(observations) >= 2 else observations[-1:]
    recent_missed = sum(o.assignments_missed for o in recent_2)
    recent_submitted = sum(o.assignments_submitted for o in recent_2)
    recent_due = sum(o.assignments_due for o in recent_2)

    active_cases_count = (
        db.query(SupportRequest)
        .filter(SupportRequest.student_id == student.id, SupportRequest.status != CaseStatus.CLOSED.value)
        .count()
    )
    unread_notifs = (
        db.query(InAppNotification)
        .filter(InAppNotification.user_id == user.id, InAppNotification.is_read.is_(False))
        .count()
    )

    current_metrics = {
        "attendance_pct": round(latest.attendance_pct, 1) if latest else 0.0,
        "lms_active_days": latest.lms_active_days if latest else 0,
        "assignments_submitted_recent": recent_submitted,
        "assignments_due_recent": recent_due,
        "assignments_missed_recent": recent_missed,
        "participation_score": round(latest.participation_score, 1) if latest else 0.0,
    }

    return StudentDashboardResponse(
        student_name=user.full_name,
        first_name=user.full_name.split()[0],
        student_code=student.student_code,
        department_name=student.department.name if student.department else "University",
        department_name_hi=student.department.name_hi if student.department else "विश्वविद्यालय",
        academic_year=student.academic_year,
        program_name=student.program_name,
        current_metrics=current_metrics,
        baseline=BaselineSummary(
            baseline_attendance_pct=baseline.baseline_attendance_pct,
            baseline_lms_days=baseline.baseline_lms_days,
            baseline_missed_assignments=baseline.baseline_missed_assignments,
            baseline_participation_score=baseline.baseline_participation_score,
            observation_count=baseline.observation_count,
            confidence_level=baseline.confidence_level,
            updated_at=baseline.updated_at,
        )
        if baseline
        else None,
        observations=[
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
            for o in observations
        ],
        active_mirror=_serialize_mirror(active_mirror) if active_mirror else None,
        active_cases_count=active_cases_count,
        unread_notifications_count=unread_notifs,
        consent=ConsentOut(
            engagement_analytics_enabled=consent.engagement_analytics_enabled,
            mirror_checkins_enabled=consent.mirror_checkins_enabled,
            share_baseline_with_adviser=consent.share_baseline_with_adviser,
            share_signals_with_adviser=consent.share_signals_with_adviser,
            allow_followup_reminders=consent.allow_followup_reminders,
            consent_version=consent.consent_version,
            consent_reference=consent.consent_reference,
            updated_at=consent.updated_at,
        ),
    )


@router.get("/my-pattern", response_model=MyPatternResponse)
def get_my_pattern(
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> MyPatternResponse:
    _, student = auth
    observations = (
        db.query(EngagementObservation)
        .filter(EngagementObservation.student_id == student.id)
        .order_by(EngagementObservation.period_index.asc())
        .all()
    )
    baseline = db.query(PersonalBaseline).filter(PersonalBaseline.student_id == student.id).first()
    latest_det = (
        db.query(AnomalyDetection)
        .filter(AnomalyDetection.student_id == student.id)
        .order_by(AnomalyDetection.detected_at.desc())
        .first()
    )
    explanation = None
    if latest_det and latest_det.explainability:
        exp = latest_det.explainability
        explanation = ExplainabilitySummary(
            warning_level=latest_det.warning_level,
            level_label=latest_det.level_label,
            summary_en=exp.summary_en,
            summary_hi=exp.summary_hi,
            what_changed=exp.what_changed,
            normal_pattern=exp.normal_pattern,
            current_pattern=exp.current_pattern,
            duration_text=exp.duration_text,
            why_initiated=exp.why_initiated,
            contributing_indicators=exp.contributing_indicators_json or [],
            detected_at=latest_det.detected_at,
        )

    return MyPatternResponse(
        baseline=BaselineSummary(
            baseline_attendance_pct=baseline.baseline_attendance_pct,
            baseline_lms_days=baseline.baseline_lms_days,
            baseline_missed_assignments=baseline.baseline_missed_assignments,
            baseline_participation_score=baseline.baseline_participation_score,
            observation_count=baseline.observation_count,
            confidence_level=baseline.confidence_level,
            updated_at=baseline.updated_at,
        )
        if baseline
        else None,
        observations=[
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
            for o in observations
        ],
        latest_explanation=explanation,
        disclaimer_en=(
            "Changes in academic routine do not prove a wellbeing or mental-health issue. "
            "BEACON compares your recent activity only with your own personal history, never against other students."
        ),
        disclaimer_hi=(
            "पढ़ाई की दिनचर्या में बदलाव किसी मानसिक स्वास्थ्य समस्या का प्रमाण नहीं है। "
            "BEACON आपकी हाल की गतिविधि की तुलना केवल आपके अपने पिछले पैटर्न से करता है, अन्य छात्रों से नहीं।"
        ),
    )


@router.get("/mirror", response_model=Optional[MirrorNotificationOut])
def get_current_mirror(
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> Optional[MirrorNotificationOut]:
    _, student = auth
    consent = _get_or_create_consent(db, student)
    if not consent.mirror_checkins_enabled:
        return None
    mirror = _get_active_mirror(db, student.id)
    return _serialize_mirror(mirror) if mirror else None


@router.post("/mirror/{notification_id}/respond", response_model=MirrorNotificationOut)
def respond_to_mirror(
    notification_id: int,
    payload: MirrorRespondRequest,
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> MirrorNotificationOut:
    user, student = auth
    mirror = (
        db.query(MirrorNotification)
        .filter(MirrorNotification.id == notification_id, MirrorNotification.student_id == student.id)
        .first()
    )
    if not mirror:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mirror check-in not found.")

    now = datetime.now(timezone.utc)
    if payload.choice == MirrorChoice.NOT_NOW:
        # Non-judgemental snooze: NO alert is ever sent to staff
        mirror.status = MirrorStatus.SNOOZED.value
        mirror.snoozed_until = now + timedelta(days=payload.snooze_days)
    elif payload.choice == MirrorChoice.JUST_FOR_ME:
        # Private self-help choice: NO support case created, NO personal signals shared
        mirror.status = MirrorStatus.RESPONDED.value
    elif payload.choice == MirrorChoice.TALK_TO_SOMEONE:
        # Student intends to open guided support request; keep active until request submitted or mark responded
        mirror.status = MirrorStatus.RESPONDED.value

    mirror.updated_at = now
    db.add(
        CheckInResponse(
            notification_id=mirror.id,
            student_id=student.id,
            choice=payload.choice.value,
            note=payload.note,
            snooze_days=payload.snooze_days if payload.choice == MirrorChoice.NOT_NOW else None,
        )
    )
    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.STUDENT.value,
        action=f"mirror_choice_{payload.choice.value}",
        resource_type="mirror_notification",
        resource_id=str(mirror.id),
        details={"staff_notified": False},
    )
    db.commit()
    db.refresh(mirror)
    return _serialize_mirror(mirror)


@router.get("/consent", response_model=ConsentOut)
def get_consent(
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> ConsentOut:
    _, student = auth
    consent = _get_or_create_consent(db, student)
    return ConsentOut(
        engagement_analytics_enabled=consent.engagement_analytics_enabled,
        mirror_checkins_enabled=consent.mirror_checkins_enabled,
        share_baseline_with_adviser=consent.share_baseline_with_adviser,
        share_signals_with_adviser=consent.share_signals_with_adviser,
        allow_followup_reminders=consent.allow_followup_reminders,
        consent_version=consent.consent_version,
        consent_reference=consent.consent_reference,
        updated_at=consent.updated_at,
    )


@router.put("/consent", response_model=ConsentOut)
def update_consent(
    payload: ConsentUpdateRequest,
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> ConsentOut:
    user, student = auth
    consent = _get_or_create_consent(db, student)
    if payload.engagement_analytics_enabled is not None:
        consent.engagement_analytics_enabled = payload.engagement_analytics_enabled
    if payload.mirror_checkins_enabled is not None:
        consent.mirror_checkins_enabled = payload.mirror_checkins_enabled
    if payload.share_baseline_with_adviser is not None:
        consent.share_baseline_with_adviser = payload.share_baseline_with_adviser
    if payload.share_signals_with_adviser is not None:
        consent.share_signals_with_adviser = payload.share_signals_with_adviser
    if payload.allow_followup_reminders is not None:
        consent.allow_followup_reminders = payload.allow_followup_reminders

    consent.consent_reference = f"CNS-{student.student_code}-{uuid.uuid4().hex[:6].upper()}"
    consent.updated_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.STUDENT.value,
        action="consent_updated",
        resource_type="consent_record",
        resource_id=str(consent.id),
        details={"consent_reference": consent.consent_reference},
    )
    db.commit()
    db.refresh(consent)

    if consent.engagement_analytics_enabled:
        recompute_student_analytics(db, student, create_mirror_if_needed=False)
        db.commit()

    return ConsentOut(
        engagement_analytics_enabled=consent.engagement_analytics_enabled,
        mirror_checkins_enabled=consent.mirror_checkins_enabled,
        share_baseline_with_adviser=consent.share_baseline_with_adviser,
        share_signals_with_adviser=consent.share_signals_with_adviser,
        allow_followup_reminders=consent.allow_followup_reminders,
        consent_version=consent.consent_version,
        consent_reference=consent.consent_reference,
        updated_at=consent.updated_at,
    )


@router.post("/support-requests", response_model=SupportRequestOut, status_code=status.HTTP_201_CREATED)
def submit_support_request(
    payload: SupportRequestCreate,
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> SupportRequestOut:
    user, student = auth
    sr = create_student_support_request(db, user=user, student=student, payload=payload)
    return _serialize_support_request(sr)


@router.get("/support-requests", response_model=List[SupportRequestOut])
def list_my_support_requests(
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> List[SupportRequestOut]:
    _, student = auth
    requests = (
        db.query(SupportRequest)
        .filter(SupportRequest.student_id == student.id)
        .order_by(SupportRequest.created_at.desc())
        .all()
    )
    return [_serialize_support_request(r) for r in requests]


@router.get("/support-requests/{request_id}", response_model=SupportRequestOut)
def get_my_support_request(
    request_id: int,
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> SupportRequestOut:
    _, student = auth
    sr = db.query(SupportRequest).filter(SupportRequest.id == request_id).first()
    if not sr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Support request not found.")
    if sr.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorised to view another student's support request.",
        )
    return _serialize_support_request(sr)


@router.post("/support-requests/{request_id}/worsening", response_model=SupportRequestOut)
def report_situation_worsening(
    request_id: int,
    payload: WorseningUpdateRequest,
    auth: tuple[User, Student] = Depends(require_student),
    db: Session = Depends(get_db),
) -> SupportRequestOut:
    user, student = auth
    sr = db.query(SupportRequest).filter(SupportRequest.id == request_id).first()
    if not sr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Support request not found.")
    if sr.student_id != student.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised.")

    now = datetime.now(timezone.utc)
    sr.is_worsening_reported = True
    sr.priority = CasePriority.URGENT_HUMAN_REVIEW.value
    sr.updated_at = now

    sn_adapter = ServiceNowAdapter()
    sn_res = sn_adapter.update_wellbeing_case(
        sys_id=sr.servicenow_sys_id,
        sn_number=sr.servicenow_number,
        case_status=sr.status,
        priority=sr.priority,
        assigned_adviser_name=(
            sr.assigned_counsellor.user.full_name if sr.assigned_counsellor and sr.assigned_counsellor.user else None
        ),
        follow_up_date=None,
    )
    sr.servicenow_mode = sn_res.mode
    sr.servicenow_sync_status = sn_res.sync_status

    db.add(
        CaseActivityHistory(
            support_request_id=sr.id,
            actor_user_id=user.id,
            actor_role=UserRole.STUDENT.value,
            action_type="worsening_reported",
            previous_status=sr.status,
            new_status=sr.status,
            message_en=f"Student requested priority human attention: {payload.reason}",
            message_hi=f"छात्र ने प्राथमिकता मानव सहायता का अनुरोध किया: {payload.reason}",
            created_at=now,
        )
    )

    if sr.assigned_counsellor:
        create_in_app_notification(
            db,
            user_id=sr.assigned_counsellor.user_id,
            title_en=f"Priority Human Attention Requested ({sr.case_number})",
            title_hi=f"प्राथमिकता मानव सहायता अनुरोध ({sr.case_number})",
            body_en=f"{user.full_name} indicated their situation has worsened and requested prompt human contact.",
            body_hi=f"{user.full_name} ने सूचित किया है कि स्थिति कठिन हो रही है और शीघ्र संपर्क का अनुरोध किया है।",
            link_path=f"/counsellor/cases/{sr.id}",
        )

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.STUDENT.value,
        action="student_reported_worsening",
        resource_type="support_request",
        resource_id=str(sr.id),
        details={"priority": sr.priority},
    )
    db.commit()
    db.refresh(sr)
    return _serialize_support_request(sr)


@router.get("/notifications", response_model=List[NotificationOut])
def get_student_notifications(
    auth: tuple[User, Student] = Depends(require_student),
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
def mark_student_notification_read(
    notification_id: int,
    auth: tuple[User, Student] = Depends(require_student),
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
