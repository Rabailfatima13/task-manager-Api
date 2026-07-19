from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Database URL — file-based SQLite database stored in the project root.
SQLALCHEMY_DATABASE_URL = "sqlite:///./tasks.db"

# Engine — the central source of database connectivity.
# `check_same_thread=False` is required for SQLite so the connection
# can be used across FastAPI's request-handling threads.
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# SessionLocal — factory that produces a new Session per request.
# autocommit/autoflush are disabled so transactions are committed explicitly.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Base — declarative base class that all ORM models will inherit from.
class Base(DeclarativeBase):
    pass
