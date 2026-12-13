from dataclasses import dataclass
from typing import List

from app.analytics.baseline import BaselineStats
from app.analytics.detector import DetectionResult

HINDI_FIRST_NAMES = {
    "Arjun": "अर्जुन",
    "Rohan": "रोहन",
    "Meera": "मीरा",
    "Ananya": "अनन्या",
    "Kabir": "कबीर",
    "Sneha": "स्नेहा",
    "Aditya": "आदित्य",
    "Diya": "दीया",
    "Vikram": "विक्रम",
    "Pooja": "पूजा",
    "Devika": "देविका",
    "Siddharth": "सिद्धार्थ",
    "Neha": "नेहा",
    "Ishaan": "ईशान",
    "Priya": "प्रिया",
}


def to_hindi_first_name(name: str) -> str:
    return HINDI_FIRST_NAMES.get(name, name)


@dataclass
class ExplanationPayload:
    summary_en: str
    summary_hi: str
    what_changed: str
    normal_pattern: str
    current_pattern: str
    duration_text: str
    contributing_indicators: List[dict]
    why_initiated: str


def build_explanation(
    student_first_name: str,
    baseline: BaselineStats,
    detection: DetectionResult,
) -> ExplanationPayload:
    """
    Produce factual, non-diagnostic English and Hindi explanations answering all
    six Explainable AI questions required by BEACON.
    """
    snap = detection.metrics_snapshot
    b_att = round(snap.get("baseline_attendance_pct", baseline.baseline_attendance_pct))
    c_att = round(snap.get("current_attendance_pct", baseline.baseline_attendance_pct))
    b_lms = round(snap.get("baseline_lms_days", baseline.baseline_lms_days))
    c_lms = round(snap.get("current_lms_days", baseline.baseline_lms_days))
    missed = int(snap.get("recent_missed_assignments", 0))
    periods = detection.persistent_periods

    triggered_signals = [s for s in detection.signals if s.triggered]

    if detection.warning_level == 0 or not triggered_signals:
        summary_en = (
            f"Recent academic engagement remains consistent with {student_first_name}'s usual pattern "
            f"(attendance around {c_att}%, LMS activity {c_lms} days/week)."
        )
        summary_hi = (
            f"आपकी हाल की पढ़ाई की गतिविधि आपकी सामान्य दिनचर्या के अनुरूप है "
            f"(उपस्थिति लगभग {c_att}%, एलएमएस सक्रियता {c_lms} दिन/सप्ताह)।"
        )
        what_changed = "No meaningful change detected compared to personal baseline."
        why_initiated = "No check-in needed; engagement remains within usual personal variation."
    else:
        parts_en = []
        parts_hi = []
        if any(s.key == "attendance" for s in triggered_signals):
            parts_en.append(f"Attendance declined from {b_att}% to {c_att}% across the observation period")
            parts_hi.append(f"अवलोकन अवधि में उपस्थिति {b_att}% से घटकर {c_att}% हो गई")
        if any(s.key == "assignments" for s in triggered_signals):
            parts_en.append(f"{missed} assignments were missed")
            parts_hi.append(f"{missed} असाइनमेंट छूट गए")
        if any(s.key == "lms_activity" for s in triggered_signals):
            parts_en.append(f"weekly LMS activity decreased from {b_lms} days to {c_lms} days")
            parts_hi.append(f"साप्ताहिक एलएमएस सक्रियता {b_lms} दिन से घटकर {c_lms} दिन हो गई")

        joined_en = ", ".join(parts_en) if parts_en else "Recent engagement indicators shifted from personal baseline"
        joined_hi = " और ".join(parts_hi) if parts_hi else "आपकी सामान्य पढ़ाई की गतिविधि में बदलाव देखा गया है"

        period_phrase_en = (
            f"These changes persisted across {periods} consecutive observation periods."
            if periods >= 2
            else "This change was observed in the most recent observation period."
        )
        period_phrase_hi = (
            f"ये बदलाव लगातार {periods} अवलोकन सप्ताहों से देखे जा रहे हैं।"
            if periods >= 2
            else "यह बदलाव हाल के अवलोकन सप्ताह में देखा गया है।"
        )

        summary_en = f"{joined_en}. {period_phrase_en}"
        summary_hi = f"{joined_hi}। {period_phrase_hi}"
        what_changed = "; ".join(s.delta_description_en for s in triggered_signals)
        why_initiated = (
            f"Multiple personal academic indicators shifted simultaneously over {max(periods, 1)} "
            f"observation period(s) with {baseline.confidence_level} baseline confidence, "
            "prompting a private, student-controlled Mirror check-in. This does not indicate a clinical diagnosis."
        )

    normal_pattern = (
        f"Attendance ~{b_att}%, LMS active {b_lms} days/week, "
        f"missed assignments ~{baseline.baseline_missed_assignments:.1f} per period."
    )
    current_pattern = f"Attendance {c_att}%, LMS active {c_lms} days/week, {missed} missed assignments recently."
    duration_text = (
        f"{periods} consecutive observation periods"
        if periods >= 2
        else ("1 recent observation period" if periods == 1 else "Within normal range")
    )

    contributing = [
        {
            "key": s.key,
            "label_en": s.label_en,
            "label_hi": s.label_hi,
            "triggered": s.triggered,
            "baseline_value": s.baseline_value,
            "current_value": s.current_value,
            "description_en": s.delta_description_en,
            "description_hi": s.delta_description_hi,
            "severity_score": s.severity_score,
        }
        for s in detection.signals
    ]

    return ExplanationPayload(
        summary_en=summary_en,
        summary_hi=summary_hi,
        what_changed=what_changed,
        normal_pattern=normal_pattern,
        current_pattern=current_pattern,
        duration_text=duration_text,
        contributing_indicators=contributing,
        why_initiated=why_initiated,
    )
