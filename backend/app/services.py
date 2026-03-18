from sqlalchemy.orm import Session

from app.repositories import (
    create_event,
    create_summary,
    delete_summaries_for_session,
    events_for_session,
    latest_session,
    latest_summary_for_session,
)
from app.schemas import EventCreate, EventSummary, HandoffResponse, ResumeResponse, StoredSummary


def build_empty_resume() -> ResumeResponse:
    return ResumeResponse(
        title="No captured session yet",
        summary="Start a project session and ingest notes or events to build the first resume view.",
        likely_next_steps=[
            "Create a project",
            "Register a repository",
            "Open a session for active work",
            "Submit a note or command event",
        ],
        supporting_event_ids=[],
    )


def _coerce_text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.strip().split())
    return cleaned or None


def _recent_commands(events: list[object], limit: int = 2) -> list[str]:
    commands: list[str] = []
    for event in reversed(events):
        if getattr(event, "event_type", None) != "terminal_command":
            continue
        payload = getattr(event, "payload_json", {}) or {}
        command = _coerce_text(payload.get("command"))
        if command is None:
            continue
        exit_code = payload.get("exit_code")
        if exit_code not in (None, 0):
            command = f"{command} (exit {exit_code})"
        commands.append(command)
        if len(commands) >= limit:
            break
    return list(reversed(commands))


def _latest_note(events: list[object]) -> str | None:
    for event in reversed(events):
        if getattr(event, "event_type", None) not in {"note", "decision", "bookmark"}:
            continue
        payload = getattr(event, "payload_json", {}) or {}
        text = _coerce_text(payload.get("text"))
        if text is not None:
            return text
    return None


def _recent_files(events: list[object], limit: int = 5) -> list[str]:
    for event in reversed(events):
        if getattr(event, "event_type", None) != "workspace_snapshot":
            continue
        payload = getattr(event, "payload_json", {}) or {}

        changed_files = payload.get("changed_files") or []
        paths: list[str] = []
        for item in changed_files:
            if isinstance(item, dict):
                path = _coerce_text(item.get("path"))
            else:
                path = None
            if path is not None:
                paths.append(path)
        if paths:
            return paths[:limit]

        recent_files = payload.get("recent_files") or []
        for item in recent_files:
            if isinstance(item, dict):
                path = _coerce_text(item.get("path"))
            else:
                path = None
            if path is not None:
                paths.append(path)
        if paths:
            return paths[:limit]
    return []


def _blockers(events: list[object], limit: int = 2) -> list[str]:
    blockers: list[str] = []
    for event in reversed(events):
        event_type = getattr(event, "event_type", None)
        payload = getattr(event, "payload_json", {}) or {}

        if event_type == "terminal_command":
            exit_code = payload.get("exit_code")
            command = _coerce_text(payload.get("command"))
            if exit_code not in (None, 0) and command is not None:
                blockers.append(f"{command} failed with exit code {exit_code}")
        elif event_type in {"note", "decision"}:
            tags = payload.get("tags") or []
            normalized_tags = {str(tag).lower() for tag in tags if isinstance(tag, str)}
            if {"blocked", "blocker"} & normalized_tags:
                text = _coerce_text(payload.get("text"))
                if text is not None:
                    blockers.append(text)
        elif event_type in {"error", "test_result"}:
            text = _coerce_text(payload.get("text") or payload.get("message") or payload.get("summary"))
            if text is not None:
                blockers.append(text)

        if len(blockers) >= limit:
            break

    return list(dict.fromkeys(blockers))


def build_likely_next_steps(
    *,
    branch_name: str | None,
    goal: str | None,
    events: list[object],
) -> list[str]:
    steps: list[str] = []
    blockers = _blockers(events, limit=1)
    recent_files = _recent_files(events, limit=3)
    commands = _recent_commands(events, limit=1)

    if blockers:
        steps.append(f"Resolve the latest blocker: {blockers[0]}")
    if recent_files:
        steps.append(f"Pick back up in {', '.join(recent_files)}")
    if goal:
        steps.append(f"Continue the active goal: {goal}")
    elif branch_name:
        steps.append(f"Continue the current branch work on {branch_name}")
    if commands and len(steps) < 3:
        steps.append(f"Revisit the latest command: {commands[0]}")

    if not steps:
        steps.extend(
            [
                "Review the latest touched files and decisions",
                "Continue the current branch work",
                "Capture any new blockers or commands as events",
            ]
        )

    return steps[:3]


def _markdown_list(items: list[str], empty_text: str) -> list[str]:
    if not items:
        return [f"- {empty_text}"]
    return [f"- {item}" for item in items]


def synthesize_session_summary(
    title: str,
    branch_name: str | None,
    events: list[object],
    goal: str | None = None,
) -> str:
    branch = branch_name or "unknown"
    event_count = len(events)

    summary_parts = [
        f"Resume session '{title}' on branch '{branch}'.",
        f"There are {event_count} recorded event(s) attached to this session so far.",
    ]

    if goal:
        summary_parts.append(f"Current goal: {goal}.")

    latest_note = _latest_note(events)
    if latest_note:
        summary_parts.append(f"Latest note: {latest_note}.")

    recent_files = _recent_files(events)
    if recent_files:
        summary_parts.append(f"Recent files: {', '.join(recent_files)}.")

    recent_commands = _recent_commands(events)
    if recent_commands:
        summary_parts.append(f"Recent commands: {'; '.join(recent_commands)}.")

    blockers = _blockers(events)
    if blockers:
        summary_parts.append(f"Open blockers: {'; '.join(blockers)}.")

    return " ".join(summary_parts)


def render_handoff_markdown(
    *,
    title: str,
    branch_name: str | None,
    goal: str | None,
    summary: str,
    latest_note: str | None,
    blockers: list[str],
    recent_files: list[str],
    recent_commands: list[str],
    next_steps: list[str],
) -> str:
    lines = [
        f"# Session Handoff: {title}",
        "",
        f"- Branch: {branch_name or 'unknown'}",
        f"- Goal: {goal or 'None recorded'}",
        "",
        "## Summary",
        summary,
        "",
        "## Latest Note",
        latest_note or "No note recorded yet.",
        "",
        "## Recent Files",
        *_markdown_list(recent_files, "No files captured yet."),
        "",
        "## Recent Commands",
        *_markdown_list(recent_commands, "No commands captured yet."),
        "",
        "## Blockers",
        *_markdown_list(blockers, "No blockers captured."),
        "",
        "## Next Steps",
        *_markdown_list(next_steps, "No next steps suggested."),
    ]
    return "\n".join(lines)


def ensure_resume_summary(
    db: Session,
    session_id: str,
    title: str,
    branch_name: str | None,
    goal: str | None = None,
) -> StoredSummary:
    existing = latest_summary_for_session(db, session_id=session_id, summary_type="resume")
    if existing is not None:
        return StoredSummary.model_validate(existing)

    events = events_for_session(db, session_id)
    supporting_event_ids = [event.id for event in events[-5:]]
    summary_text = synthesize_session_summary(title, branch_name, events, goal=goal)
    created = create_summary(
        db,
        session_id=session_id,
        summary_type="resume",
        content=summary_text,
        supporting_event_ids=supporting_event_ids,
    )
    return StoredSummary.model_validate(created)


def create_event_and_invalidate_resume(db: Session, payload: EventCreate) -> EventSummary:
    event = create_event(db, payload)
    delete_summaries_for_session(db, payload.session_id, summary_type="resume")
    return EventSummary.model_validate(event)


def build_handoff(session: object, events: list[object]) -> HandoffResponse:
    summary = synthesize_session_summary(
        getattr(session, "title", "Untitled session"),
        getattr(session, "branch_name", None),
        events,
        goal=getattr(session, "goal", None),
    )
    latest_note = _latest_note(events)
    blockers = _blockers(events)
    recent_files = _recent_files(events)
    recent_commands = _recent_commands(events)
    next_steps = build_likely_next_steps(
        branch_name=getattr(session, "branch_name", None),
        goal=getattr(session, "goal", None),
        events=events,
    )
    supporting_event_ids = [getattr(event, "id", "") for event in events[-5:] if getattr(event, "id", "")]
    markdown = render_handoff_markdown(
        title=getattr(session, "title", "Untitled session"),
        branch_name=getattr(session, "branch_name", None),
        goal=getattr(session, "goal", None),
        summary=summary,
        latest_note=latest_note,
        blockers=blockers,
        recent_files=recent_files,
        recent_commands=recent_commands,
        next_steps=next_steps,
    )
    return HandoffResponse(
        session_id=getattr(session, "id"),
        title=getattr(session, "title"),
        branch_name=getattr(session, "branch_name", None),
        goal=getattr(session, "goal", None),
        summary=summary,
        latest_note=latest_note,
        blockers=blockers,
        recent_files=recent_files,
        recent_commands=recent_commands,
        next_steps=next_steps,
        supporting_event_ids=supporting_event_ids,
        markdown=markdown,
    )


def build_resume(
    db: Session,
    project_id: str | None = None,
    repository_id: str | None = None,
    branch_name: str | None = None,
) -> ResumeResponse:
    session = latest_session(
        db,
        project_id=project_id,
        repository_id=repository_id,
        branch_name=branch_name,
    )

    if session is None:
        return build_empty_resume()

    events = events_for_session(db, session.id)
    stored_summary = ensure_resume_summary(db, session.id, session.title, session.branch_name, goal=session.goal)
    next_steps = build_likely_next_steps(
        branch_name=session.branch_name,
        goal=session.goal,
        events=events,
    )

    return ResumeResponse(
        session_id=session.id,
        title=session.title,
        summary=stored_summary.content,
        likely_next_steps=next_steps,
        supporting_event_ids=stored_summary.supporting_event_ids,
        repository_id=session.repository_id,
        branch_name=session.branch_name,
    )
