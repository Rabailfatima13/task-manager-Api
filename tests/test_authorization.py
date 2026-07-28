def _make_user_headers(client, email):
    """Register a regular user and return their Bearer auth header."""
    client.post("/users/", json={"email": email, "password": "password123"})
    token = client.post(
        "/auth/login",
        data={"username": email, "password": "password123"},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_user_cannot_access_another_users_task(client, created_task):
    other = _make_user_headers(client, "intruder@example.com")

    response = client.get(f"/tasks/{created_task['id']}", headers=other)

    # Ownership is hidden from other users → treated as not found.
    assert response.status_code == 404


def test_user_cannot_update_another_users_task(client, created_task):
    other = _make_user_headers(client, "intruder3@example.com")

    response = client.patch(
        f"/tasks/{created_task['id']}",
        json={"title": "Hijacked"},
        headers=other,
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_task(client, created_task):
    other = _make_user_headers(client, "intruder2@example.com")

    response = client.delete(f"/tasks/{created_task['id']}", headers=other)

    assert response.status_code == 404


def test_admin_can_access_any_task(client, created_task, admin_headers):
    response = client.get(f"/tasks/{created_task['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["id"] == created_task["id"]


def test_admin_can_delete_any_task(client, created_task, admin_headers):
    response = client.delete(
        f"/tasks/{created_task['id']}", headers=admin_headers
    )

    assert response.status_code == 204


def test_admin_lists_all_tasks(client, created_task, admin_headers):
    # created_task belongs to a regular user; the admin should still see it.
    response = client.get("/tasks", headers=admin_headers)

    assert response.status_code == 200
    ids = [task["id"] for task in response.json()]
    assert created_task["id"] in ids


def test_user_lists_only_own_tasks(client, created_task):
    # A different regular user has no tasks of their own.
    other = _make_user_headers(client, "loner@example.com")

    response = client.get("/tasks", headers=other)

    assert response.status_code == 200
    assert response.json() == []
