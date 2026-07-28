from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud
from app.models import User
from app.routers import get_current_user, get_db
from app.schemas import Role, TaskCreate, TaskRead, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _get_owned_task(task_id: int, current_user: User, db: Session):
    """Fetch a task; admins may access any, others only their own."""
    db_task = crud.get_task(db, task_id)
    is_admin = current_user.role == Role.admin
    if db_task is None or (not is_admin and db_task.owner_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return db_task


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskRead:
    return crud.create_task(db, task, owner_id=current_user.id)


@router.get("", response_model=list[TaskRead])
def list_tasks(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TaskRead]:
    if current_user.role == Role.admin:
        return crud.get_all_tasks(db, skip=skip, limit=limit)
    return crud.get_tasks(db, owner_id=current_user.id, skip=skip, limit=limit)


@router.get("/{task_id}", response_model=TaskRead)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskRead:
    return _get_owned_task(task_id, current_user, db)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int,
    task: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskRead:
    _get_owned_task(task_id, current_user, db)
    return crud.update_task(db, task_id, task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    _get_owned_task(task_id, current_user, db)
    crud.delete_task(db, task_id)
