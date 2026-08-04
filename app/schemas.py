from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Role(str, Enum):
    """The two authorization roles a user can hold."""

    user = "user"
    admin = "admin"


# ---- User schemas ----
class UserCreate(BaseModel):
    """Input for creating a user account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """Public representation of a user (never exposes the password)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: Role


# ---- Auth schemas ----
class Token(BaseModel):
    """JWT returned by the login endpoint."""

    access_token: str
    token_type: str = "bearer"


# ---- Task schemas ----
class TaskCreate(BaseModel):
    """Input for creating a task."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None


class TaskUpdate(BaseModel):
    """Partial update — every field is optional."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    completed: bool | None = None


class TaskRead(BaseModel):
    """Full representation of a task returned to clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    completed: bool
    owner_id: int
