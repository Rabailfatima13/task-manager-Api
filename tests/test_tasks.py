def test_create_task(client, created_user, auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "Complete Week 2",
            "description": "Finish FastAPI assignment",
        },
        headers=auth_headers,
    )

    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Complete Week 2"
    assert data["description"] == "Finish FastAPI assignment"
    assert data["completed"] is False
    assert data["owner_id"] == created_user["id"]


def test_create_task_unauthorized(client):
    response = client.post("/tasks", json={"title": "No auth"})

    assert response.status_code == 401


def test_create_task_missing_title(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"description": "No title provided"},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_get_tasks(client, created_task, auth_headers):
    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200

    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["id"] == created_task["id"]


def test_get_tasks_unauthorized(client):
    response = client.get("/tasks")

    assert response.status_code == 401


def test_get_task(client, created_task, auth_headers):
    response = client.get(f"/tasks/{created_task['id']}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["title"] == created_task["title"]


def test_get_task_not_found(client, auth_headers):
    response = client.get("/tasks/99999999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_update_task(client, created_task, auth_headers):
    response = client.patch(
        f"/tasks/{created_task['id']}",
        json={"title": "Updated Task", "completed": True},
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()
    assert data["title"] == "Updated Task"
    assert data["completed"] is True
    # An unspecified field is left unchanged.
    assert data["description"] == created_task["description"]


def test_update_task_not_found(client, auth_headers):
    response = client.patch(
        "/tasks/99999999",
        json={"title": "Nope"},
        headers=auth_headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_delete_task(client, created_task, auth_headers):
    response = client.delete(f"/tasks/{created_task['id']}", headers=auth_headers)

    assert response.status_code == 204

    # The task should no longer exist.
    follow_up = client.get(f"/tasks/{created_task['id']}", headers=auth_headers)
    assert follow_up.status_code == 404


def test_delete_task_not_found(client, auth_headers):
    response = client.delete("/tasks/99999999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"
