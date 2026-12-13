from types import SimpleNamespace

from app.analytics.baseline import compute_personal_baseline
from app.analytics.detector import evaluate_student_engagement
from app.analytics.explainer import build_explanation
from app.core.constants import BaselineConfidence, WarningLevel


def _obs(idx: int, att: float, lms: int, missed: int, part: float = 85.0):
    return SimpleNamespace(
        period_index=idx,
        attendance_pct=att,
        lms_active_days=lms,
        assignments_missed=missed,
        participation_score=part,
    )


def test_insufficient_history_prevents_strong_alert():
    # Only 2 periods ("learning") even with drop should NOT escalate to Level 2
    observations = [_obs(1, 90, 5, 0, 86), _obs(2, 55, 2, 2, 52)]
    baseline = compute_personal_baseline(observations)
    assert baseline.confidence_level == BaselineConfidence.LEARNING.value

    result = evaluate_student_engagement(observations, baseline)
    assert result.warning_level <= WarningLevel.OBSERVATION.value


def test_arjun_pattern_detection_and_explainability():
    observations = [
        _obs(1, 94, 5, 0, 88),
        _obs(2, 91, 5, 0, 85),
        _obs(3, 92, 6, 1, 86),
        _obs(4, 90, 5, 0, 84),
        _obs(5, 93, 5, 0, 87),
        _obs(6, 92, 4, 0, 85),
        _obs(7, 64, 3, 1, 61),
        _obs(8, 56, 2, 2, 52),
    ]
    baseline = compute_personal_baseline(observations)
    assert baseline.confidence_level == BaselineConfidence.ESTABLISHED.value
    assert 90.0 <= baseline.baseline_attendance_pct <= 94.0
    assert 4.5 <= baseline.baseline_lms_days <= 5.5

    det = evaluate_student_engagement(observations, baseline)
    assert det.warning_level == WarningLevel.ATTENTION_REQUIRED.value
    assert det.persistent_periods >= 2
    assert det.should_trigger_mirror is True

    exp = build_explanation("Arjun", baseline, det)
    assert "92%" in exp.summary_en
    assert "56%" in exp.summary_en
    assert "3 assignments" in exp.summary_en
    assert "92%" in exp.summary_hi
    assert "56%" in exp.summary_hi
    assert "diagnosis" in exp.why_initiated.lower()


def test_steady_student_remains_normal():
    observations = [_obs(i, 89 + (i % 2), 5, 0, 84) for i in range(1, 9)]
    baseline = compute_personal_baseline(observations)
    det = evaluate_student_engagement(observations, baseline)
    assert det.warning_level == WarningLevel.NORMAL.value
    assert det.should_trigger_mirror is False
