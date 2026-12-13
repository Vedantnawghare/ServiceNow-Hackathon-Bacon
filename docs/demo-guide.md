# BEACON End-to-End Hackathon Demo Guide

This walkthrough demonstrates the complete **Student → Explainable Detection → Private Mirror → Consent → ServiceNow Case → Counsellor Action → Student Status Sync** story in under 4 minutes.

## Seeded Synthetic Accounts

| Role | Name | Institutional ID | Email | Password |
|---|---|---|---|---|
| **Student** | Arjun Sharma | `UNI2024001` | `arjun.sharma@beacon-uni.edu` | `BeaconStudent!2025` |
| **Counsellor** | Priya Mehta | `ADV202401` | `priya.mehta@beacon-uni.edu` | `BeaconAdviser!2025` |
| **Counsellor 2 (RBAC test)** | Dr. Rajeshwari Nair | `ADV202402` | `rajeshwari.nair@beacon-uni.edu` | `BeaconAdviser!2025` |

## 6-Step Live Story

1. **Student Sign-In & Language Switch**
   - Open `http://localhost:5173/login`.
   - Toggle between **English** and **हिन्दी** in the top navigation bar to show immediate full-interface translation.
   - Click **Fill Student: Arjun Sharma (UNI2024001)** and sign in.

2. **Personalised Baseline & Explainability**
   - On `/student/dashboard`, observe Arjun's recent metrics vs his personal historical baseline (`92% → 56%` attendance, `5 → 2` LMS days/week, `3` missed assignments).
   - Open **My Usual Pattern** (`/student/my-pattern`) to view his `Established` baseline confidence and factual English/Hindi explanation.

3. **Private Mirror Check-in**
   - Click **Open Private Mirror** (`/student/mirror`).
   - Show the three non-judgemental options: **Talk to Someone**, **Just For Me**, and **Not Now**.
   - Optionally click the **Listen** button (speech synthesis) or test **Speak instead** (Web Speech API microphone) in the optional reflection box.
   - Select **Talk to Someone**.

4. **Tell Your Story Once & Consent Control**
   - Fill or voice-dictate the guided request form (`/student/support`).
   - Toggle sharing permissions (e.g., share baseline comparison, keep Mirror signals private or shared).
   - Click **Review**, inspect the **Student-Approved Support Summary**, check the explicit consent confirmation box, and submit.

5. **Never Wait Alone & ServiceNow Case Sync**
   - Arjun lands on `/student/cases/:id` showing his 6-step milestone tracker, `SNW-BWC-XXXXX` ServiceNow adapter reference, assigned adviser **Priya Mehta**, and automated **Day-3** and **Day-7** follow-ups.

6. **Counsellor Action & Real-Time Student Reflection**
   - Sign out and sign in as **Priya Mehta** (`ADV202401`).
   - Open Arjun's new case in **Wellbeing Cases** (`/counsellor/cases`).
   - Point out that only student-consented evidence is visible, plus the ServiceNow payload preview and restricted **Private Adviser Notes**.
   - Click **Schedule Appointment** and save a date/time.
   - Sign back in as **Arjun Sharma** — his **Never Wait Alone** tracker now reflects **Appointment scheduled** with the exact session time and notification!
