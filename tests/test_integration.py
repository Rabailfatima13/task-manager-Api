def test_full_task_lifecycle(client, unique_email):
    """End-to-end: register -> login -> create -> read -> update -> delete."""

    # Register
    register_response = client.post(
        "/users/",
        json={"email": unique_email, "password": "password123"},
    )
    assert register_response.status_code == 201
    user = register_response.json()
    assert user["email"] == unique_email

    # Login
    login_response = client.post(
        "/auth/login",
        data={"username": unique_email, "password": "password123"},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create task
    create_response = client.post(
        "/tasks",
        json={
            "title": "Write the integration test",
            "description": "Cover the full flow",
        },
        headers=headers,
    )
    assert create_response.status_code == 201
    task = create_response.json()
    assert task["title"] == "Write the integration test"
    assert task["completed"] is False
    assert task["owner_id"] == user["id"]
    task_id = task["id"]

    # Read task
    read_response = client.get(f"/tasks/{task_id}", headers=headers)
    assert read_response.status_code == 200
    assert read_response.json() == task

    # Update task
    update_response = client.patch(
        f"/tasks/{task_id}",
        json={"completed": True},
        headers=headers,
    )
    assert update_response.status_code == 200
    updated_task = update_response.json()
    assert updated_task["completed"] is True
    assert updated_task["title"] == task["title"]

    # Delete task
    delete_response = client.delete(f"/tasks/{task_id}", headers=headers)
    assert delete_response.status_code == 204

    # Confirm deletion
    follow_up_response = client.get(f"/tasks/{task_id}", headers=headers)
    assert follow_up_response.status_code == 404
