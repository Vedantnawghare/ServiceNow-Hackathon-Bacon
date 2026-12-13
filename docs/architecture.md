# BEACON System Architecture

## Overview
**BEACON** (Notice the Change. Understand the Context. Support Before Crisis.) is an explainable, consent-controlled student wellbeing early-warning platform designed for ServiceNow Virtual Co-Innovation Day (Track 02 — Early Warning System).

```
┌───────────────────────────┐        HTTPS / JSON        ┌──────────────────────────────┐
│  React + TypeScript SPA   │ ◄────────────────────────► │     FastAPI Backend API      │
│  Tailwind + shadcn/ui     │                            │  Argon2 + JWT + RBAC Guards  │
│  EN/HI i18n + Web Speech  │                            └──────────────┬───────────────┘
└───────────────────────────┘                                           │
                                       ┌────────────────────────────────┼───────────────────────────────┐
                                       ▼                                ▼                               ▼
                        ┌──────────────────────────┐     ┌────────────────────────────┐   ┌───────────────────────────┐
                        │   PostgreSQL Database    │     │  Explainable ML Engine     │   │   ServiceNow Adapter      │
                        │  17 Relational Tables    │     │  Pandas + NumPy + sklearn  │   │  App Engine Custom Table  │
                        │  Role-Isolated Notes     │     │  Personal Baseline + Rules │   │  REST Table API & Flows   │
                        └──────────────────────────┘     └────────────────────────────┘   └───────────────────────────┘
```

## Key Architectural Principles

1. **Personalised Baseline (No Universal Cutoffs)**
   - Every student's recent academic activity (attendance, LMS engagement days, missed assignments, participation) is compared only against their own rolling historical baseline (`PersonalBaseline`).
   - Baseline confidence progresses from `learning` (< 3 periods) → `provisional` (3–5 periods) → `established` (≥ 6 periods). Strong alerts are suppressed during `learning`.

2. **Explainable Early Warning Engine (`backend/app/analytics/`)**
   - Combines transparent rule-based statistical deviation checks (magnitude, consecutive persistence, multi-signal corroboration, gradual decline) with an auxiliary `IsolationForest` anomaly score when ≥ 5 periods exist.
   - Generates structured bilingual explanations answering: *What changed? Normal pattern? Current pattern? Duration? Contributing indicators? Why initiated?*

3. **Zero Surveillance & Non-Diagnostic Safeguards**
   - Never collects social media, microphone recordings, camera feeds, or GPS tracking.
   - Never displays clinical diagnoses or mental-health risk percentages.
   - Warning Level 3 (`Urgent Human Review`) is reserved exclusively for human-initiated safety reports and never triggered automatically by engagement anomalies.
   - Ignoring or snoozing a Mirror check-in (`Not Now` / `Just For Me`) never alerts staff or creates a case.

4. **Strict Role-Based Data Isolation**
   - `CounsellorNote` records are stored in an isolated table never serialized to student endpoints.
   - Engagement signals (`EngagementObservation`, `PersonalBaseline`, `ExplainabilityRecord`) are withheld from advisers unless the student explicitly toggles sharing consent on their support request.
   - Aggregate university insights enforce a minimum cohort threshold (`MIN_AGGREGATE_COHORT_SIZE >= 5`) to prevent re-identification.
