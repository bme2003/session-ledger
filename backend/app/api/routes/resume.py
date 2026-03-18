from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ResumeResponse
from app.services import build_resume

router = APIRouter(tags=["resume"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/resume", response_model=ResumeResponse)
def get_resume(
    db: DbSession,
    project_id: str | None = Query(default=None),
    repository_id: str | None = Query(default=None),
    branch_name: str | None = Query(default=None),
) -> ResumeResponse:
    return build_resume(
        db,
        project_id=project_id,
        repository_id=repository_id,
        branch_name=branch_name,
    )
