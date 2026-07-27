# Week 2 – prompts.md

## Prompt 1 – Project Setup

I am building my Week 2 internship assignment using FastAPI.

The goal is to build a CRUD REST API for a Task Management application.

Requirements:
- FastAPI
- SQLAlchemy ORM
- SQLite database
- Pydantic validation
- One-to-many relationship (User → Tasks)
- Proper HTTP status codes
- Clean project structure
- Ruff for linting
- Pytest for unit testing

Please help me set up the project from scratch.

Start with:
1. Creating the folder structure.
2. Listing all required packages.
3. Explaining what each file is for.
4. Do not generate the entire project at once. Wait for me after each step so I can understand and implement it myself.

---

## Prompt 2 – CRUD Layer

Continue.

Now work ONLY on `app/crud.py`.

Implement CRUD functions for Users and Tasks.

Return proper objects only.

Do NOT create API routes.

Do NOT modify any other files.

Stop after `crud.py`.

---

## Prompt 3 – Debugging

Help me debug my FastAPI application.

Explain the cause of the error before suggesting a fix.

Only fix the current error and do not modify unrelated files.

---

## Prompt 4 – API Testing

Help me manually test my FastAPI application using Swagger UI.

Guide me through testing each endpoint one at a time and verify the expected HTTP status codes and responses.

---

## Prompt 5 – Pytest

Help me write pytest unit tests for my FastAPI CRUD API.

Requirements:
- Test user endpoints.
- Test task endpoints.
- Keep tests simple and readable.
- Explain what each test verifies.

---

## Prompt 6 – Test Debugging

My pytest tests are failing.

Help identify the cause of the failures.

Fix only the test files without modifying the application code.

Keep each test independent and avoid changing unrelated files.

---

## Prompt 7 – Code Quality

Help me run Ruff on my project.

Explain any linting issues and suggest the smallest possible fixes while preserving the existing functionality.

---

# Week 3 – prompts.md

## Prompt 1 – Role-Based Authorization

Implement Task 2: Add role-based authorization.

Requirements:
- Add exactly two roles: Admin and User.
- Users can only access and modify their own tasks.
- Admins can access and manage all users and tasks.
- Protect the required endpoints.

Modify only the necessary files.

Stop after Task 2 is complete.

---

## Prompt 2 – Frontend Integration

Implement Task 3: Connect the existing Week 1 React frontend to the Week 2 FastAPI backend.

Requirements:
- Replace dummy data with API calls.
- Connect login.
- Store and send the JWT token.
- Connect task CRUD operations to the backend.
- Reuse existing components where possible.

Modify only the required frontend files.

Stop after Task 3 is complete.

---

## Prompt 3 – API Tests

Implement Task 4: Write API tests.

Requirements:
- Cover authentication.
- Cover CRUD endpoints.
- Cover error paths.
- Reuse the existing pytest setup.
- Modify or add only the necessary test files.

Stop after Task 4 is complete.

---

## Prompt 4 – End-to-End Integration Test

Implement Task 5: Create one end-to-end integration test.

The test should cover:
- Register user.
- Login.
- Create task.
- Read task.
- Update task.
- Delete task.

Reuse existing fixtures.

Stop after Task 5 is complete.

---

## Prompt 5 – Update Prompts Log

Implement Task 6: Update prompts.md.

Add only the prompts used during Week 3.

Keep the existing formatting.

Stop after Task 6 is complete.