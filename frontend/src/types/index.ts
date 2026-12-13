export type Language = 'en' | 'hi';
export type UserRole = 'student' | 'counsellor';

export interface UserProfile {
  id: number;
  institutional_id: string;
  email: string;
  role: UserRole;
  full_name: string;
  preferred_language: Language;
  voice_input_enabled: boolean;
  department_name?: string | null;
  department_name_hi?: string | null;
  academic_year?: string | null;
  program_name?: string | null;
  staff_title?: string | null;
  office_location?: string | null;
  last_login_at?: string | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserProfile;
}

export interface ObservationPoint {
  period_index: number;
  period_label: string;
  period_start: string;
  period_end: string;
  attendance_pct: number;
  lms_active_days: number;
  lms_sessions: number;
  assignments_due: number;
  assignments_submitted: number;
  assignments_missed: number;
  participation_score: number;
}

export interface BaselineSummary {
  baseline_attendance_pct: number;
  baseline_lms_days: number;
  baseline_missed_assignments: number;
  baseline_participation_score: number;
  observation_count: number;
  confidence_level: 'learning' | 'provisional' | 'established';
  updated_at: string;
}

export interface ExplainabilityIndicator {
  key: string;
  label_en: string;
  label_hi: string;
  triggered: boolean;
  baseline_value: string;
  current_value: string;
  description_en: string;
  description_hi: string;
  severity_score: number;
}

export interface ExplainabilitySummary {
  warning_level: number;
  level_label: string;
  summary_en: string;
  summary_hi: string;
  what_changed: string;
  normal_pattern: string;
  current_pattern: string;
  duration_text: string;
  why_initiated: string;
  contributing_indicators: ExplainabilityIndicator[];
  detected_at: string;
}

export interface MirrorEvidenceItem {
  key: string;
  label_en: string;
  label_hi: string;
  description_en: string;
  description_hi: string;
  baseline_value: string;
  current_value: string;
}

export interface MirrorNotification {
  id: number;
  title_en: string;
  title_hi: string;
  message_en: string;
  message_hi: string;
  evidence: MirrorEvidenceItem[];
  status: 'active' | 'responded' | 'snoozed' | 'dismissed';
  snoozed_until?: string | null;
  created_at: string;
}

export interface ConsentRecord {
  engagement_analytics_enabled: boolean;
  mirror_checkins_enabled: boolean;
  share_baseline_with_adviser: boolean;
  share_signals_with_adviser: boolean;
  allow_followup_reminders: boolean;
  consent_version: string;
  consent_reference: string;
  updated_at: string;
}

export interface StudentDashboard {
  student_name: string;
  first_name: string;
  student_code: string;
  department_name: string;
  department_name_hi: string;
  academic_year: string;
  program_name: string;
  current_metrics: {
    attendance_pct: number;
    lms_active_days: number;
    assignments_submitted_recent: number;
    assignments_due_recent: number;
    assignments_missed_recent: number;
    participation_score: number;
  };
  baseline: BaselineSummary | null;
  observations: ObservationPoint[];
  active_mirror: MirrorNotification | null;
  active_cases_count: number;
  unread_notifications_count: number;
  consent: ConsentRecord;
}

export interface MyPatternData {
  baseline: BaselineSummary | null;
  observations: ObservationPoint[];
  latest_explanation: ExplainabilitySummary | null;
  disclaimer_en: string;
  disclaimer_hi: string;
}

export interface CaseTimelineEntry {
  id: number;
  actor_role: string;
  action_type: string;
  previous_status?: string | null;
  new_status?: string | null;
  message_en: string;
  message_hi: string;
  created_at: string;
}

export interface FollowUpReminder {
  id: number;
  reminder_type: string;
  due_at: string;
  status: string;
  note?: string | null;
}

export interface SupportRequest {
  id: number;
  case_number: string;
  category: string;
  status:
    | 'submitted'
    | 'adviser_assigned'
    | 'initial_contact_pending'
    | 'appointment_scheduled'
    | 'support_in_progress'
    | 'closed';
  priority: 'standard' | 'elevated' | 'urgent_human_review';
  preferred_support_type: string;
  preferred_contact_method: string;
  availability: string;
  student_approved_summary: string;
  share_engagement_summary: boolean;
  share_baseline_comparison: boolean;
  share_explainable_signals: boolean;
  consent_reference: string;
  assigned_adviser_name?: string | null;
  assigned_adviser_title?: string | null;
  assigned_adviser_office?: string | null;
  is_worsening_reported: boolean;
  servicenow_number?: string | null;
  servicenow_mode: string;
  servicenow_sync_status: string;
  appointment_at?: string | null;
  created_at: string;
  updated_at: string;
  timeline: CaseTimelineEntry[];
  followups: FollowUpReminder[];
}

export interface NotificationItem {
  id: number;
  title_en: string;
  title_hi: string;
  body_en: string;
  body_hi: string;
  link_path?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface CounsellorCaseSummary {
  id: number;
  case_number: string;
  student_code: string;
  student_name: string;
  department_name: string;
  academic_year: string;
  category: string;
  status: SupportRequest['status'];
  priority: SupportRequest['priority'];
  assigned_counsellor_id?: number | null;
  assigned_adviser_name?: string | null;
  is_worsening_reported: boolean;
  servicenow_number?: string | null;
  servicenow_mode: string;
  created_at: string;
  updated_at: string;
}

export interface CounsellorDashboard {
  adviser_name: string;
  adviser_title: string;
  is_available: boolean;
  stats: {
    assigned_cases: number;
    new_requests: number;
    awaiting_contact: number;
    followups_due: number;
    completed_requests: number;
  };
  recent_cases: CounsellorCaseSummary[];
  due_followups_count: number;
  unread_notifications_count: number;
}

export interface CounsellorNote {
  id: number;
  counsellor_id: number;
  author_name: string;
  note_text: string;
  created_at: string;
}

export interface CounsellorCaseDetail {
  id: number;
  case_number: string;
  student_code: string;
  student_name: string;
  student_email: string;
  department_name: string;
  academic_year: string;
  program_name: string;
  category: string;
  status: SupportRequest['status'];
  priority: SupportRequest['priority'];
  preferred_support_type: string;
  preferred_contact_method: string;
  availability: string;
  student_approved_summary: string;
  consent_reference: string;
  share_engagement_summary: boolean;
  share_baseline_comparison: boolean;
  share_explainable_signals: boolean;
  is_worsening_reported: boolean;
  assigned_counsellor_id?: number | null;
  assigned_adviser_name?: string | null;
  servicenow_sys_id?: string | null;
  servicenow_number?: string | null;
  servicenow_mode: string;
  servicenow_sync_status: string;
  servicenow_payload: Record<string, unknown>;
  appointment_at?: string | null;
  created_at: string;
  updated_at: string;
  engagement_observations?: ObservationPoint[] | null;
  baseline?: BaselineSummary | null;
  explainability?: ExplainabilitySummary | null;
  timeline: CaseTimelineEntry[];
  followups: FollowUpReminder[];
  private_notes: CounsellorNote[];
}

export interface CounsellorFollowUpRow {
  id: number;
  support_request_id: number;
  case_number: string;
  student_name: string;
  student_code: string;
  reminder_type: string;
  due_at: string;
  status: 'pending' | 'sent' | 'completed' | 'cancelled';
  note?: string | null;
}

export interface CohortTrend {
  cohort_label: string;
  student_count: number;
  avg_attendance_pct: number;
  avg_lms_days: number;
  active_support_requests: number;
}

export interface AggregateInsights {
  min_cohort_threshold: number;
  privacy_note_en: string;
  privacy_note_hi: string;
  by_department: CohortTrend[];
  by_academic_year: CohortTrend[];
  suppressed_cohorts_count: number;
}

export interface Department {
  id: number;
  code: string;
  name: string;
  name_hi: string;
  support_email: string;
}
