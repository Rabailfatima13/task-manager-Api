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