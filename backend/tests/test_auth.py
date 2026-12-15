def register_user(client, name="Jane Doe", email="jane@example.com", password="Password123!"):
    return client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )


def test_register_login_and_me(client):
    res = register_user(client)
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["access_token"]
    assert data["user"]["email"] == "jane@example.com"

    # Duplicate email returns 409
    dup = register_user(client)
    assert dup.status_code == 409

    # Login succeeds
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "jane@example.com", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Protected /me endpoint
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["name"] == "Jane Doe"

    # Logout endpoint
    out_res = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert out_res.status_code == 200


def test_protected_routes_and_user_authorization(client):
    # Unauthenticated request denied
    assert client.get("/api/v1/interviews").status_code == 401
    assert client.get("/api/v1/analytics/dashboard").status_code == 401

    user_a = register_user(client, name="User A", email="a@example.com").json()
    user_b = register_user(client, name="User B", email="b@example.com").json()

    headers_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    # User A creates an interview
    iv = client.post(
        "/api/v1/interviews",
        headers=headers_a,
        json={
            "interview_type": "technical",
            "difficulty": "intermediate",
            "domain": "Python",
            "num_questions": 2,
        },
    )
    assert iv.status_code == 201
    iv_id = iv.json()["id"]

    # User B cannot read, start, submit, delete, or view status/report of User A's interview
    assert client.get(f"/api/v1/interviews/{iv_id}", headers=headers_b).status_code == 403
    assert client.post(f"/api/v1/interviews/{iv_id}/start", headers=headers_b).status_code == 403
    assert client.get(f"/api/v1/interviews/{iv_id}/status", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/interviews/{iv_id}", headers=headers_b).status_code == 403
