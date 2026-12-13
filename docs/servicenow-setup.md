# ServiceNow App Engine & Flow Designer Setup Guide

BEACON integrates directly with ServiceNow via `backend/app/integrations/servicenow.py`.

## 1. Custom Table Schema (`x_beacon_wellbeing_case`)

Create a scoped App Engine custom table in ServiceNow Studio named **BEACON Wellbeing Case** (`x_beacon_wellbeing_case`) with the following fields:

| Column Label | Column Name | Type | Description |
|---|---|---|---|
| Case Number | `u_case_number` | String (32) | BEACON case identifier (e.g., `BCN-2026-0101`) |
| Student Identifier | `u_student_identifier` | String (32) | Institutional student ID (e.g., `UNI2024001`) |
| Department | `u_department` | String (120) | Academic department |
| Support Category | `u_support_category` | Choice | `academic_pressure`, `university_adjustment`, etc. |
| Student Approved Summary | `u_student_approved_summary` | String (4000) | Explicit student-reviewed context |
| Preferred Contact Method | `u_preferred_contact_method` | Choice | Email, video session, in-person, phone, portal |
| Assigned Adviser | `u_assigned_adviser` | String (120) | Routed wellbeing adviser |
| Case Status | `u_case_status` | Choice | New, Assigned, Awaiting Initial Contact, Appointment Scheduled, Work in Progress, Closed Complete |
| Priority | `u_priority` | Choice | 3 - Moderate, 2 - High, 1 - Critical |
| Created Date | `u_created_date` | Date/Time | Submission timestamp |
| Follow-up Date | `u_follow_up_date` | Date/Time | Day-3 / Day-7 scheduled check-in date |
| Consent Confirmation Ref | `u_consent_confirmation_ref` | String (64) | Audit reference proving explicit consent |

## 2. Flow Designer Workflow

Configure a ServiceNow Flow Designer flow triggered on **Record Created / Updated** on `x_beacon_wellbeing_case`:
1. **Assignment & Routing**: Route based on capacity-aware adviser availability (`BEACON` pre-populates `u_assigned_adviser` or leaves `Pending Routing` for assignment group fallback).
2. **SLA Attachment**:
   - Standard / Elevated: Attach `24h Initial Adviser Contact SLA`.
   - Urgent Human Review (`1 - Critical`): Attach `4h Priority Human Outreach SLA` and send immediate email/SMS notification to on-call Student Wellbeing Duty Officer.
3. **Day-3 & Day-7 Follow-up Subflow**: Schedule reminder tasks at `+3 days` and `+7 days` unless `u_case_status` reaches `Closed Complete`.

## 3. Switching Between Simulation and Live ServiceNow Instance

In `backend/.env` (or Render environment variables):

```env
SERVICENOW_MODE=live
SERVICENOW_INSTANCE_URL=https://devXXXXXX.service-now.com
SERVICENOW_USERNAME=beacon.integration
SERVICENOW_PASSWORD=<your-service-account-password>
SERVICENOW_TABLE_NAME=x_beacon_wellbeing_case
SERVICENOW_FLOW_WEBHOOK_URL=
```

When `SERVICENOW_MODE=simulation` (the default for local evaluation without credentials), `ServiceNowAdapter` clearly marks every synced case as `servicenow_mode="simulation"` and `servicenow_sync_status="simulated"`, generating deterministic `SNW-BWC-XXXXX` reference numbers and full App Engine payload previews in the Counsellor Case Detail screen.
