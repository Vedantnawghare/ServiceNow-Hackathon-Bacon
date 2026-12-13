from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.analytics.baseline import compute_personal_baseline
from app.analytics.detector import evaluate_student_engagement
from app.analytics.explainer import build_explanation, to_hindi_first_name
from app.core.constants import MirrorStatus
from app.models.engagement import (
    AnomalyDetection,
    EngagementObservation,
    ExplainabilityRecord,
    MirrorNotification,
    PersonalBaseline,
)
from app.models.users import Student


def recompute_student_analytics(db: Session, student: Student, create_mirror_if_needed: bool = True) -> AnomalyDetection:
    """
    Recompute personal baseline, run anomaly detection, persist explainability record,
    and optionally create/update an active Mirror check-in if student has enabled Mirror.
    """
    observations = (
        db.query(EngagementObservation)
        .filter(EngagementObservation.student_id == student.id)
        .order_by(EngagementObservation.period_index.asc())
        .all()
    )
    baseline_stats = compute_personal_baseline(observations)

    baseline = db.query(PersonalBaseline).filter(PersonalBaseline.student_id == student.id).first()
    if not baseline:
        baseline = PersonalBaseline(
            student_id=student.id,
            baseline_attendance_pct=baseline_stats.baseline_attendance_pct,
            attendance_std=baseline_stats.attendance_std,
            baseline_lms_days=baseline_stats.baseline_lms_days,
            lms_std=baseline_stats.lms_std,
            baseline_missed_assignments=baseline_stats.baseline_missed_assignments,
            baseline_participation_score=baseline_stats.baseline_participation_score,
            observation_count=baseline_stats.observation_count,
            confidence_level=baseline_stats.confidence_level,
        )
        db.add(baseline)
    else:
        baseline.baseline_attendance_pct = baseline_stats.baseline_attendance_pct
        baseline.attendance_std = baseline_stats.attendance_std
        baseline.baseline_lms_days = baseline_stats.baseline_lms_days
        baseline.lms_std = baseline_stats.lms_std
        baseline.baseline_missed_assignments = baseline_stats.baseline_missed_assignments
        baseline.baseline_participation_score = baseline_stats.baseline_participation_score
        baseline.observation_count = baseline_stats.observation_count
        baseline.confidence_level = baseline_stats.confidence_level

    detection_res = evaluate_student_engagement(observations, baseline_stats)
    latest_obs_id: Optional[int] = observations[-1].id if observations else None

    detection = AnomalyDetection(
        student_id=student.id,
        observation_id=latest_obs_id,
        warning_level=detection_res.warning_level,
        level_label=detection_res.level_label,
        composite_score=detection_res.composite_score,
        isolation_forest_score=detection_res.isolation_forest_score,
        persistent_periods=detection_res.persistent_periods,
        indicators_json=detection_res.metrics_snapshot,
        baseline_confidence=detection_res.baseline_confidence,
    )
    db.add(detection)
    db.flush()

    first_name = student.user.full_name.split()[0] if student.user and student.user.full_name else "Student"
    explanation = build_explanation(first_name, baseline_stats, detection_res)

    exp_record = ExplainabilityRecord(
        detection_id=detection.id,
        student_id=student.id,
        summary_en=explanation.summary_en,
        summary_hi=explanation.summary_hi,
        what_changed=explanation.what_changed,
        normal_pattern=explanation.normal_pattern,
        current_pattern=explanation.current_pattern,
        duration_text=explanation.duration_text,
        contributing_indicators_json=explanation.contributing_indicators,
        why_initiated=explanation.why_initiated,
    )
    db.add(exp_record)

    consent = student.consent_record
    analytics_allowed = consent.engagement_analytics_enabled if consent else True
    mirror_allowed = consent.mirror_checkins_enabled if consent else True

    if create_mirror_if_needed and analytics_allowed and mirror_allowed and detection_res.should_trigger_mirror:
        # Avoid duplicating if an active or currently valid snoozed Mirror already exists
        now = datetime.now(timezone.utc)
        existing_active = (
            db.query(MirrorNotification)
            .filter(
                MirrorNotification.student_id == student.id,
                MirrorNotification.status.in_([MirrorStatus.ACTIVE.value, MirrorStatus.SNOOZED.value]),
            )
            .order_by(MirrorNotification.created_at.desc())
            .first()
        )
        snoozed_active = False
        if existing_active and existing_active.status == MirrorStatus.SNOOZED.value and existing_active.snoozed_until:
            snooze_dt = existing_active.snoozed_until
            if snooze_dt.tzinfo is None:
                snooze_dt = snooze_dt.replace(tzinfo=timezone.utc)
            snoozed_active = snooze_dt > now

        if not existing_active or (existing_active.status == MirrorStatus.SNOOZED.value and not snoozed_active):
            evidence = [
                {
                    "key": s.key,
                    "label_en": s.label_en,
                    "label_hi": s.label_hi,
                    "description_en": s.delta_description_en,
                    "description_hi": s.delta_description_hi,
                    "baseline_value": s.baseline_value,
                    "current_value": s.current_value,
                }
                for s in detection_res.signals
                if s.triggered
            ]
            first_name_hi = to_hindi_first_name(first_name)
            mirror = MirrorNotification(
                student_id=student.id,
                detection_id=detection.id,
                title_en=f"Hey {first_name}, we noticed a change in your recent academic routine.",
                title_hi=f"नमस्ते {first_name_hi}, हमने आपकी हाल की पढ़ाई की दिनचर्या में कुछ बदलाव देखे हैं।",
                message_en=(
                    "Your attendance and assignment activity look different from your usual pattern. "
                    "Everything okay? You are completely in control of what happens next."
                ),
                message_hi=(
                    "आपकी उपस्थिति और असाइनमेंट की गतिविधि आपकी सामान्य दिनचर्या से थोड़ी अलग लग रही है। "
                    "क्या सब ठीक है? आगे क्या करना है, इसका पूरा नियंत्रण आपके पास है।"
                ),
                evidence_json=evidence,
                status=MirrorStatus.ACTIVE.value,
            )
            db.add(mirror)

    db.flush()
    return detection
