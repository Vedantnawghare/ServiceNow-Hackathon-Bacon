from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.constants import (
    CasePriority,
    CaseStatus,
    MirrorStatus,
    UserRole,
)
from app.integrations.servicenow import ServiceNowAdapter
from app.models.engagement import AnomalyDetection, MirrorNotification
from app.models.support import (
    CaseActivityHistory,
    CounsellorNote,
    FollowUpReminder,
    SupportRequest,
)
from app.models.users import Counsellor, Student, User
from app.schemas.counsellor import CaseActionRequest
from app.schemas.student import SupportRequestCreate
from app.services.audit_service import create_in_app_notification, record_audit_log


def select_available_counsellor(db: Session) -> Optional[Counsellor]:
    """
    Capacity-aware adviser routing based on real configured availability
    and current active (non-closed) caseload in the database.
    Returns None if no counsellor has capacity available.
    """
    available = db.query(Counsellor).filter(Counsellor.is_available.is_(True)).all()
    candidates = []
    for c in available:
        active_count = (
            db.query(SupportRequest)
            .filter(
                SupportRequest.assigned_counsellor_id == c.id,
                SupportRequest.status != CaseStatus.CLOSED.value,
            )
            .count()
        )
        if active_count < c.max_active_cases:
            candidates.append((active_count, c.id, c))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1]))
    return candidates[0][2]


def create_student_support_request(
    db: Session,
    *,
    user: User,
    student: Student,
    payload: SupportRequestCreate,
) -> SupportRequest:
    if not payload.consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit sharing consent confirmation is required before submitting.",
        )

    now = datetime.now(timezone.utc)
    count_existing = db.query(SupportRequest).count()
    seq = 101 + count_existing
    case_number = f"BCN-{now.year}-{seq:04d}"
    consent_ref = f"CNS-{student.student_code}-{uuid.uuid4().hex[:6].upper()}"

    # Determine initial priority from student's explicit urgent request or persistent signal level
    priority = CasePriority.STANDARD.value
    if payload.urgent_attention_requested:
        priority = CasePriority.URGENT_HUMAN_REVIEW.value
    else:
        latest_det = (
            db.query(AnomalyDetection)
            .filter(AnomalyDetection.student_id == student.id)
            .order_by(AnomalyDetection.detected_at.desc())
            .first()
        )
        if latest_det and latest_det.warning_level >= 2 and payload.share_explainable_signals:
            priority = CasePriority.ELEVATED.value

    routed_counsellor = select_available_counsellor(db)
    initial_status = CaseStatus.ADVISER_ASSIGNED.value if routed_counsellor else CaseStatus.SUBMITTED.value
    adviser_name = routed_counsellor.user.full_name if routed_counsellor and routed_counsellor.user else None

    sn_adapter = ServiceNowAdapter()
    day3_due = now + timedelta(days=3)
    sn_payload = sn_adapter.build_table_payload(
        case_number=case_number,
        student_identifier=student.student_code,
        department_name=student.department.name if student.department else "General",
        support_category=payload.category.value,
        student_approved_summary=payload.student_approved_summary,
        preferred_contact_method=payload.preferred_contact_method.value,
        assigned_adviser_name=adviser_name,
        case_status=initial_status,
        priority=priority,
        created_at=now,
        follow_up_date=day3_due,
        consent_confirmation_ref=consent_ref,
    )
    sn_result = sn_adapter.create_wellbeing_case(sn_payload, sequence_hint=seq)

    sr = SupportRequest(
        case_number=case_number,
        student_id=student.id,
        assigned_counsellor_id=routed_counsellor.id if routed_counsellor else None,
        department_id=student.department_id,
        category=payload.category.value,
        what_happened=payload.what_happened,
        preferred_support_type=payload.preferred_support_type,
        preferred_contact_method=payload.preferred_contact_method.value,
        availability=payload.availability,
        share_engagement_summary=payload.share_engagement_summary,
        share_baseline_comparison=payload.share_baseline_comparison,
        share_explainable_signals=payload.share_explainable_signals,
        consent_confirmed=True,
        consent_reference=consent_ref,
        student_approved_summary=payload.student_approved_summary,
        status=initial_status,
        priority=priority,
        is_worsening_reported=payload.urgent_attention_requested,
        servicenow_sys_id=sn_result.sys_id,
        servicenow_number=sn_result.number,
        servicenow_mode=sn_result.mode,
        servicenow_sync_status=sn_result.sync_status,
        servicenow_payload_json=sn_result.payload,
        created_at=now,
        updated_at=now,
    )
    db.add(sr)
    db.flush()

    # Record initial case history timeline
    db.add(
        CaseActivityHistory(
            support_request_id=sr.id,
            actor_user_id=user.id,
            actor_role=UserRole.STUDENT.value,
            action_type="request_submitted",
            previous_status=None,
            new_status=CaseStatus.SUBMITTED.value,
            message_en="Support request submitted with your approved sharing preferences.",
            message_hi="आपकी स्वीकृत साझाकरण प्राथमिकताओं के साथ सहायता अनुरोध जमा किया गया।",
            created_at=now,
        )
    )

    if routed_counsellor:
        db.add(
            CaseActivityHistory(
                support_request_id=sr.id,
                actor_user_id=None,
                actor_role="system",
                action_type="adviser_routed",
                previous_status=CaseStatus.SUBMITTED.value,
                new_status=CaseStatus.ADVISER_ASSIGNED.value,
                message_en=f"Assigned to wellbeing adviser {adviser_name} via ServiceNow Flow ({sn_result.number}).",
                message_hi=f"ServiceNow फ़्लो ({sn_result.number}) के माध्यम से कल्याण सलाहकार {adviser_name} को सौंपा गया।",
                created_at=now,
            )
        )
        create_in_app_notification(
            db,
            user_id=routed_counsellor.user_id,
            title_en=f"New Support Case {case_number}",
            title_hi=f"नया सहायता मामला {case_number}",
            body_en=f"A student from {student.department.name} submitted a voluntary support request ({sn_result.number}).",
            body_hi=f"{student.department.name_hi} के एक छात्र ने स्वेच्छा से सहायता अनुरोध जमा किया है ({sn_result.number})।",
            link_path=f"/counsellor/cases/{sr.id}",
        )

    # Mark Mirror notification responded if linked
    if payload.mirror_notification_id:
        mirror = (
            db.query(MirrorNotification)
            .filter(
                MirrorNotification.id == payload.mirror_notification_id,
                MirrorNotification.student_id == student.id,
            )
            .first()
        )
        if mirror:
            mirror.status = MirrorStatus.RESPONDED.value

    # Schedule Day-3 and Day-7 follow-up reminders if consented
    allow_followups = student.consent_record.allow_followup_reminders if student.consent_record else True
    if allow_followups:
        db.add_all(
            [
                FollowUpReminder(
                    support_request_id=sr.id,
                    student_id=student.id,
                    counsellor_id=routed_counsellor.id if routed_counsellor else None,
                    reminder_type="day_3",
                    due_at=now + timedelta(days=3),
                    status="pending",
                    note="Automated Day-3 supportive check-in reminder.",
                ),
                FollowUpReminder(
                    support_request_id=sr.id,
                    student_id=student.id,
                    counsellor_id=routed_counsellor.id if routed_counsellor else None,
                    reminder_type="day_7",
                    due_at=now + timedelta(days=7),
                    status="pending",
                    note="Automated Day-7 follow-up continuity check.",
                ),
            ]
        )

    create_in_app_notification(
        db,
        user_id=user.id,
        title_en=f"Support Request {case_number} Created",
        title_hi=f"सहायता अनुरोध {case_number} बन गया है",
        body_en=(
            f"Your request is tracked in Never Wait Alone ({sn_result.number}). "
            + (f"{adviser_name} has been assigned." if adviser_name else "Awaiting adviser assignment.")
        ),
        body_hi=(
            f"आपका अनुरोध Never Wait Alone ({sn_result.number}) में दर्ज है। "
            + (f"{adviser_name} को नियुक्त किया गया है।" if adviser_name else "सलाहकार नियुक्ति की प्रतीक्षा में।")
        ),
        link_path=f"/student/cases/{sr.id}",
    )

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.STUDENT.value,
        action="support_request_created",
        resource_type="support_request",
        resource_id=str(sr.id),
        details={
            "case_number": case_number,
            "servicenow_mode": sn_result.mode,
            "servicenow_number": sn_result.number,
            "consent_reference": consent_ref,
        },
    )

    db.commit()
    db.refresh(sr)
    return sr


def apply_counsellor_case_action(
    db: Session,
    *,
    user: User,
    counsellor: Counsellor,
    sr: SupportRequest,
    req: CaseActionRequest,
) -> SupportRequest:
    # RBAC check: counsellor can only act on unassigned cases or cases assigned to them
    if sr.assigned_counsellor_id is not None and sr.assigned_counsellor_id != counsellor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorised to modify a case assigned to another adviser.",
        )

    now = datetime.now(timezone.utc)
    prev_status = sr.status
    new_status = prev_status
    msg_en = req.message_to_student_en
    msg_hi = req.message_to_student_hi

    if req.action == "accept":
        sr.assigned_counsellor_id = counsellor.id
        new_status = CaseStatus.INITIAL_CONTACT_PENDING.value
        msg_en = msg_en or f"{user.full_name} accepted your request and will reach out via your preferred channel."
        msg_hi = msg_hi or f"{user.full_name} ने आपका अनुरोध स्वीकार किया है और जल्द ही आपके पसंदीदा माध्यम से संपर्क करेंगे।"
    elif req.action == "mark_contacted":
        sr.assigned_counsellor_id = sr.assigned_counsellor_id or counsellor.id
        new_status = CaseStatus.SUPPORT_IN_PROGRESS.value
        msg_en = msg_en or f"{user.full_name} has initiated contact with you."
        msg_hi = msg_hi or f"{user.full_name} ने आपसे संपर्क प्रारंभ कर दिया है।"
    elif req.action == "schedule_appointment":
        if not req.appointment_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Appointment date/time is required when scheduling an appointment.",
            )
        sr.assigned_counsellor_id = sr.assigned_counsellor_id or counsellor.id
        sr.appointment_at = req.appointment_at
        new_status = CaseStatus.APPOINTMENT_SCHEDULED.value
        appt_str = req.appointment_at.strftime("%d %b %Y, %I:%M %p UTC")
        msg_en = msg_en or f"Appointment scheduled for {appt_str} with {user.full_name}."
        msg_hi = msg_hi or f"{user.full_name} के साथ {appt_str} पर मुलाकात निर्धारित की गई है।"
    elif req.action == "add_followup":
        if not req.followup_due_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Follow-up due date is required.",
            )
        db.add(
            FollowUpReminder(
                support_request_id=sr.id,
                student_id=sr.student_id,
                counsellor_id=counsellor.id,
                reminder_type="adviser_scheduled",
                due_at=req.followup_due_at,
                status="pending",
                note=req.followup_note or "Adviser-scheduled check-in.",
            )
        )
        msg_en = msg_en or f"A follow-up check-in was scheduled by {user.full_name}."
        msg_hi = msg_hi or f"{user.full_name} द्वारा एक फॉलो-अप जांच निर्धारित की गई है।"
    elif req.action == "update_status":
        if not req.new_status:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="new_status is required.")
        sr.assigned_counsellor_id = sr.assigned_counsellor_id or counsellor.id
        new_status = req.new_status.value
        msg_en = msg_en or f"Case status updated to {new_status.replace('_', ' ')}."
        msg_hi = msg_hi or f"मामले की स्थिति अपडेट की गई: {new_status.replace('_', ' ')}।"
    elif req.action == "mark_supported":
        sr.assigned_counsellor_id = sr.assigned_counsellor_id or counsellor.id
        new_status = CaseStatus.SUPPORT_IN_PROGRESS.value
        msg_en = msg_en or f"Ongoing wellbeing support is active with {user.full_name}."
        msg_hi = msg_hi or f"{user.full_name} के साथ आपका सहायता सत्र सक्रिय है।"
    elif req.action == "close":
        sr.assigned_counsellor_id = sr.assigned_counsellor_id or counsellor.id
        new_status = CaseStatus.CLOSED.value
        sr.closed_at = now
        msg_en = msg_en or "Support request marked complete and closed. You may reach out anytime again."
        msg_hi = msg_hi or "सहायता अनुरोध पूरा होकर बंद कर दिया गया है। आवश्यकता होने पर आप कभी भी पुनः संपर्क कर सकते हैं।"

    if req.priority:
        sr.priority = req.priority.value

    sr.status = new_status
    sr.updated_at = now

    # Sync transition to ServiceNow adapter
    sn_adapter = ServiceNowAdapter()
    sn_res = sn_adapter.update_wellbeing_case(
        sys_id=sr.servicenow_sys_id,
        sn_number=sr.servicenow_number,
        case_status=sr.status,
        priority=sr.priority,
        assigned_adviser_name=user.full_name,
        follow_up_date=req.followup_due_at,
    )
    sr.servicenow_mode = sn_res.mode
    sr.servicenow_sync_status = sn_res.sync_status

    db.add(
        CaseActivityHistory(
            support_request_id=sr.id,
            actor_user_id=user.id,
            actor_role=UserRole.COUNSELLOR.value,
            action_type=req.action,
            previous_status=prev_status,
            new_status=new_status,
            message_en=msg_en,
            message_hi=msg_hi,
            created_at=now,
        )
    )

    if sr.student:
        create_in_app_notification(
            db,
            user_id=sr.student.user_id,
            title_en=f"Case {sr.case_number} Updated",
            title_hi=f"मामला {sr.case_number} अपडेट हुआ",
            body_en=msg_en,
            body_hi=msg_hi,
            link_path=f"/student/cases/{sr.id}",
        )

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=UserRole.COUNSELLOR.value,
        action=f"case_{req.action}",
        resource_type="support_request",
        resource_id=str(sr.id),
        details={"previous_status": prev_status, "new_status": new_status, "servicenow_sync": sn_res.sync_status},
    )

    db.commit()
    db.refresh(sr)
    return sr
