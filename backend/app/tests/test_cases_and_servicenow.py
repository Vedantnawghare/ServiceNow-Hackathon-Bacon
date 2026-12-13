from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from app.integrations.servicenow import ServiceNowAdapter
from app.tests.conftest import login_token


def test_servicenow_adapter_simulation_and_mocked_live():
    adapter = ServiceNowAdapter()
    payload = adapter.build_table_payload(
        case_number="BCN-2026-0999",
        student_identifier="UNI2024001",
        department_name="Computer Science",
        support_category="academic_pressure",
        student_approved_summary="Test approved summary",
        preferred_contact_method="university_email",
        assigned_adviser_name="Priya Mehta",
        case_status="adviser_assigned",
        priority="elevated",
        created_at=datetime.now(timezone.utc),
        follow_up_date=datetime.now(timezone.utc) + timedelta(days=3),
        consent_confirmation_ref="CNS-TEST-123",
    )

    sim_res = adapter.create_wellbeing_case(payload, sequence_hint=999)
    assert sim_res.mode == "simulation"
    assert sim_res.sync_status == "simulated"
    assert sim_res.number == "SNW-BWC-00999"

    # Mocked live ServiceNow REST API test
    with patch.object(ServiceNowAdapter, "is_live_configured", new=True), patch("httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"result": {"sys_id": "sn_live_sys_123", "number": "BWC000999"}}
        mock_resp.raise_for_status.return_value = None
        mock_client.post.return_value = mock_resp
        mock_client_cls.return_value.__enter__.return_value = mock_client

        adapter.settings.SERVICENOW_INSTANCE_URL = "https://mock-instance.service-now.com"
        adapter.settings.SERVICENOW_USERNAME = "api_user"
        adapter.settings.SERVICENOW_PASSWORD = "api_password"
        live_res = adapter.create_wellbeing_case(payload, sequence_hint=999)
        assert live_res.mode == "live"
        assert live_res.sync_status == "synced"
        assert live_res.sys_id == "sn_live_sys_123"


def test_end_to_end_arjun_to_priya_workflow(client):
    arjun_token = login_token(client, "UNI2024001", "BeaconStudent!2025")
    priya_token = login_token(client, "ADV202401", "BeaconAdviser!2025")

    # 1. Arjun checks Mirror and submits a consent-approved support request (with signals=False to test privacy gating)
    mirror = client.get(
        "/api/v1/student/mirror",
        headers={"Authorization": f"Bearer {arjun_token}"},
    ).json()

    create_resp = client.post(
        "/api/v1/student/support-requests",
        headers={"Authorization": f"Bearer {arjun_token}"},
        json={
            "category": "academic_pressure",
            "what_happened": "I have missed labs due to personal stress and would like guidance catching up.",
            "preferred_support_type": "Wellbeing & academic planning conversation",
            "preferred_contact_method": "video_session",
            "availability": "Tuesday and Thursday afternoons",
            "share_engagement_summary": True,
            "share_baseline_comparison": True,
            "share_explainable_signals": False,
            "consent_confirmed": True,
            "student_approved_summary": "Missed recent labs due to personal stress; open to video chat on Tue/Thu afternoons.",
            "mirror_notification_id": mirror["id"] if mirror else None,
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    case_data = create_resp.json()
    case_id = case_data["id"]
    assert case_data["servicenow_number"].startswith("SNW-BWC-")
    assert len(case_data["followups"]) == 2  # Day 3 and Day 7

    # 2. Priya opens the case and verifies consent-gated signals are respected (explainability is None because Arjun kept it False!)
    priya_detail = client.get(
        f"/api/v1/counsellor/cases/{case_id}",
        headers={"Authorization": f"Bearer {priya_token}"},
    )
    assert priya_detail.status_code == 200
    detail_json = priya_detail.json()
    assert detail_json["baseline"] is not None
    assert detail_json["explainability"] is None  # Strictly gated by student consent!

    # 3. Priya schedules an appointment and adds a private note
    appt_time = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    update_resp = client.post(
        f"/api/v1/counsellor/cases/{case_id}/action",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"action": "schedule_appointment", "appointment_at": appt_time},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "appointment_scheduled"

    note_resp = client.post(
        f"/api/v1/counsellor/cases/{case_id}/notes",
        headers={"Authorization": f"Bearer {priya_token}"},
        json={"note_text": "Private adviser preparation note: discuss flexible lab submission."},
    )
    assert note_resp.status_code == 201

    # 4. Arjun sees the appointment status update in his portal, and NEVER sees private adviser notes
    arjun_case = client.get(
        f"/api/v1/student/support-requests/{case_id}",
        headers={"Authorization": f"Bearer {arjun_token}"},
    ).json()
    assert arjun_case["status"] == "appointment_scheduled"
    assert arjun_case["appointment_at"] is not None
    assert "private_notes" not in arjun_case

    # 5. Aggregate insights enforce minimum cohort size >= 5
    insights = client.get(
        "/api/v1/counsellor/insights",
        headers={"Authorization": f"Bearer {priya_token}"},
    ).json()
    assert insights["min_cohort_threshold"] >= 5
    for cohort in insights["by_department"]:
        assert cohort["student_count"] >= 5
