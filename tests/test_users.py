def test_create_user(client, unique_email):
    response = client.post(
        "/users/",
        json={"email": unique_email, "password": "password123"},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["email"] == unique_email
    assert "id" in data


def test_create_user_invalid_email(client):
    response = client.post(
        "/users/",
        json={"email": "not-an-email", "password": "password123"},
    )

    assert response.status_code == 422


def test_create_user_password_too_short(client, unique_email):
    response = client.post(
        "/users/",
        json={"email": unique_email, "password": "short"},
    )

    assert response.status_code == 422


def test_get_users(client, created_user, admin_headers):
    response = client.get("/users/", headers=admin_headers)

    assert response.status_code == 200

    users = response.json()
    emails = [user["email"] for user in users]
    assert created_user["email"] in emails


def test_get_users_unauthorized(client):
    response = client.get("/users/")

    assert response.status_code == 401


def test_get_users_forbidden_for_regular_user(client, auth_headers):
    response = client.get("/users/", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_get_user_by_id(client, created_user, admin_headers):
    response = client.get(f"/users/{created_user['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["email"] == created_user["email"]


def test_get_user_forbidden_for_regular_user(client, created_user, auth_headers):
    response = client.get(f"/users/{created_user['id']}", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


def test_get_user_not_found(client, admin_headers):
    response = client.get("/users/99999999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_read_current_user(client, created_user, auth_headers):
    response = client.get("/users/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"] == created_user["email"]


def test_login_wrong_password(client, created_user):
    response = client.post(
        "/auth/login",
        data={"username": created_user["email"], "password": "wrongpass"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_duplicate_email(client, created_user):
    response = client.post(
        "/users/",
        json={"email": created_user["email"], "password": "password123"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_delete_user(client, admin_headers):
    # Delete a separate target user so the caller's own token stays valid.
    target = client.post(
        "/users/",
        json={"email": "delete-target@example.com", "password": "password123"},
    ).json()

    response = client.delete(f"/users/{target['id']}", headers=admin_headers)

    assert response.status_code == 204

    # The user should no longer exist.
    follow_up = client.get(f"/users/{target['id']}", headers=admin_headers)
    assert follow_up.status_code == 404


def test_delete_user_not_found(client, admin_headers):
    response = client.delete("/users/99999999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_delete_user_forbidden_for_regular_user(client, created_user, auth_headers):
    response = client.delete(
        f"/users/{created_user['id']}", headers=auth_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"
