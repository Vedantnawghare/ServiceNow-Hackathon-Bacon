from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.analytics.baseline import BaselineStats
from app.core.constants import BaselineConfidence, WARNING_LEVEL_LABELS, WarningLevel


@dataclass
class IndicatorSignal:
    key: str
    label_en: str
    label_hi: str
    triggered: bool
    baseline_value: str
    current_value: str
    delta_description_en: str
    delta_description_hi: str
    severity_score: float


@dataclass
class DetectionResult:
    warning_level: int
    level_label: str
    composite_score: float
    isolation_forest_score: Optional[float]
    persistent_periods: int
    baseline_confidence: str
    signals: List[IndicatorSignal] = field(default_factory=list)
    metrics_snapshot: Dict[str, float] = field(default_factory=dict)
    should_trigger_mirror: bool = False


def _compute_isolation_forest_score(df: pd.DataFrame) -> Optional[float]:
    """Optional auxiliary Isolation Forest anomaly score across student's own periods."""
    if len(df) < 5:
        return None
    features = df[["attendance_pct", "lms_active_days", "assignments_missed", "participation_score"]].values
    if np.all(np.std(features, axis=0) == 0):
        return 0.0
    model = IsolationForest(contamination=0.25, random_state=42, n_estimators=50)
    model.fit(features)
    # decision_function returns negative values for outliers; invert/normalize to [0, 1]
    latest_score = float(model.decision_function(features[-1:])[0])
    normalized = float(np.clip(0.5 - latest_score, 0.0, 1.0))
    return round(normalized, 3)


def evaluate_student_engagement(
    observations: Sequence,
    baseline: BaselineStats,
) -> DetectionResult:
    """
    Transparent, explainable statistical + rule-based anomaly detection
    augmented by an auxiliary Isolation Forest score when >= 5 periods exist.
    """
    ordered = sorted(observations, key=lambda o: o.period_index)
    if not ordered:
        return DetectionResult(
            warning_level=WarningLevel.NORMAL.value,
            level_label=WARNING_LEVEL_LABELS[WarningLevel.NORMAL],
            composite_score=0.0,
            isolation_forest_score=None,
            persistent_periods=0,
            baseline_confidence=baseline.confidence_level,
            should_trigger_mirror=False,
        )

    df = pd.DataFrame(
        [
            {
                "period_index": o.period_index,
                "attendance_pct": float(o.attendance_pct),
                "lms_active_days": float(o.lms_active_days),
                "assignments_missed": int(o.assignments_missed),
                "participation_score": float(o.participation_score),
            }
            for o in ordered
        ]
    )

    latest = ordered[-1]
    recent_window = ordered[-2:] if len(ordered) >= 2 else ordered[-1:]
    recent_missed_total = sum(int(o.assignments_missed) for o in recent_window)

    # 1. Attendance deviation vs personal baseline
    att_drop = round(baseline.baseline_attendance_pct - float(latest.attendance_pct), 1)
    att_z = att_drop / max(baseline.attendance_std, 3.0)
    att_triggered = att_drop >= 15.0 or (att_drop >= 10.0 and att_z >= 2.0)
    att_severity = float(np.clip(att_drop / 35.0, 0.0, 1.0)) if att_drop > 0 else 0.0

    # 2. LMS activity decrease vs personal baseline
    lms_drop = round(baseline.baseline_lms_days - float(latest.lms_active_days), 1)
    lms_rel_drop = (lms_drop / max(baseline.baseline_lms_days, 1.0)) if baseline.baseline_lms_days > 0 else 0.0
    lms_triggered = lms_drop >= 2.0 or (lms_rel_drop >= 0.40 and lms_drop >= 1.5)
    lms_severity = float(np.clip(lms_rel_drop, 0.0, 1.0)) if lms_drop > 0 else 0.0

    # 3. Repeated missed assignments vs personal norm
    missed_triggered = recent_missed_total >= 2 or int(latest.assignments_missed) >= 2
    missed_severity = float(np.clip(recent_missed_total / 4.0, 0.0, 1.0))

    # 4. Gradual participation/engagement decline over last 3 periods
    part_drop = round(baseline.baseline_participation_score - float(latest.participation_score), 1)
    gradual_decline = False
    if len(ordered) >= 3:
        last3_att = [float(o.attendance_pct) for o in ordered[-3:]]
        if last3_att[0] > last3_att[1] > last3_att[2] and (last3_att[0] - last3_att[2]) >= 12.0:
            gradual_decline = True
    part_triggered = part_drop >= 18.0 or gradual_decline
    part_severity = float(np.clip(max(part_drop, 0.0) / 35.0, 0.0, 1.0))

    # Count persistent consecutive shifted periods from most recent backward
    persistent_periods = 0
    for obs in reversed(ordered):
        shifted = (
            (baseline.baseline_attendance_pct - float(obs.attendance_pct)) >= 12.0
            or (baseline.baseline_lms_days - float(obs.lms_active_days)) >= 1.5
            or int(obs.assignments_missed) >= 1
        )
        if shifted:
            persistent_periods += 1
        else:
            break

    signals = [
        IndicatorSignal(
            key="attendance",
            label_en="Attendance change",
            label_hi="उपस्थिति में बदलाव",
            triggered=att_triggered,
            baseline_value=f"{round(baseline.baseline_attendance_pct)}%",
            current_value=f"{round(float(latest.attendance_pct))}%",
            delta_description_en=(
                f"Attendance decreased from {round(baseline.baseline_attendance_pct)}% to {round(float(latest.attendance_pct))}%."
                if att_drop > 0
                else f"Attendance remained near {round(float(latest.attendance_pct))}%."
            ),
            delta_description_hi=(
                f"उपस्थिति {round(baseline.baseline_attendance_pct)}% से घटकर {round(float(latest.attendance_pct))}% हो गई।"
                if att_drop > 0
                else f"उपस्थिति लगभग {round(float(latest.attendance_pct))}% के आसपास रही।"
            ),
            severity_score=round(att_severity, 3),
        ),
        IndicatorSignal(
            key="assignments",
            label_en="Missed assignments",
            label_hi="छूटे हुए असाइनमेंट",
            triggered=missed_triggered,
            baseline_value=f"0–1 per period",
            current_value=f"{recent_missed_total} missed recently",
            delta_description_en=(
                f"{recent_missed_total} assignments were missed across recent observation periods."
                if recent_missed_total > 0
                else "Assignments are being submitted on schedule."
            ),
            delta_description_hi=(
                f"हाल के अवलोकन सप्ताहों में {recent_missed_total} असाइनमेंट छूट गए।"
                if recent_missed_total > 0
                else "असाइनमेंट समय पर जमा हो रहे हैं।"
            ),
            severity_score=round(missed_severity, 3),
        ),
        IndicatorSignal(
            key="lms_activity",
            label_en="LMS engagement",
            label_hi="एलएमएस (ऑनलाइन पोर्टल) सक्रियता",
            triggered=lms_triggered,
            baseline_value=f"{round(baseline.baseline_lms_days)} days/week",
            current_value=f"{int(latest.lms_active_days)} days/week",
            delta_description_en=(
                f"Weekly LMS activity decreased from {round(baseline.baseline_lms_days)} days to {int(latest.lms_active_days)} days."
                if lms_drop > 0
                else f"Weekly LMS activity remained at {int(latest.lms_active_days)} days."
            ),
            delta_description_hi=(
                f"साप्ताहिक एलएमएस सक्रियता {round(baseline.baseline_lms_days)} दिन से घटकर {int(latest.lms_active_days)} दिन हो गई।"
                if lms_drop > 0
                else f"साप्ताहिक एलएमएस सक्रियता {int(latest.lms_active_days)} दिन रही।"
            ),
            severity_score=round(lms_severity, 3),
        ),
        IndicatorSignal(
            key="participation_trend",
            label_en="Engagement continuity",
            label_hi="अकादमिक जुड़ाव की निरंतरता",
            triggered=part_triggered,
            baseline_value=f"{round(baseline.baseline_participation_score)}/100",
            current_value=f"{round(float(latest.participation_score))}/100",
            delta_description_en=(
                f"Observed participation moved from {round(baseline.baseline_participation_score)} to {round(float(latest.participation_score))}."
            ),
            delta_description_hi=(
                f"सहभागिता स्तर {round(baseline.baseline_participation_score)} से {round(float(latest.participation_score))} पर आया।"
            ),
            severity_score=round(part_severity, 3),
        ),
    ]

    triggered_count = sum(1 for s in signals if s.triggered)
    if_score = _compute_isolation_forest_score(df)

    composite = round(
        0.35 * att_severity + 0.30 * missed_severity + 0.25 * lms_severity + 0.10 * part_severity,
        3,
    )

    # Safeguard: avoid strong alerts when historical data is insufficient ("learning")
    if baseline.confidence_level == BaselineConfidence.LEARNING.value:
        warning_level = WarningLevel.OBSERVATION.value if (triggered_count >= 2) else WarningLevel.NORMAL.value
    else:
        if triggered_count >= 2 and (persistent_periods >= 2 or composite >= 0.45):
            warning_level = WarningLevel.ATTENTION_REQUIRED.value
        elif triggered_count >= 1 or composite >= 0.25:
            warning_level = WarningLevel.OBSERVATION.value
        else:
            warning_level = WarningLevel.NORMAL.value

    # Level 3 (Urgent Human Review) is NEVER triggered automatically by engagement anomalies alone.
    level_enum = WarningLevel(warning_level)

    return DetectionResult(
        warning_level=warning_level,
        level_label=WARNING_LEVEL_LABELS[level_enum],
        composite_score=composite,
        isolation_forest_score=if_score,
        persistent_periods=persistent_periods,
        baseline_confidence=baseline.confidence_level,
        signals=signals,
        metrics_snapshot={
            "baseline_attendance_pct": baseline.baseline_attendance_pct,
            "current_attendance_pct": round(float(latest.attendance_pct), 1),
            "baseline_lms_days": baseline.baseline_lms_days,
            "current_lms_days": float(latest.lms_active_days),
            "recent_missed_assignments": float(recent_missed_total),
            "triggered_count": float(triggered_count),
        },
        should_trigger_mirror=warning_level >= WarningLevel.ATTENTION_REQUIRED.value
        or (warning_level == WarningLevel.OBSERVATION.value and persistent_periods >= 2),
    )
