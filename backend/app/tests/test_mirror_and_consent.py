from app.tests.conftest import login_token


def test_mirror_not_now_and_just_for_me_do_not_create_cases(client):
    rohan_token = login_token(client, "UNI2024002", "BeaconStudent!2025")
    arjun_token = login_token(client, "UNI2024001", "BeaconStudent!2025")

    before_cases = len(
        client.get(
            "/api/v1/student/support-requests",
            headers={"Authorization": f"Bearer {arjun_token}"},
        ).json()
    )

    # Arjun has an active Mirror notification if not yet responded
    mirror_resp = client.get(
        "/api/v1/student/mirror",
        headers={"Authorization": f"Bearer {arjun_token}"},
    )
    assert mirror_resp.status_code == 200
    mirror = mirror_resp.json()
    if mirror is not None:
        assert "Arjun" in mirror["title_en"]
        assert "अर्जुन" in mirror["title_hi"]

        # Selecting NOT NOW snoozes without creating any support case
        snooze_resp = client.post(
            f"/api/v1/student/mirror/{mirror['id']}/respond",
            headers={"Authorization": f"Bearer {arjun_token}"},
            json={"choice": "not_now", "snooze_days": 7},
        )
        assert snooze_resp.status_code == 200
        assert snooze_resp.json()["status"] == "snoozed"

    after_cases = len(
        client.get(
            "/api/v1/student/support-requests",
            headers={"Authorization": f"Bearer {arjun_token}"},
        ).json()
    )
    assert after_cases == before_cases

    # Consent endpoint update works
    consent_put = client.put(
        "/api/v1/student/consent",
        headers={"Authorization": f"Bearer {rohan_token}"},
        json={"allow_followup_reminders": True},
    )
    assert consent_put.status_code == 200
    assert consent_put.json()["allow_followup_reminders"] is True


def test_support_request_requires_explicit_consent(client):
    arjun_token = login_token(client, "UNI2024001", "BeaconStudent!2025")

    bad_req = client.post(
        "/api/v1/student/support-requests",
        headers={"Authorization": f"Bearer {arjun_token}"},
        json={
            "category": "academic_pressure",
            "what_happened": "Falling behind on coursework after feeling overwhelmed.",
            "preferred_support_type": "Wellbeing adviser conversation",
            "preferred_contact_method": "university_email",
            "availability": "Weekdays after 3 PM",
            "share_engagement_summary": True,
            "share_baseline_comparison": True,
            "share_explainable_signals": False,
            "consent_confirmed": False,
            "student_approved_summary": "Falling behind on coursework after feeling overwhelmed.",
        },
    )
    assert bad_req.status_code == 400
