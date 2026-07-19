import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.main import app
from app.routers import get_db

TEST_DATABASE_URL = "sqlite:///./test.db"

# Remove the old test database before running tests
if os.path.exists("test.db"):
    os.remove("test.db")

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    """A TestClient bound to the app with the overridden test database."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def unique_email():
    """Return a unique email so tests never collide on the unique constraint."""
    return f"user-{uuid.uuid4().hex}@example.com"


@pytest.fixture
def created_user(client, unique_email):
    """Create and return a fresh user for a single test."""
    response = client.post(
        "/users/",
        json={"email": unique_email, "password": "password123"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def created_task(client, created_user):
    """Create and return a fresh task owned by a fresh user."""
    response = client.post(
        f"/users/{created_user['id']}/tasks",
        json={
            "title": "Sample task",
            "description": "A task created for testing",
        },
    )
    assert response.status_code == 201
    return response.json()
