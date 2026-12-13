"""Domain constants, enums, and status mappings for BEACON."""

from enum import Enum


class UserRole(str, Enum):
    STUDENT = "student"
    COUNSELLOR = "counsellor"


class BaselineConfidence(str, Enum):
    LEARNING = "learning"
    PROVISIONAL = "provisional"
    ESTABLISHED = "established"


class WarningLevel(int, Enum):
    NORMAL = 0
    OBSERVATION = 1
    ATTENTION_REQUIRED = 2
    URGENT_HUMAN_REVIEW = 3


WARNING_LEVEL_LABELS = {
    WarningLevel.NORMAL: "Normal",
    WarningLevel.OBSERVATION: "Observation",
    WarningLevel.ATTENTION_REQUIRED: "Attention Required",
    WarningLevel.URGENT_HUMAN_REVIEW: "Urgent Human Review",
}


class MirrorStatus(str, Enum):
    ACTIVE = "active"
    RESPONDED = "responded"
    SNOOZED = "snoozed"
    DISMISSED = "dismissed"


class MirrorChoice(str, Enum):
    TALK_TO_SOMEONE = "talk_to_someone"
    JUST_FOR_ME = "just_for_me"
    NOT_NOW = "not_now"


class SupportCategory(str, Enum):
    ACADEMIC_PRESSURE = "academic_pressure"
    UNIVERSITY_ADJUSTMENT = "university_adjustment"
    PERSONAL_CIRCUMSTANCES = "personal_circumstances"
    SOCIAL_CAMPUS_ADJUSTMENT = "social_campus_adjustment"
    STUDY_DIFFICULTIES = "study_difficulties"
    OTHER = "other"
    PREFER_NOT_TO_DISCLOSE = "prefer_not_to_disclose"


class CaseStatus(str, Enum):
    SUBMITTED = "submitted"
    ADVISER_ASSIGNED = "adviser_assigned"
    INITIAL_CONTACT_PENDING = "initial_contact_pending"
    APPOINTMENT_SCHEDULED = "appointment_scheduled"
    SUPPORT_IN_PROGRESS = "support_in_progress"
    CLOSED = "closed"


class CasePriority(str, Enum):
    STANDARD = "standard"
    ELEVATED = "elevated"
    URGENT_HUMAN_REVIEW = "urgent_human_review"


class ContactMethod(str, Enum):
    UNIVERSITY_EMAIL = "university_email"
    PHONE_CALL = "phone_call"
    VIDEO_SESSION = "video_session"
    IN_PERSON = "in_person"
    SECURE_MESSAGE = "secure_message"
