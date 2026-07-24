from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import auth, tasks, users

# Create the database tables on startup.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Manager API")

# Allow the Vite dev server (React frontend) to call the API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(tasks.router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"status": "ok"}
