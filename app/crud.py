from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task, User
from app.schemas import TaskCreate, TaskUpdate, UserCreate
from app.security import hash_password, verify_password


# ---- User CRUD ----
def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def get_users(db: Session, skip: int = 0, limit: int = 100) -> list[User]:
    return list(db.scalars(select(User).offset(skip).limit(limit)))


def create_user(db: Session, user: UserCreate) -> User:
    db_user = User(
        email=user.email,
        hashed_password=hash_password(user.password),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """Return the user if the email exists and the password is correct."""
    db_user = get_user_by_email(db, email)
    if db_user is None or not verify_password(password, db_user.hashed_password):
        return None
    return db_user


def delete_user(db: Session, user_id: int) -> User | None:
    db_user = db.get(User, user_id)
    if db_user is None:
        return None
    db.delete(db_user)
    db.commit()
    return db_user


# ---- Task CRUD ----
def get_task(db: Session, task_id: int) -> Task | None:
    return db.get(Task, task_id)


def get_tasks(
    db: Session, owner_id: int, skip: int = 0, limit: int = 100
) -> list[Task]:
    return list(
        db.scalars(
            select(Task).where(Task.owner_id == owner_id).offset(skip).limit(limit)
        )
    )


def get_all_tasks(db: Session, skip: int = 0, limit: int = 100) -> list[Task]:
    """Return every task, regardless of owner (admin use only)."""
    return list(db.scalars(select(Task).offset(skip).limit(limit)))


def create_task(db: Session, task: TaskCreate, owner_id: int) -> Task:
    db_task = Task(
        title=task.title,
        description=task.description,
        owner_id=owner_id,
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def update_task(db: Session, task_id: int, task: TaskUpdate) -> Task | None:
    db_task = db.get(Task, task_id)
    if db_task is None:
        return None
    # Only apply fields the caller actually provided.
    for field, value in task.model_dump(exclude_unset=True).items():
        setattr(db_task, field, value)
    db.commit()
    db.refresh(db_task)
    return db_task


def delete_task(db: Session, task_id: int) -> Task | None:
    db_task = db.get(Task, task_id)
    if db_task is None:
        return None
    db.delete(db_task)
    db.commit()
    return db_task
