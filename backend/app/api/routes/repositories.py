from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories import create_repository as create_repository_record
from app.repositories import list_repositories as list_repository_records
from app.schemas import RepositoryCreate, RepositorySummary

router = APIRouter(prefix="/repositories", tags=["repositories"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[RepositorySummary])
def list_repositories(
    db: DbSession,
    project_id: str | None = Query(default=None),
) -> list[RepositorySummary]:
    return list_repository_records(db, project_id=project_id)


@router.post("", response_model=RepositorySummary, status_code=201)
def create_repository(payload: RepositoryCreate, db: DbSession) -> RepositorySummary:
    return create_repository_record(db, payload)
