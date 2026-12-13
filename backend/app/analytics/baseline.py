from dataclasses import dataclass
from typing import Sequence

import numpy as np
import pandas as pd

from app.core.constants import BaselineConfidence


@dataclass
class BaselineStats:
    baseline_attendance_pct: float
    attendance_std: float
    baseline_lms_days: float
    lms_std: float
    baseline_missed_assignments: float
    baseline_participation_score: float
    observation_count: int
    confidence_level: str


def determine_confidence(observation_count: int) -> str:
    if observation_count < 3:
        return BaselineConfidence.LEARNING.value
    if observation_count < 6:
        return BaselineConfidence.PROVISIONAL.value
    return BaselineConfidence.ESTABLISHED.value


def compute_personal_baseline(observations: Sequence) -> BaselineStats:
    """
    Compute a personalised rolling historical baseline for an individual student.

    When >= 6 observation periods exist, the reference baseline is computed from the
    preceding historical window (excluding the most recent 2 observation periods if
    comparing recent shift, or using robust median/mean across established history)
    so a sudden recent drop does not immediately mask the student's normal pattern.
    """
    if not observations:
        return BaselineStats(
            baseline_attendance_pct=0.0,
            attendance_std=5.0,
            baseline_lms_days=0.0,
            lms_std=1.0,
            baseline_missed_assignments=0.0,
            baseline_participation_score=0.0,
            observation_count=0,
            confidence_level=BaselineConfidence.LEARNING.value,
        )

    ordered = sorted(observations, key=lambda o: o.period_index)
    df = pd.DataFrame(
        [
            {
                "period_index": o.period_index,
                "attendance_pct": float(o.attendance_pct),
                "lms_active_days": float(o.lms_active_days),
                "assignments_missed": float(o.assignments_missed),
                "participation_score": float(o.participation_score),
            }
            for o in ordered
        ]
    )

    n = len(df)
    confidence = determine_confidence(n)

    # Use established prior periods (all except the latest 2) when enough history exists
    # so recent disruption is measured against the student's established personal norm.
    history_df = df.iloc[:-2] if n >= 6 else df

    att_mean = float(np.round(history_df["attendance_pct"].mean(), 1))
    att_std = float(np.round(max(history_df["attendance_pct"].std(ddof=0), 3.0), 2))
    lms_mean = float(np.round(history_df["lms_active_days"].mean(), 1))
    lms_std = float(np.round(max(history_df["lms_active_days"].std(ddof=0), 0.6), 2))
    missed_mean = float(np.round(history_df["assignments_missed"].mean(), 2))
    part_mean = float(np.round(history_df["participation_score"].mean(), 1))

    return BaselineStats(
        baseline_attendance_pct=att_mean,
        attendance_std=att_std,
        baseline_lms_days=lms_mean,
        lms_std=lms_std,
        baseline_missed_assignments=missed_mean,
        baseline_participation_score=part_mean,
        observation_count=n,
        confidence_level=confidence,
    )
