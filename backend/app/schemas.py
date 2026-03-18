from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


EventType = Literal[
    "note",
    "decision",
    "bookmark",
    "terminal_command",
    "terminal_output",
    "workspace_snapshot",
    "git_status",
    "git_diff",
    "git_commit",
    "branch_switch",
    "test_result",
    "error",
]


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str
    environment: str


class ProjectCreate(BaseModel):
    name: str
    slug: str
    description: str | None = None


class ProjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str | None = None


class RepositoryCreate(BaseModel):
    project_id: str
    name: str
    local_path: str | None = None
    default_branch: str | None = None
    remote_url: str | None = None


class RepositorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    local_path: str | None = None
    default_branch: str | None = None
    remote_url: str | None = None


class SessionCreate(BaseModel):
    project_id: str
    repository_id: str | None = None
    branch_name: str | None = None
    title: str
    goal: str | None = None


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    repository_id: str | None = None
    branch_name: str | None = None
    title: str
    goal: str | None = None
    status: Literal["open", "closed"] = "open"
    started_at: datetime
    ended_at: datetime | None = None


class SessionCloseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: Literal["open", "closed"]
    ended_at: datetime | None = None


class EventCreate(BaseModel):
    session_id: str
    event_type: EventType
    source: str = Field(default="manual")
    payload: dict[str, Any]


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    event_type: EventType
    source: str
    payload_json: dict[str, Any]
    created_at: datetime


class StoredSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    summary_type: str
    content: str
    supporting_event_ids: list[str]
    generated_at: datetime


class ResumeResponse(BaseModel):
    session_id: str | None = None
    title: str
    summary: str
    likely_next_steps: list[str]
    supporting_event_ids: list[str]
    repository_id: str | None = None
    branch_name: str | None = None


class HandoffResponse(BaseModel):
    session_id: str
    title: str
    branch_name: str | None = None
    goal: str | None = None
    summary: str
    latest_note: str | None = None
    blockers: list[str]
    recent_files: list[str]
    recent_commands: list[str]
    next_steps: list[str]
    supporting_event_ids: list[str]
    markdown: str


class SessionDetail(SessionSummary):
    events: list[EventSummary]
    latest_summary: StoredSummary | None = None
