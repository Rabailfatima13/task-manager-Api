def test_create_task(client, created_user):
    response = client.post(
        f"/users/{created_user['id']}/tasks",
        json={
            "title": "Complete Week 2",
            "description": "Finish FastAPI assignment",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Complete Week 2"
    assert data["description"] == "Finish FastAPI assignment"
    assert data["completed"] is False
    assert data["owner_id"] == created_user["id"]


def test_create_task_user_not_found(client):
    response = client.post(
        "/users/99999999/tasks",
        json={"title": "Orphan task"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_get_tasks(client, created_user, created_task):
    response = client.get(f"/users/{created_user['id']}/tasks")

    assert response.status_code == 200

    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["id"] == created_task["id"]


def test_get_tasks_user_not_found(client):
    response = client.get("/users/99999999/tasks")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_get_task(client, created_task):
    response = client.get(f"/tasks/{created_task['id']}")

    assert response.status_code == 200
    assert response.json()["title"] == created_task["title"]


def test_get_task_not_found(client):
    response = client.get("/tasks/99999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_update_task(client, created_task):
    response = client.patch(
        f"/tasks/{created_task['id']}",
        json={"title": "Updated Task", "completed": True},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["title"] == "Updated Task"
    assert data["completed"] is True
    # An unspecified field is left unchanged.
    assert data["description"] == created_task["description"]


def test_update_task_not_found(client):
    response = client.patch(
        "/tasks/99999999",
        json={"title": "Nope"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_delete_task(client, created_task):
    response = client.delete(f"/tasks/{created_task['id']}")

    assert response.status_code == 204

    # The task should no longer exist.
    follow_up = client.get(f"/tasks/{created_task['id']}")
    assert follow_up.status_code == 404


def test_delete_task_not_found(client):
    response = client.delete("/tasks/99999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"
