from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud
from app.routers import get_db
from app.schemas import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(tags=["tasks"])


@router.post(
    "/users/{user_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    user_id: int, task: TaskCreate, db: Session = Depends(get_db)
) -> TaskRead:
    if crud.get_user(db, user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return crud.create_task(db, task, owner_id=user_id)


@router.get("/users/{user_id}/tasks", response_model=list[TaskRead])
def list_tasks(
    user_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
) -> list[TaskRead]:
    if crud.get_user(db, user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return crud.get_tasks(db, owner_id=user_id, skip=skip, limit=limit)


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: Session = Depends(get_db)) -> TaskRead:
    db_task = crud.get_task(db, task_id)
    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return db_task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int, task: TaskUpdate, db: Session = Depends(get_db)
) -> TaskRead:
    db_task = crud.update_task(db, task_id, task)
    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return db_task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)) -> None:
    if crud.delete_task(db, task_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
