from types import SimpleNamespace

from app.services import build_empty_resume, build_handoff, build_likely_next_steps, synthesize_session_summary


def test_resume_without_sessions_returns_placeholder() -> None:
    response = build_empty_resume()
    assert response.session_id is None
    assert "No captured session yet" == response.title


def test_synthesize_session_summary_mentions_branch_and_event_count() -> None:
    summary = synthesize_session_summary("Persistence pass", "main", [])
    assert "Persistence pass" in summary
    assert "main" in summary
    assert "0 recorded event(s)" in summary


def test_synthesize_session_summary_uses_recent_context() -> None:
    events = [
        SimpleNamespace(
            id="evt-1",
            event_type="note",
            payload_json={"text": "Need to finish the repository foreign key", "tags": ["blocker"]},
        ),
        SimpleNamespace(
            id="evt-2",
            event_type="workspace_snapshot",
            payload_json={
                "changed_files": [
                    {"path": "backend/app/models.py", "status": "M"},
                    {"path": "backend/app/services.py", "status": "M"},
                ]
            },
        ),
        SimpleNamespace(
            id="evt-3",
            event_type="terminal_command",
            payload_json={"command": "pytest backend/tests/test_resume.py", "exit_code": 1},
        ),
    ]

    summary = synthesize_session_summary("Persistence pass", "main", events, goal="Finish richer session resumes")
    assert "Finish richer session resumes" in summary
    assert "backend/app/models.py" in summary
    assert "pytest backend/tests/test_resume.py (exit 1)" in summary
    assert "Need to finish the repository foreign key" in summary


def test_build_likely_next_steps_prioritizes_blockers_and_files() -> None:
    events = [
        SimpleNamespace(
            id="evt-1",
            event_type="terminal_command",
            payload_json={"command": "pytest", "exit_code": 1},
        ),
        SimpleNamespace(
            id="evt-2",
            event_type="workspace_snapshot",
            payload_json={"recent_files": [{"path": "cli/session_ledger.py"}]},
        ),
    ]

    steps = build_likely_next_steps(branch_name="main", goal=None, events=events)
    assert steps[0].startswith("Resolve the latest blocker:")
    assert "cli/session_ledger.py" in steps[1]


def test_build_handoff_returns_markdown_with_context() -> None:
    session = SimpleNamespace(
        id="session-1",
        title="Add handoff export",
        branch_name="feature/session-handoff-export",
        goal="Ship a markdown handoff",
    )
    events = [
        SimpleNamespace(
            id="evt-1",
            event_type="note",
            payload_json={"text": "Need a CLI command for current-session handoff", "tags": ["blocker"]},
        ),
        SimpleNamespace(
            id="evt-2",
            event_type="workspace_snapshot",
            payload_json={"recent_files": [{"path": "cli/session_ledger.py"}]},
        ),
        SimpleNamespace(
            id="evt-3",
            event_type="terminal_command",
            payload_json={"command": "pytest backend/tests/test_resume.py", "exit_code": 0},
        ),
    ]

    handoff = build_handoff(session, events)
    assert handoff.session_id == "session-1"
    assert "Ship a markdown handoff" in handoff.summary
    assert "cli/session_ledger.py" in handoff.recent_files
    assert "pytest backend/tests/test_resume.py" in handoff.recent_commands[0]
    assert "## Next Steps" in handoff.markdown
    assert "Need a CLI command for current-session handoff" in handoff.markdown
