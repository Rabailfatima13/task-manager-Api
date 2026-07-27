import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Database URL — defaults to a local SQLite file, overridable via the
# DATABASE_URL env var (e.g. a managed Postgres URL in production).
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tasks.db")

# `check_same_thread=False` is required for SQLite so the connection
# can be used across FastAPI's request-handling threads; other engines
# don't accept this argument.
connect_args = (
    {"check_same_thread": False}
    if SQLALCHEMY_DATABASE_URL.startswith("sqlite")
    else {}
)

# Engine — the central source of database connectivity.
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)

# SessionLocal — factory that produces a new Session per request.
# autocommit/autoflush are disabled so transactions are committed explicitly.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Base — declarative base class that all ORM models will inherit from.
class Base(DeclarativeBase):
    pass
