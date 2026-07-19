def test_create_user(client, unique_email):
    response = client.post(
        "/users/",
        json={"email": unique_email, "password": "password123"},
    )

    assert response.status_code == 201

    data = response.json()
    assert data["email"] == unique_email
    assert "id" in data


def test_get_users(client, created_user):
    response = client.get("/users/")

    assert response.status_code == 200

    users = response.json()
    emails = [user["email"] for user in users]
    assert created_user["email"] in emails


def test_get_user_by_id(client, created_user):
    response = client.get(f"/users/{created_user['id']}")

    assert response.status_code == 200
    assert response.json()["email"] == created_user["email"]


def test_get_user_not_found(client):
    response = client.get("/users/99999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_duplicate_email(client, created_user):
    response = client.post(
        "/users/",
        json={"email": created_user["email"], "password": "password123"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_delete_user(client, created_user):
    response = client.delete(f"/users/{created_user['id']}")

    assert response.status_code == 204

    # The user should no longer exist.
    follow_up = client.get(f"/users/{created_user['id']}")
    assert follow_up.status_code == 404


def test_delete_user_not_found(client):
    response = client.delete("/users/99999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
