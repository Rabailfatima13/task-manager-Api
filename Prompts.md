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

---

# Week 4 – prompts.md

## Prompt 1 – Roadmap Planning

I am starting Week 4 of my internship/project. The attached image contains the complete Week 4 roadmap and requirements (agent concepts: architecture, tools, function calling, hooks, memory, plugins, ReAct, LangChain/LlamaIndex intro, agentic coding tools; practical assignment: research agent with web search, memory, hooks, file-read plugin, multi-hop demo, prompts.md update).

Break the roadmap down into topics, practical assignments, dependencies, ordering, and the final deliverable.

Do not generate the complete project immediately. Teach each concept briefly before implementing it, connect it to the project, then give the smallest practical implementation and let me test it before moving on.

Give: the roadmap in order, recommended folder structure, technologies needed, which APIs require keys and free alternatives, the first concept to learn, and the first small task.

Do not start implementing everything yet.

---

## Prompt 2 – Concept 1 Teaching

Start with Concept 1: AI agents vs chatbots vs copilots.

Teach it like a tutor — clear, practical, not over-explained. Cover: what each of the three is, key differences, real-world examples, what makes something agentic, why our Week 4 research agent is an agent rather than a chatbot, how this connects to planner → executor → memory, and a small example of a chatbot vs an agent handling the same task.

Do not write any code yet.

End with 3-5 short comprehension check questions and wait for my answers before moving to Concept 2.

---

## Prompt 3 – Technical Implementation Kickoff

Start the technical implementation of Week 4 now. Do not spend time teaching concepts first — explain alongside implementation when relevant.

Work step by step. Do not build the entire project at once. Do not modify or break the existing Week 1-3 FastAPI/React work. Inspect the existing repository and dependencies before creating files. Reuse the existing Python environment where practical. No hardcoded API keys — use `.env`/`.env.example`. Avoid paid services unless necessary. Stop after each small step and tell me exactly what to run and what output to expect.

Step 1: inspect the repo (Python version, dependencies, structure, pytest config, `.gitignore`/`.env` setup). Step 2: create only the initial Week 4 structure and environment setup. Step 3: create the smallest possible LLM client that makes one API call and returns a response — no memory, hooks, plugins, ReAct, ChromaDB, LangChain, or LlamaIndex yet.

Stop after Steps 1-3 and wait for me to test before proceeding.

---

## Prompt 4 – Repo Location Decision

Before creating any files, inspect the existing repository and tell me whether Week 4 should be implemented inside the existing `task-manager-api` repo as a new module/folder, or as a completely separate repository. Explain the recommendation based on the existing project structure (git remotes, branch history, `Prompts.md` convention).

Do not create any files until I approve the location.

---

## Prompt 5 – Branch Setup

Create a new branch named `week4` from the current `week3` branch, following the same branching strategy used for previous weeks.

Do not modify existing Week 1-3 code unless absolutely necessary. Keep all Week 4 implementation inside the new `week4` branch under the `week4_agent/` folder.

Before making changes, show the git commands to run, which files will be created, and which existing files (if any) will be modified. Wait for confirmation before creating or modifying anything.

After creating the branch: verify I'm on `week4`, show git status, do not commit anything yet, do not modify any existing files yet, then continue with Step 2 (initial project structure).

---

## Prompt 6 – Full Autonomous Implementation

Act as the lead developer for the Week 4 implementation from this point onward, using the Week 4 roadmap image as the source of truth. Follow every requirement in order:

1. Build the research agent.
2. Add a web-search skill.
3. Add session memory.
4. Implement hooks that log every tool call with timestamps.
5. Add a plugin system.
6. Implement a file-reader plugin for `.txt` and `.pdf` files.
7. Implement multi-step (ReAct-style) reasoning.
8. Demonstrate one agent using all capabilities together.
9. Update `Prompts.md`.
10. Write/update the README with setup, architecture, and usage.
11. Add appropriate tests.

Requirements: stay on the `week4` branch, keep all code inside `week4_agent/`, don't break Week 1-3 functionality, use environment variables for secrets, prefer free services, keep the architecture extensible and documented.

Work independently — inspect the repo, decide file placement, create/modify/organize files, install dependencies, run commands, debug and fix errors, and verify each feature — without asking for manual steps unless something requires information only I can provide (e.g. an API key or a decision that can't be inferred).

When complete, provide: a summary of everything implemented, the final project structure, commands to run the project and the tests, and a checklist of every Week 4 requirement with where it was implemented.