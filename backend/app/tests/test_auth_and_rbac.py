from app.tests.conftest import login_token


def test_student_and_counsellor_login(client):
    # Student login by institutional ID
    r1 = client.post(
        "/api/v1/auth/login",
        json={"identifier": "UNI2024001", "password": "BeaconStudent!2025"},
    )
    assert r1.status_code == 200
    data1 = r1.json()
    assert data1["user"]["role"] == "student"
    assert data1["user"]["full_name"] == "Arjun Sharma"

    # Counsellor login by email
    r2 = client.post(
        "/api/v1/auth/login",
        json={"identifier": "priya.mehta@beacon-uni.edu", "password": "BeaconAdviser!2025"},
    )
    assert r2.status_code == 200
    data2 = r2.json()
    assert data2["user"]["role"] == "counsellor"
    assert data2["user"]["full_name"] == "Priya Mehta"

    # Invalid password
    r_bad = client.post(
        "/api/v1/auth/login",
        json={"identifier": "UNI2024001", "password": "WrongPassword123"},
    )
    assert r_bad.status_code == 401


def test_role_based_access_control(client):
    student_token = login_token(client, "UNI2024001", "BeaconStudent!2025")
    priya_token = login_token(client, "ADV202401", "BeaconAdviser!2025")

    # Student cannot access counsellor endpoints
    r_stud_to_couns = client.get(
        "/api/v1/counsellor/dashboard",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert r_stud_to_couns.status_code == 403

    # Counsellor cannot access student endpoints
    r_couns_to_stud = client.get(
        "/api/v1/student/dashboard",
        headers={"Authorization": f"Bearer {priya_token}"},
    )
    assert r_couns_to_stud.status_code == 403

    # Unauthenticated access rejected
    r_unauth = client.get("/api/v1/student/dashboard")
    assert r_unauth.status_code == 401


def test_cross_student_and_cross_counsellor_isolation(client):
    arjun_token = login_token(client, "UNI2024001", "BeaconStudent!2025")
    priya_token = login_token(client, "ADV202401", "BeaconAdviser!2025")

    # Priya can list her accessible cases
    cases_resp = client.get(
        "/api/v1/counsellor/cases",
        headers={"Authorization": f"Bearer {priya_token}"},
    )
    assert cases_resp.status_code == 200
    priya_case_ids = [c["id"] for c in cases_resp.json()]
    assert len(priya_case_ids) >= 2

    # Arjun cannot view Rohan's case (ID 1)
    r_arjun_rohan = client.get(
        f"/api/v1/student/support-requests/{priya_case_ids[0]}",
        headers={"Authorization": f"Bearer {arjun_token}"},
    )
    assert r_arjun_rohan.status_code == 403

    # Priya cannot view Case 3 assigned to Dr. Rajeshwari Nair
    rajeshwari_token = login_token(client, "ADV202402", "BeaconAdviser!2025")
    raj_cases = client.get(
        "/api/v1/counsellor/cases",
        headers={"Authorization": f"Bearer {rajeshwari_token}"},
    ).json()
    raj_only_case = next(c for c in raj_cases if c["assigned_adviser_name"] == "Dr. Rajeshwari Nair")

    r_priya_forbidden = client.get(
        f"/api/v1/counsellor/cases/{raj_only_case['id']}",
        headers={"Authorization": f"Bearer {priya_token}"},
    )
    assert r_priya_forbidden.status_code == 403
