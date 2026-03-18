from typing import Annotated
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import SessionStatus
from app.repositories import (
    close_session,
)
from app.repositories import (
    create_session as create_session_record,
)
from app.repositories import (
    events_for_session,
    get_session,
    latest_summary_for_session,
    list_sessions as list_session_records,
)
from app.schemas import (
    EventCreate,
    EventSummary,
    HandoffResponse,
    SessionCloseResponse,
    SessionCreate,
    SessionDetail,
    SessionSummary,
    StoredSummary,
)
from app.services import build_handoff, create_event_and_invalidate_resume, ensure_resume_summary

router = APIRouter(tags=["sessions"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/sessions", response_model=list[SessionSummary])
def list_sessions(
    db: DbSession,
    project_id: str | None = Query(default=None),
    repository_id: str | None = Query(default=None),
    branch_name: str | None = Query(default=None),
    status: Literal["open", "closed"] | None = Query(default=None),
) -> list[SessionSummary]:
    parsed_status = SessionStatus(status) if status is not None else None
    return list_session_records(
        db,
        project_id=project_id,
        repository_id=repository_id,
        branch_name=branch_name,
        status=parsed_status,
    )


@router.get("/sessions/filter", response_model=list[SessionSummary])
def list_sessions_filtered(
    db: DbSession,
    project_id: str | None = Query(default=None),
    repository_id: str | None = Query(default=None),
    branch_name: str | None = Query(default=None),
    status: Literal["open", "closed"] | None = Query(default=None),
) -> list[SessionSummary]:
    parsed_status = SessionStatus(status) if status is not None else None
    return list_session_records(
        db,
        project_id=project_id,
        repository_id=repository_id,
        branch_name=branch_name,
        status=parsed_status,
    )


@router.post("/sessions", response_model=SessionSummary, status_code=201)
def create_session(payload: SessionCreate, db: DbSession) -> SessionSummary:
    return create_session_record(db, payload)


@router.post("/events", response_model=EventSummary, status_code=201)
def create_event(payload: EventCreate, db: DbSession) -> EventSummary:
    return create_event_and_invalidate_resume(db, payload)


@router.get("/sessions/{session_id}", response_model=SessionDetail)
def get_session_detail(session_id: str, db: DbSession) -> SessionDetail:
    session = get_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    events = [EventSummary.model_validate(event) for event in events_for_session(db, session_id)]
    summary = latest_summary_for_session(db, session_id=session_id, summary_type="resume")
    if summary is None:
        summary = ensure_resume_summary(db, session.id, session.title, session.branch_name, goal=session.goal)
        latest_summary = summary
    else:
        latest_summary = StoredSummary.model_validate(summary)

    return SessionDetail(
        **SessionSummary.model_validate(session).model_dump(),
        events=events,
        latest_summary=latest_summary,
    )


@router.get("/sessions/{session_id}/handoff", response_model=HandoffResponse)
def get_session_handoff(session_id: str, db: DbSession) -> HandoffResponse:
    session = get_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    events = events_for_session(db, session_id)
    return build_handoff(session, events)


@router.post("/sessions/{session_id}/close", response_model=SessionCloseResponse)
def close_session_route(session_id: str, db: DbSession) -> SessionCloseResponse:
    session = close_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session
