from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Event, EventType, Project, Repository, Session as WorkSession, SessionStatus, Summary
from app.schemas import EventCreate, ProjectCreate, RepositoryCreate, SessionCreate


def list_projects(db: Session) -> list[Project]:
    return list(db.scalars(select(Project).order_by(Project.created_at.desc())))


def create_project(db: Session, payload: ProjectCreate) -> Project:
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def list_repositories(db: Session, project_id: str | None = None) -> list[Repository]:
    query = select(Repository).order_by(Repository.created_at.desc())
    if project_id is not None:
        query = query.where(Repository.project_id == project_id)
    return list(db.scalars(query))


def create_repository(db: Session, payload: RepositoryCreate) -> Repository:
    repository = Repository(**payload.model_dump())
    db.add(repository)
    db.commit()
    db.refresh(repository)
    return repository


def list_sessions(
    db: Session,
    project_id: str | None = None,
    repository_id: str | None = None,
    branch_name: str | None = None,
    status: SessionStatus | None = None,
) -> list[WorkSession]:
    query = select(WorkSession).order_by(WorkSession.started_at.desc())
    if project_id is not None:
        query = query.where(WorkSession.project_id == project_id)
    if repository_id is not None:
        query = query.where(WorkSession.repository_id == repository_id)
    if branch_name is not None:
        query = query.where(WorkSession.branch_name == branch_name)
    if status is not None:
        query = query.where(WorkSession.status == status)
    return list(db.scalars(query))


def create_session(db: Session, payload: SessionCreate) -> WorkSession:
    session = WorkSession(**payload.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def create_event(db: Session, payload: EventCreate) -> Event:
    event = Event(
        session_id=payload.session_id,
        event_type=EventType(payload.event_type),
        source=payload.source,
        payload_json=payload.payload,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def close_session(db: Session, session_id: str) -> WorkSession | None:
    session = db.get(WorkSession, session_id)
    if session is None:
        return None

    session.status = SessionStatus.CLOSED
    session.ended_at = datetime.now(UTC)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: Session, session_id: str) -> WorkSession | None:
    return db.get(WorkSession, session_id)


def latest_session(
    db: Session,
    project_id: str | None = None,
    repository_id: str | None = None,
    branch_name: str | None = None,
) -> WorkSession | None:
    query = select(WorkSession).order_by(WorkSession.started_at.desc())
    if project_id is not None:
        query = query.where(WorkSession.project_id == project_id)
    if repository_id is not None:
        query = query.where(WorkSession.repository_id == repository_id)
    if branch_name is not None:
        query = query.where(WorkSession.branch_name == branch_name)
    return db.scalars(query).first()


def events_for_session(db: Session, session_id: str) -> list[Event]:
    query = (
        select(Event)
        .where(Event.session_id == session_id)
        .order_by(Event.created_at.asc())
    )
    return list(db.scalars(query))


def latest_summary_for_session(
    db: Session,
    session_id: str,
    summary_type: str = "resume",
) -> Summary | None:
    query = (
        select(Summary)
        .where(Summary.session_id == session_id)
        .where(Summary.summary_type == summary_type)
        .order_by(Summary.generated_at.desc())
    )
    return db.scalars(query).first()


def create_summary(
    db: Session,
    *,
    session_id: str,
    summary_type: str,
    content: str,
    supporting_event_ids: list[str],
) -> Summary:
    summary = Summary(
        session_id=session_id,
        summary_type=summary_type,
        content=content,
        supporting_event_ids=supporting_event_ids,
    )
    db.add(summary)
    db.commit()
    db.refresh(summary)
    return summary


def delete_summaries_for_session(
    db: Session,
    session_id: str,
    summary_type: str | None = None,
) -> int:
    query = select(Summary).where(Summary.session_id == session_id)
    if summary_type is not None:
        query = query.where(Summary.summary_type == summary_type)

    summaries = list(db.scalars(query))
    for summary in summaries:
        db.delete(summary)
    db.commit()
    return len(summaries)
