# BEACON — AI-Powered Personalised Student Wellbeing Early Warning System

> **Notice the Change. Understand the Context. Support Before Crisis.**

Built for **ServiceNow Virtual Co-Innovation Day — Track 02: Early Warning System**.

BEACON helps universities detect meaningful shifts in a student's own academic engagement routine, check in privately without stigma or clinical labelling, respect explicit student consent, and route support requests to human wellbeing advisers via ServiceNow case workflows.

---

## Core Capabilities

- **Personalised Baseline & Explainable Detection (`Pandas`, `NumPy`, `Scikit-learn`)**: Learns each student's individual historical rhythm (`learning`, `provisional`, `established`) rather than applying universal thresholds. Explains *what changed*, *normal vs current pattern*, *duration*, and *contributing indicators* in plain English and Hindi.
- **Mirror — Private Student Check-in**: Gives students full agency with three clear paths: **Talk to Someone**, **Just For Me** (private self-help), or **Not Now** (7-day gentle snooze with zero staff alerts).
- **Tell Your Story Once & Explicit Consent Gate**: Students review and approve their summary and toggle exactly what engagement/baseline context an adviser may view before submission.
- **Never Wait Alone Tracker**: Live 6-stage milestone tracker, automated Day-3 and Day-7 follow-up reminders, and a safety-first route to request priority human attention.
- **Counsellor Workspace & Anonymised Trends**: Capacity-aware case routing, case workflow actions, isolated private adviser notes, follow-up queue, and cohort-thresholded (`>= 5` students) university insights.
- **ServiceNow App Engine Adapter**: Syncs consented requests to custom table `x_beacon_wellbeing_case` via REST Table API & Flow Designer, with a clearly labelled simulation mode when instance credentials are absent.
- **Bilingual (English & हिन्दी) + Web Speech Voice Input**: Instant language switching across the entire UI, plus `en-IN` / `hi-IN` speech-to-text microphone support and optional read-aloud synthesis.

---

## Project Structure

```text
beacon/
├── frontend/                 # React + TypeScript + Vite + Tailwind + Recharts
├── backend/                  # FastAPI + SQLAlchemy + Alembic + Analytics + ServiceNow Adapter
├── docs/
│   ├── architecture.md       # System design & ethical safeguards
│   ├── servicenow-setup.md   # App Engine table & Flow Designer setup
│   └── demo-guide.md         # Step-by-step hackathon demo script
├── .env.example              # Environment configuration template
├── render.yaml               # Render deployment blueprint (backend)
└── README.md
```

---

## Quick Start (Local Development)

### 1. Environment Setup

Copy `.env.example` to `.env` (or `backend/.env`) if customising PostgreSQL or ServiceNow credentials. By default in development mode, if local PostgreSQL is not running, the backend logs a warning and falls back to `backend/beacon_local.db` (SQLite) while preserving full PostgreSQL + Alembic schema parity.

### 2. Start the Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DISABLE_SQLALCHEMY_CEXT="1"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API Docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/v1/system/health`

### 3. Start the Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

- Open `http://localhost:5173`

### 4. Run Backend Tests

```powershell
cd backend
$env:DISABLE_SQLALCHEMY_CEXT="1"
.\.venv\Scripts\python.exe -m pytest app/tests -v
```

---

## Seeded Demo Credentials (Synthetic Data)

> All seeded accounts and engagement histories are clearly marked synthetic demonstration data.

| Role | Name | Institutional ID | University Email | Password |
|---|---|---|---|---|
| **Student (Primary Demo)** | Arjun Sharma | `UNI2024001` | `arjun.sharma@beacon-uni.edu` | `BeaconStudent!2025` |
| **Counsellor (Primary Demo)** | Priya Mehta | `ADV202401` | `priya.mehta@beacon-uni.edu` | `BeaconAdviser!2025` |
| **Counsellor (Secondary RBAC)** | Dr. Rajeshwari Nair | `ADV202402` | `rajeshwari.nair@beacon-uni.edu` | `BeaconAdviser!2025` |

See [docs/demo-guide.md](docs/demo-guide.md) for the complete 4-minute evaluation script and [docs/servicenow-setup.md](docs/servicenow-setup.md) for connecting a live ServiceNow developer instance.
