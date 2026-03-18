from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories import create_project as create_project_record
from app.repositories import list_projects as list_project_records
from app.schemas import ProjectCreate, ProjectSummary

router = APIRouter(prefix="/projects", tags=["projects"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[ProjectSummary])
def list_projects(db: DbSession) -> list[ProjectSummary]:
    return list_project_records(db)


@router.post("", response_model=ProjectSummary, status_code=201)
def create_project(payload: ProjectCreate, db: DbSession) -> ProjectSummary:
    return create_project_record(db, payload)
