from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy.orm import Session

from app.analytics.pipeline import recompute_student_analytics
from app.core.constants import (
    CasePriority,
    CaseStatus,
    ContactMethod,
    SupportCategory,
    UserRole,
)
from app.integrations.servicenow import ServiceNowAdapter
from app.models.audit import AuditLog
from app.models.engagement import (
    AnomalyDetection,
    CheckInResponse,
    EngagementObservation,
    ExplainabilityRecord,
    MirrorNotification,
    PersonalBaseline,
)
from app.models.support import (
    CaseActivityHistory,
    CounsellorNote,
    FollowUpReminder,
    InAppNotification,
    SupportRequest,
)
from app.models.users import ConsentRecord, Counsellor, Department, Student, User
from app.security.password import hash_password


def _week_range(weeks_ago: int) -> tuple[datetime, datetime, str]:
    now = datetime.now(timezone.utc)
    end = now - timedelta(weeks=weeks_ago)
    start = end - timedelta(days=7)
    label = f"Week {9 - weeks_ago}"
    return start, end, label


def seed_demo_database(db: Session, force: bool = False) -> dict:
    """
    Seed synthetic demonstration data for BEACON.
    Idempotent unless force=True (which wipes and re-seeds demo records).
    """
    if force:
        for model in [
            AuditLog,
            InAppNotification,
            CounsellorNote,
            CaseActivityHistory,
            FollowUpReminder,
            SupportRequest,
            CheckInResponse,
            MirrorNotification,
            ExplainabilityRecord,
            AnomalyDetection,
            PersonalBaseline,
            EngagementObservation,
            ConsentRecord,
            Student,
            Counsellor,
            User,
            Department,
        ]:
            db.query(model).delete()
        db.commit()
    elif db.query(User).count() > 0:
        return {"seeded": False, "message": "Database already contains records."}

    # 1. Departments
    departments_data = [
        ("CS", "Computer Science", "कंप्यूटर विज्ञान", "cs-support@beacon-uni.edu"),
        ("WB", "Student Wellbeing", "छात्र कल्याण केंद्र", "wellbeing@beacon-uni.edu"),
        ("ME", "Mechanical Engineering", "मैकेनिकल इंजीनियरिंग", "me-support@beacon-uni.edu"),
        ("EE", "Electrical Engineering", "इलेक्ट्रिकल इंजीनियरिंग", "ee-support@beacon-uni.edu"),
        ("HS", "Humanities & Social Sciences", "मानविकी एवं समाज विज्ञान", "hss-support@beacon-uni.edu"),
        ("BE", "Business & Economics", "व्यवसाय एवं अर्थशास्त्र", "biz-support@beacon-uni.edu"),
    ]
    dept_map = {}
    for code, name, name_hi, email in departments_data:
        dept = Department(code=code, name=name, name_hi=name_hi, support_email=email)
        db.add(dept)
        db.flush()
        dept_map[code] = dept

    # Pre-hash demo passwords once for speed
    student_pw_hash = hash_password("BeaconStudent!2025")
    counsellor_pw_hash = hash_password("BeaconAdviser!2025")

    # 2. Counsellors
    priya_user = User(
        institutional_id="ADV202401",
        email="priya.mehta@beacon-uni.edu",
        password_hash=counsellor_pw_hash,
        role=UserRole.COUNSELLOR.value,
        full_name="Priya Mehta",
        preferred_language="en",
        voice_input_enabled=True,
    )
    db.add(priya_user)
    db.flush()
    priya = Counsellor(
        user_id=priya_user.id,
        staff_code="ADV202401",
        department_id=dept_map["WB"].id,
        title="Senior Student Wellbeing Adviser",
        specialization="Academic adjustment, early-intervention student support",
        languages_spoken="English, Hindi",
        max_active_cases=12,
        is_available=True,
        office_location="Student Wellbeing Centre, Block B, Room 204",
    )
    db.add(priya)

    rajeshwari_user = User(
        institutional_id="ADV202402",
        email="rajeshwari.nair@beacon-uni.edu",
        password_hash=counsellor_pw_hash,
        role=UserRole.COUNSELLOR.value,
        full_name="Dr. Rajeshwari Nair",
        preferred_language="en",
        voice_input_enabled=True,
    )
    db.add(rajeshwari_user)
    db.flush()
    rajeshwari = Counsellor(
        user_id=rajeshwari_user.id,
        staff_code="ADV202402",
        department_id=dept_map["WB"].id,
        title="Student Wellbeing Counsellor",
        specialization="First-year transition & study stress support",
        languages_spoken="English, Hindi, Malayalam",
        max_active_cases=10,
        is_available=True,
        office_location="Student Wellbeing Centre, Block B, Room 209",
    )
    db.add(rajeshwari)
    db.flush()

    # 3. Synthetic Students (Arjun Sharma + 9 diverse cohort records)
    # Format: (code, name, email, dept_code, year, program, weekly_tuples)
    # weekly_tuple = (attendance_pct, lms_days, assignments_due, assignments_missed, participation)
    arjun_weeks = [
        (94, 5, 2, 0, 88),
        (91, 5, 2, 0, 85),
        (92, 6, 2, 1, 86),
        (90, 5, 2, 0, 84),
        (93, 5, 2, 0, 87),
        (92, 4, 2, 0, 85),
        (64, 3, 2, 1, 61),
        (56, 2, 2, 2, 52),
    ]

    rohan_weeks = [
        (86, 5, 2, 0, 82),
        (88, 5, 2, 0, 83),
        (84, 4, 2, 0, 80),
        (85, 5, 2, 0, 81),
        (87, 4, 2, 0, 82),
        (85, 5, 2, 0, 80),
        (69, 3, 2, 1, 64),
        (61, 2, 2, 2, 58),
    ]

    meera_weeks = [
        (90, 5, 2, 0, 86),
        (89, 5, 2, 0, 85),
        (91, 5, 2, 0, 87),
        (88, 4, 2, 0, 84),
        (89, 5, 2, 0, 85),
        (86, 4, 2, 0, 82),
        (74, 3, 2, 1, 70),
        (70, 3, 2, 1, 68),
    ]

    steady_high = [
        (91, 5, 2, 0, 85),
        (90, 5, 2, 0, 84),
        (92, 5, 2, 0, 86),
        (89, 4, 2, 0, 83),
        (91, 5, 2, 0, 85),
        (90, 5, 2, 0, 84),
        (89, 5, 2, 0, 84),
        (91, 5, 2, 0, 86),
    ]

    steady_mid = [
        (79, 4, 2, 0, 76),
        (78, 4, 2, 1, 74),
        (81, 4, 2, 0, 77),
        (80, 3, 2, 0, 75),
        (77, 4, 2, 0, 74),
        (80, 4, 2, 0, 76),
        (78, 4, 2, 0, 75),
        (79, 4, 2, 0, 76),
    ]

    observation_only = [
        (88, 5, 2, 0, 82),
        (87, 5, 2, 0, 81),
        (89, 5, 2, 0, 83),
        (86, 4, 2, 0, 80),
        (88, 5, 2, 0, 82),
        (87, 4, 2, 0, 81),
        (82, 4, 2, 0, 77),
        (71, 4, 2, 1, 72),
    ]

    learning_only = [
        (85, 4, 2, 0, 80),
        (80, 4, 2, 0, 78),
    ]

    students_spec = [
        ("UNI2024001", "Arjun Sharma", "arjun.sharma@beacon-uni.edu", "CS", "Second Year", "B.Tech Computer Science", arjun_weeks),
        ("UNI2024002", "Rohan Kulkarni", "rohan.kulkarni@beacon-uni.edu", "CS", "Second Year", "B.Tech Computer Science", rohan_weeks),
        ("UNI2024003", "Meera Nair", "meera.nair@beacon-uni.edu", "CS", "First Year", "B.Tech Computer Science", meera_weeks),
        ("UNI2024004", "Ananya Verma", "ananya.verma@beacon-uni.edu", "CS", "Second Year", "B.Tech Computer Science", steady_high),
        ("UNI2024005", "Kabir Malhotra", "kabir.malhotra@beacon-uni.edu", "CS", "Third Year", "B.Tech Computer Science", observation_only),
        ("UNI2024006", "Sneha Iyer", "sneha.iyer@beacon-uni.edu", "CS", "First Year", "B.Tech Computer Science", learning_only),
        ("UNI2024007", "Aditya Rao", "aditya.rao@beacon-uni.edu", "ME", "Second Year", "B.Tech Mechanical Engineering", steady_mid),
        ("UNI2024008", "Diya Chatterjee", "diya.chatterjee@beacon-uni.edu", "ME", "First Year", "B.Tech Mechanical Engineering", observation_only),
        ("UNI2024009", "Vikram Singh", "vikram.singh@beacon-uni.edu", "EE", "Second Year", "B.Tech Electrical Engineering", steady_high),
        ("UNI2024010", "Pooja Patel", "pooja.patel@beacon-uni.edu", "HS", "First Year", "B.A. Humanities", steady_mid),
        ("UNI2024011", "Devika Menon", "devika.menon@beacon-uni.edu", "BE", "Third Year", "BBA Economics", steady_high),
        ("UNI2024012", "Siddharth Joshi", "siddharth.joshi@beacon-uni.edu", "ME", "Second Year", "B.Tech Mechanical Engineering", steady_high),
        ("UNI2024013", "Neha Deshmukh", "neha.deshmukh@beacon-uni.edu", "ME", "Third Year", "B.Tech Mechanical Engineering", steady_mid),
        ("UNI2024014", "Ishaan Gupta", "ishaan.gupta@beacon-uni.edu", "ME", "First Year", "B.Tech Mechanical Engineering", steady_high),
    ]

    student_map = {}
    for code, name, email, dept_code, year, program, weeks in students_spec:
        u = User(
            institutional_id=code,
            email=email,
            password_hash=student_pw_hash,
            role=UserRole.STUDENT.value,
            full_name=name,
            preferred_language="en",
            voice_input_enabled=True,
        )
        db.add(u)
        db.flush()

        s = Student(
            user_id=u.id,
            student_code=code,
            department_id=dept_map[dept_code].id,
            academic_year=year,
            program_name=program,
            campus_residence="North Campus Residence Hall" if code != "UNI2024001" else "Satpura Hostel, Block C",
        )
        db.add(s)
        db.flush()

        consent = ConsentRecord(
            student_id=s.id,
            engagement_analytics_enabled=True,
            mirror_checkins_enabled=True,
            share_baseline_with_adviser=False,
            share_signals_with_adviser=False,
            allow_followup_reminders=True,
            consent_version="v1.0",
            consent_reference=f"CNS-{code}-INIT",
        )
        db.add(consent)

        total_weeks = len(weeks)
        for idx, (att, lms, due, missed, part) in enumerate(weeks, start=1):
            weeks_ago = total_weeks - idx
            p_start, p_end, _ = _week_range(weeks_ago)
            obs = EngagementObservation(
                student_id=s.id,
                period_index=idx,
                period_label=f"Week {idx}",
                period_start=p_start,
                period_end=p_end,
                attendance_pct=float(att),
                lms_active_days=int(lms),
                lms_sessions=int(lms) * 2 + 1,
                assignments_due=int(due),
                assignments_submitted=max(0, int(due) - int(missed)),
                assignments_missed=int(missed),
                late_submissions=1 if missed > 0 else 0,
                participation_score=float(part),
                is_synthetic=True,
            )
            db.add(obs)
        db.flush()

        # Trigger Mirror only for Arjun (primary demo story) and Rohan/Meera
        recompute_student_analytics(db, s, create_mirror_if_needed=(code == "UNI2024001"))
        student_map[code] = s

    # Give Arjun an initial friendly notification pointing to Mirror
    arjun = student_map["UNI2024001"]
    db.add(
        InAppNotification(
            user_id=arjun.user_id,
            title_en="Private Mirror Check-in Ready",
            title_hi="निजी मिरर चेक-इन तैयार है",
            body_en="We noticed a gentle change in your recent routine and wanted to check in privately.",
            body_hi="हमने आपकी हाल की दिनचर्या में कुछ बदलाव देखे हैं और आपसे निजी तौर पर जुड़ना चाहते हैं।",
            link_path="/student/mirror",
        )
    )

    # 4. Seed realistic pre-existing cases for Counsellor Dashboard testing
    # (Arjun intentionally has NO case yet so his full end-to-end journey is live!)
    sn_adapter = ServiceNowAdapter()
    now = datetime.now(timezone.utc)

    # Case 1: Rohan -> Assigned to Priya Mehta (Initial Contact Pending)
    rohan = student_map["UNI2024002"]
    rohan.consent_record.share_baseline_with_adviser = True
    rohan.consent_record.share_signals_with_adviser = True
    case1_created = now - timedelta(days=2)
    payload1 = sn_adapter.build_table_payload(
        case_number="BCN-2026-0098",
        student_identifier=rohan.student_code,
        department_name=rohan.department.name,
        support_category=SupportCategory.ACADEMIC_PRESSURE.value,
        student_approved_summary="Finding it difficult to keep up with Data Structures labs after being unwell last week.",
        preferred_contact_method=ContactMethod.UNIVERSITY_EMAIL.value,
        assigned_adviser_name="Priya Mehta",
        case_status=CaseStatus.INITIAL_CONTACT_PENDING.value,
        priority=CasePriority.ELEVATED.value,
        created_at=case1_created,
        follow_up_date=now + timedelta(days=1),
        consent_confirmation_ref="CNS-UNI2024002-CASE98",
    )
    sn1 = sn_adapter.create_wellbeing_case(payload1, sequence_hint=98)
    sr1 = SupportRequest(
        case_number="BCN-2026-0098",
        student_id=rohan.id,
        assigned_counsellor_id=priya.id,
        department_id=rohan.department_id,
        category=SupportCategory.ACADEMIC_PRESSURE.value,
        what_happened="Finding it difficult to keep up with Data Structures labs after being unwell last week.",
        preferred_support_type="Academic & wellbeing guidance",
        preferred_contact_method=ContactMethod.UNIVERSITY_EMAIL.value,
        availability="Weekdays 2:00 PM - 5:00 PM",
        share_engagement_summary=True,
        share_baseline_comparison=True,
        share_explainable_signals=True,
        consent_confirmed=True,
        consent_reference="CNS-UNI2024002-CASE98",
        student_approved_summary="Finding it difficult to keep up with Data Structures labs after being unwell last week.",
        status=CaseStatus.INITIAL_CONTACT_PENDING.value,
        priority=CasePriority.ELEVATED.value,
        servicenow_sys_id=sn1.sys_id,
        servicenow_number=sn1.number,
        servicenow_mode=sn1.mode,
        servicenow_sync_status=sn1.sync_status,
        servicenow_payload_json=sn1.payload,
        created_at=case1_created,
        updated_at=now - timedelta(days=1),
    )
    db.add(sr1)
    db.flush()
    db.add_all(
        [
            CaseActivityHistory(
                support_request_id=sr1.id,
                actor_user_id=rohan.user_id,
                actor_role=UserRole.STUDENT.value,
                action_type="request_submitted",
                previous_status=None,
                new_status=CaseStatus.SUBMITTED.value,
                message_en="Support request submitted with student-approved context.",
                message_hi="छात्र द्वारा स्वीकृत विवरण के साथ सहायता अनुरोध जमा किया गया।",
                created_at=case1_created,
            ),
            CaseActivityHistory(
                support_request_id=sr1.id,
                actor_user_id=priya.user_id,
                actor_role=UserRole.COUNSELLOR.value,
                action_type="adviser_assigned",
                previous_status=CaseStatus.SUBMITTED.value,
                new_status=CaseStatus.INITIAL_CONTACT_PENDING.value,
                message_en="Priya Mehta accepted the case and is preparing initial outreach.",
                message_hi="प्रिया मेहता ने केस स्वीकार किया और प्रारंभिक संपर्क की तैयारी कर रही हैं।",
                created_at=now - timedelta(days=1),
            ),
            FollowUpReminder(
                support_request_id=sr1.id,
                student_id=rohan.id,
                counsellor_id=priya.id,
                reminder_type="day_3",
                due_at=now + timedelta(days=1),
                status="pending",
                note="Day-3 check-in reminder after initial submission.",
            ),
            CounsellorNote(
                support_request_id=sr1.id,
                counsellor_id=priya.id,
                note_text="Reviewed student-approved academic context. Will coordinate extension options with CS faculty adviser if student wishes.",
            ),
        ]
    )

    # Case 2: Meera -> Assigned to Priya Mehta (Closed Complete - historical reference)
    meera = student_map["UNI2024003"]
    case2_created = now - timedelta(days=9)
    payload2 = sn_adapter.build_table_payload(
        case_number="BCN-2026-0095",
        student_identifier=meera.student_code,
        department_name=meera.department.name,
        support_category=SupportCategory.UNIVERSITY_ADJUSTMENT.value,
        student_approved_summary="Adjusting to hostel life and semester workload in first year; would appreciate a short check-in.",
        preferred_contact_method=ContactMethod.IN_PERSON.value,
        assigned_adviser_name="Priya Mehta",
        case_status=CaseStatus.CLOSED.value,
        priority=CasePriority.STANDARD.value,
        created_at=case2_created,
        follow_up_date=None,
        consent_confirmation_ref="CNS-UNI2024003-CASE95",
    )
    sn2 = sn_adapter.create_wellbeing_case(payload2, sequence_hint=95)
    sr2 = SupportRequest(
        case_number="BCN-2026-0095",
        student_id=meera.id,
        assigned_counsellor_id=priya.id,
        department_id=meera.department_id,
        category=SupportCategory.UNIVERSITY_ADJUSTMENT.value,
        what_happened="Adjusting to hostel life and semester workload in first year; would appreciate a short check-in.",
        preferred_support_type="Transition & adjustment conversation",
        preferred_contact_method=ContactMethod.IN_PERSON.value,
        availability="Wednesday or Friday morning",
        share_engagement_summary=True,
        share_baseline_comparison=False,
        share_explainable_signals=False,
        consent_confirmed=True,
        consent_reference="CNS-UNI2024003-CASE95",
        student_approved_summary="Adjusting to hostel life and semester workload in first year; would appreciate a short check-in.",
        status=CaseStatus.CLOSED.value,
        priority=CasePriority.STANDARD.value,
        servicenow_sys_id=sn2.sys_id,
        servicenow_number=sn2.number,
        servicenow_mode=sn2.mode,
        servicenow_sync_status=sn2.sync_status,
        servicenow_payload_json=sn2.payload,
        created_at=case2_created,
        updated_at=now - timedelta(days=2),
        closed_at=now - timedelta(days=2),
    )
    db.add(sr2)
    db.flush()
    db.add_all(
        [
            CaseActivityHistory(
                support_request_id=sr2.id,
                actor_user_id=meera.user_id,
                actor_role=UserRole.STUDENT.value,
                action_type="request_submitted",
                previous_status=None,
                new_status=CaseStatus.SUBMITTED.value,
                message_en="Support request submitted.",
                message_hi="सहायता अनुरोध जमा किया गया।",
                created_at=case2_created,
            ),
            CaseActivityHistory(
                support_request_id=sr2.id,
                actor_user_id=priya.user_id,
                actor_role=UserRole.COUNSELLOR.value,
                action_type="close",
                previous_status=CaseStatus.SUPPORT_IN_PROGRESS.value,
                new_status=CaseStatus.CLOSED.value,
                message_en="Initial transition support completed. Student comfortable reaching out anytime.",
                message_hi="प्रारंभिक सहायता पूरी हुई। छात्र आवश्यकता पड़ने पर कभी भी संपर्क कर सकते हैं।",
                created_at=now - timedelta(days=2),
            ),
        ]
    )

    # Case 3 & Case 4: Diya & Kabir -> Assigned to Dr. Rajeshwari Nair (2 active cases so capacity routing sends Arjun to Priya!)
    diya = student_map["UNI2024008"]
    case3_created = now - timedelta(days=4)
    payload3 = sn_adapter.build_table_payload(
        case_number="BCN-2026-0091",
        student_identifier=diya.student_code,
        department_name=diya.department.name,
        support_category=SupportCategory.STUDY_DIFFICULTIES.value,
        student_approved_summary="Looking for study planning techniques for engineering mechanics.",
        preferred_contact_method=ContactMethod.VIDEO_SESSION.value,
        assigned_adviser_name="Dr. Rajeshwari Nair",
        case_status=CaseStatus.APPOINTMENT_SCHEDULED.value,
        priority=CasePriority.STANDARD.value,
        created_at=case3_created,
        follow_up_date=now + timedelta(days=2),
        consent_confirmation_ref="CNS-UNI2024008-CASE91",
    )
    sn3 = sn_adapter.create_wellbeing_case(payload3, sequence_hint=91)
    sr3 = SupportRequest(
        case_number="BCN-2026-0091",
        student_id=diya.id,
        assigned_counsellor_id=rajeshwari.id,
        department_id=diya.department_id,
        category=SupportCategory.STUDY_DIFFICULTIES.value,
        what_happened="Looking for study planning techniques for engineering mechanics.",
        preferred_support_type="Study planning & peer mentoring",
        preferred_contact_method=ContactMethod.VIDEO_SESSION.value,
        availability="Afternoons",
        share_engagement_summary=False,
        share_baseline_comparison=False,
        share_explainable_signals=False,
        consent_confirmed=True,
        consent_reference="CNS-UNI2024008-CASE91",
        student_approved_summary="Looking for study planning techniques for engineering mechanics.",
        status=CaseStatus.APPOINTMENT_SCHEDULED.value,
        priority=CasePriority.STANDARD.value,
        servicenow_sys_id=sn3.sys_id,
        servicenow_number=sn3.number,
        servicenow_mode=sn3.mode,
        servicenow_sync_status=sn3.sync_status,
        servicenow_payload_json=sn3.payload,
        appointment_at=now + timedelta(days=2),
        created_at=case3_created,
        updated_at=now - timedelta(days=1),
    )
    db.add(sr3)

    kabir = student_map["UNI2024005"]
    case4_created = now - timedelta(days=3)
    payload4 = sn_adapter.build_table_payload(
        case_number="BCN-2026-0092",
        student_identifier=kabir.student_code,
        department_name=kabir.department.name,
        support_category=SupportCategory.SOCIAL_CAMPUS_ADJUSTMENT.value,
        student_approved_summary="Seeking advice on balancing project deadlines and campus club responsibilities.",
        preferred_contact_method=ContactMethod.UNIVERSITY_EMAIL.value,
        assigned_adviser_name="Dr. Rajeshwari Nair",
        case_status=CaseStatus.SUPPORT_IN_PROGRESS.value,
        priority=CasePriority.STANDARD.value,
        created_at=case4_created,
        follow_up_date=now + timedelta(days=4),
        consent_confirmation_ref="CNS-UNI2024005-CASE92",
    )
    sn4 = sn_adapter.create_wellbeing_case(payload4, sequence_hint=92)
    sr4 = SupportRequest(
        case_number="BCN-2026-0092",
        student_id=kabir.id,
        assigned_counsellor_id=rajeshwari.id,
        department_id=kabir.department_id,
        category=SupportCategory.SOCIAL_CAMPUS_ADJUSTMENT.value,
        what_happened="Seeking advice on balancing project deadlines and campus club responsibilities.",
        preferred_support_type="Time & workload balancing",
        preferred_contact_method=ContactMethod.UNIVERSITY_EMAIL.value,
        availability="Monday or Thursday mornings",
        share_engagement_summary=False,
        share_baseline_comparison=False,
        share_explainable_signals=False,
        consent_confirmed=True,
        consent_reference="CNS-UNI2024005-CASE92",
        student_approved_summary="Seeking advice on balancing project deadlines and campus club responsibilities.",
        status=CaseStatus.SUPPORT_IN_PROGRESS.value,
        priority=CasePriority.STANDARD.value,
        servicenow_sys_id=sn4.sys_id,
        servicenow_number=sn4.number,
        servicenow_mode=sn4.mode,
        servicenow_sync_status=sn4.sync_status,
        servicenow_payload_json=sn4.payload,
        created_at=case4_created,
        updated_at=now - timedelta(days=1),
    )
    db.add(sr4)

    db.add(
        InAppNotification(
            user_id=priya.user_id,
            title_en="2 Active Cases Assigned",
            title_hi="2 सक्रिय मामले सौंपे गए हैं",
            body_en="You have 1 case awaiting initial contact and 1 upcoming scheduled session.",
            body_hi="आपके पास 1 मामला प्रारंभिक संपर्क की प्रतीक्षा में और 1 निर्धारित सत्र है।",
            link_path="/counsellor/cases",
        )
    )

    db.add(
        AuditLog(
            actor_user_id=None,
            actor_role="system",
            action="demo_seed_initialized",
            resource_type="system",
            resource_id="seed",
            details_json={"students_seeded": len(students_spec), "counsellors_seeded": 2, "synthetic": True},
        )
    )

    db.commit()
    return {
        "seeded": True,
        "students": len(students_spec),
        "counsellors": 2,
        "cases": 3,
        "seed_id": uuid.uuid4().hex[:8],
    }
