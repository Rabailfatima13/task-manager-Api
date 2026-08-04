def test_login_success(client, created_user):
    response = client.post(
        "/auth/login",
        data={"username": created_user["email"], "password": "password123"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str) and data["access_token"]


def test_login_nonexistent_user(client):
    response = client.post(
        "/auth/login",
        data={"username": "nobody@example.com", "password": "password123"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_protected_endpoint_requires_token(client):
    response = client.get("/users/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_protected_endpoint_rejects_malformed_token(client):
    response = client.get(
        "/users/me", headers={"Authorization": "Bearer not-a-real-token"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_protected_endpoint_rejects_token_for_deleted_user(client, admin_headers):
    # Register a throwaway user, log in, then have an admin delete them —
    # their previously issued token should no longer resolve to anyone.
    email = "vanishing-user@example.com"
    client.post("/users/", json={"email": email, "password": "password123"})
    login = client.post(
        "/auth/login", data={"username": email, "password": "password123"}
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    user_id = client.get("/users/me", headers=headers).json()["id"]
    client.delete(f"/users/{user_id}", headers=admin_headers)

    response = client.get("/users/me", headers=headers)

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"
