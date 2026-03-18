#!/usr/bin/env python3
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from urllib import error, parse, request


API_ROOT = os.getenv("SESSION_LEDGER_API_BASE", "http://localhost:8000/api/v1")
IGNORED_DIR_NAMES = {
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
    "dist",
    "build",
}
MAX_RECENT_FILES = 12


def api_request(method: str, path: str, payload: dict | None = None) -> dict | list:
    data = None
    headers = {"Content-Type": "application/json"}

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    req = request.Request(f"{API_ROOT}{path}", method=method, data=data, headers=headers)

    try:
        with request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP {exc.code}: {body}", file=sys.stderr)
        raise SystemExit(1) from exc
    except error.URLError as exc:
        print(f"Could not reach Session Ledger API at {API_ROOT}: {exc.reason}", file=sys.stderr)
        raise SystemExit(1) from exc


def print_json(value: dict | list) -> None:
    print(json.dumps(value, indent=2))


def git_output(args: list[str], cwd: str | None = None, allow_empty: bool = False) -> str | None:
    completed = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )

    if completed.returncode != 0:
        if allow_empty:
            return None
        message = completed.stderr.strip() or completed.stdout.strip() or "git command failed"
        print(message, file=sys.stderr)
        raise SystemExit(1)

    value = completed.stdout.strip()
    if not value and not allow_empty:
        return None
    return value or None


def detect_git_repository(cwd: str | None = None) -> dict[str, str | None]:
    working_dir = cwd or os.getcwd()
    root = git_output(["rev-parse", "--show-toplevel"], cwd=working_dir, allow_empty=True)
    if root is None:
        root = os.path.realpath(working_dir)
        branch = None
        remote_url = None
    else:
        branch = git_output(["rev-parse", "--abbrev-ref", "HEAD"], cwd=root, allow_empty=True)
        remote_url = git_output(["config", "--get", "remote.origin.url"], cwd=root, allow_empty=True)

    return {
        "root": root,
        "name": os.path.basename(root.rstrip("/")),
        "branch": branch,
        "remote_url": remote_url,
    }


def resolve_project_id(project_id: str | None, project_slug: str | None) -> str:
    if project_id:
        return project_id

    if not project_slug:
        print("Provide either --project-id or --project-slug.", file=sys.stderr)
        raise SystemExit(2)

    projects = api_request("GET", "/projects")
    assert isinstance(projects, list)
    for project in projects:
        if project.get("slug") == project_slug:
            return project["id"]

    print(f"Could not find a project with slug '{project_slug}'.", file=sys.stderr)
    raise SystemExit(1)


def find_repository_for_path(project_id: str, local_path: str) -> dict | None:
    repositories = api_request("GET", f"/repositories?{parse.urlencode({'project_id': project_id})}")
    assert isinstance(repositories, list)
    target = os.path.realpath(local_path)

    for repository in repositories:
        repo_path = repository.get("local_path")
        if repo_path and os.path.realpath(repo_path) == target:
            return repository
    return None


def recent_workspace_files(root: str, limit: int = MAX_RECENT_FILES) -> list[dict[str, str | int]]:
    recent_entries: list[tuple[float, str, int]] = []
    normalized_root = os.path.realpath(root)

    for current_root, dirnames, filenames in os.walk(normalized_root):
        dirnames[:] = [
            dirname
            for dirname in dirnames
            if dirname not in IGNORED_DIR_NAMES and not dirname.startswith(".cache")
        ]
        for filename in filenames:
            path = os.path.join(current_root, filename)
            try:
                stat_result = os.stat(path)
            except OSError:
                continue
            if not os.path.isfile(path):
                continue

            relative_path = os.path.relpath(path, normalized_root)
            recent_entries.append((stat_result.st_mtime, relative_path, stat_result.st_size))

    recent_entries.sort(key=lambda item: (-item[0], item[1]))
    return [
        {
            "path": path,
            "modified_at": datetime.fromtimestamp(modified_at, UTC).isoformat(),
            "size_bytes": size_bytes,
        }
        for modified_at, path, size_bytes in recent_entries[:limit]
    ]


def parse_git_status_lines(status_output: str | None) -> list[dict[str, str]]:
    if not status_output:
        return []

    entries: list[dict[str, str]] = []
    for raw_line in status_output.splitlines():
        line = raw_line.rstrip()
        if not line:
            continue
        status = line[:2].strip() or "?"
        path = line[3:].strip() if len(line) > 3 else line.strip()
        if path:
            entries.append({"path": path, "status": status})
    return entries


def collect_workspace_snapshot(cwd: str | None = None) -> dict:
    detected = detect_git_repository(cwd)
    root = detected["root"] or os.path.realpath(cwd or os.getcwd())
    is_git_repo = detected["branch"] is not None or detected["remote_url"] is not None
    status_output = git_output(["status", "--short"], cwd=root, allow_empty=True) if is_git_repo else None

    return {
        "root": root,
        "workspace_name": detected["name"],
        "branch": detected["branch"],
        "remote_url": detected["remote_url"],
        "is_git_repo": is_git_repo,
        "has_uncommitted_changes": bool(status_output.strip()) if status_output else False,
        "changed_files": parse_git_status_lines(status_output),
        "recent_files": recent_workspace_files(root),
        "captured_at": datetime.now(UTC).isoformat(),
    }


def create_workspace_snapshot_event(session_id: str, cwd: str | None, source: str) -> dict | list:
    payload = {
        "session_id": session_id,
        "event_type": "workspace_snapshot",
        "source": source,
        "payload": collect_workspace_snapshot(cwd),
    }
    return api_request("POST", "/events", payload)


def resolve_repository_for_current_workspace(
    *,
    project_id: str | None,
    project_slug: str | None,
    cwd: str | None,
    require_registered: bool = True,
) -> tuple[str, dict | None, dict[str, str | None]]:
    resolved_project_id = resolve_project_id(project_id, project_slug)
    detected = detect_git_repository(cwd)
    repository = find_repository_for_path(resolved_project_id, detected["root"] or "")

    if repository is None and require_registered:
        print("Current workspace is not registered in Session Ledger.", file=sys.stderr)
        raise SystemExit(1)

    return resolved_project_id, repository, detected


def find_open_session_for_repository(repository_id: str, branch_name: str | None = None) -> dict | None:
    query_items: list[tuple[str, str]] = [
        ("repository_id", repository_id),
        ("status", "open"),
    ]
    if branch_name:
        query_items.append(("branch_name", branch_name))

    sessions = api_request("GET", f"/sessions/filter?{parse.urlencode(query_items)}")
    assert isinstance(sessions, list)
    return sessions[0] if sessions else None


def resolve_current_session(
    *,
    project_id: str | None,
    project_slug: str | None,
    cwd: str | None,
    require_open: bool = True,
) -> tuple[dict | None, dict | None, dict[str, str | None]]:
    _, repository, detected = resolve_repository_for_current_workspace(
        project_id=project_id,
        project_slug=project_slug,
        cwd=cwd,
        require_registered=require_open,
    )

    if repository is None:
        return None, None, detected

    session = find_open_session_for_repository(repository["id"], detected["branch"])
    if session is None and require_open:
        print("No open session found for the current workspace.", file=sys.stderr)
        raise SystemExit(1)

    return repository, session, detected


def project_create(args: argparse.Namespace) -> None:
    payload = {
        "name": args.name,
        "slug": args.slug,
        "description": args.description,
    }
    print_json(api_request("POST", "/projects", payload))


def project_list(_: argparse.Namespace) -> None:
    print_json(api_request("GET", "/projects"))


def repository_create(args: argparse.Namespace) -> None:
    payload = {
        "project_id": args.project_id,
        "name": args.name,
        "local_path": args.local_path,
        "default_branch": args.default_branch,
        "remote_url": args.remote_url,
    }
    print_json(api_request("POST", "/repositories", payload))


def repository_detect(args: argparse.Namespace) -> None:
    print_json(detect_git_repository(args.cwd))


def repository_list(args: argparse.Namespace) -> None:
    suffix = ""
    if args.project_id:
        suffix = "?" + parse.urlencode({"project_id": args.project_id})
    print_json(api_request("GET", f"/repositories{suffix}"))


def repository_register_current(args: argparse.Namespace) -> None:
    project_id = resolve_project_id(args.project_id, args.project_slug)
    detected = detect_git_repository(args.cwd)
    existing = find_repository_for_path(project_id, detected["root"] or "")
    if existing is not None:
        print_json(existing)
        return

    payload = {
        "project_id": project_id,
        "name": args.name or detected["name"],
        "local_path": detected["root"],
        "default_branch": args.default_branch or detected["branch"],
        "remote_url": args.remote_url or detected["remote_url"],
    }
    print_json(api_request("POST", "/repositories", payload))


def session_create(args: argparse.Namespace) -> None:
    payload = {
        "project_id": args.project_id,
        "repository_id": args.repository_id,
        "branch_name": args.branch_name,
        "title": args.title,
        "goal": args.goal,
    }
    print_json(api_request("POST", "/sessions", payload))


def session_list(args: argparse.Namespace) -> None:
    query: list[tuple[str, str]] = []
    if args.project_id:
        query.append(("project_id", args.project_id))
    if args.repository_id:
        query.append(("repository_id", args.repository_id))
    if args.branch_name:
        query.append(("branch_name", args.branch_name))
    if args.status:
        query.append(("status", args.status))

    path = "/sessions"
    if query:
        path = f"/sessions/filter?{parse.urlencode(query)}"
    print_json(api_request("GET", path))


def session_detail(args: argparse.Namespace) -> None:
    print_json(api_request("GET", f"/sessions/{args.session_id}"))


def session_close(args: argparse.Namespace) -> None:
    print_json(api_request("POST", f"/sessions/{args.session_id}/close"))


def session_current(args: argparse.Namespace) -> None:
    repository, session, detected = resolve_current_session(
        project_id=args.project_id,
        project_slug=args.project_slug,
        cwd=args.cwd,
        require_open=False,
    )
    print_json(
        {
            "workspace": detected,
            "repository": repository,
            "session": session,
        }
    )


def session_start_current(args: argparse.Namespace) -> None:
    project_id = resolve_project_id(args.project_id, args.project_slug)
    detected = detect_git_repository(args.cwd)
    repository = find_repository_for_path(project_id, detected["root"] or "")

    if repository is None:
        payload = {
            "project_id": project_id,
            "name": detected["name"],
            "local_path": detected["root"],
            "default_branch": detected["branch"],
            "remote_url": detected["remote_url"],
        }
        repository = api_request("POST", "/repositories", payload)

    if args.reuse_open:
        query_items: list[tuple[str, str]] = [
            ("repository_id", repository["id"]),
            ("status", "open"),
        ]
        if detected["branch"]:
            query_items.append(("branch_name", detected["branch"]))
        query = parse.urlencode(query_items)
        sessions = api_request("GET", f"/sessions/filter?{query}")
        assert isinstance(sessions, list)
        if sessions:
            if not args.skip_snapshot:
                create_workspace_snapshot_event(sessions[0]["id"], args.cwd, "cli-session-start")
            print_json(sessions[0])
            return

    title = args.title or f"Working in {repository['name']} ({detected['branch'] or 'unknown'})"
    payload = {
        "project_id": project_id,
        "repository_id": repository["id"],
        "branch_name": args.branch_name or detected["branch"],
        "title": title,
        "goal": args.goal,
    }
    session = api_request("POST", "/sessions", payload)
    if not args.skip_snapshot:
        create_workspace_snapshot_event(session["id"], args.cwd, "cli-session-start")
    print_json(session)


def note_add(args: argparse.Namespace) -> None:
    payload = {
        "session_id": args.session_id,
        "event_type": "note",
        "source": "cli",
        "payload": {
            "text": args.text,
            "tags": args.tags,
        },
    }
    print_json(api_request("POST", "/events", payload))


def note_add_current(args: argparse.Namespace) -> None:
    _, session, _ = resolve_current_session(
        project_id=args.project_id,
        project_slug=args.project_slug,
        cwd=args.cwd,
        require_open=True,
    )
    assert session is not None

    payload = {
        "session_id": session["id"],
        "event_type": "note",
        "source": "cli-current",
        "payload": {
            "text": args.text,
            "tags": args.tags,
        },
    }
    print_json(api_request("POST", "/events", payload))


def command_add(args: argparse.Namespace) -> None:
    payload = {
        "session_id": args.session_id,
        "event_type": "terminal_command",
        "source": "cli",
        "payload": {
            "command": args.command,
            "exit_code": args.exit_code,
            "cwd": args.cwd or os.getcwd(),
            "output_excerpt": args.output,
            "duration_ms": args.duration_ms,
        },
    }
    print_json(api_request("POST", "/events", payload))


def command_run(args: argparse.Namespace) -> None:
    if not args.command_parts:
        print("No command provided to run.", file=sys.stderr)
        raise SystemExit(2)

    command_parts = args.command_parts
    if command_parts and command_parts[0] == "--":
        command_parts = command_parts[1:]
    if not command_parts:
        print("No command provided to run.", file=sys.stderr)
        raise SystemExit(2)

    cwd = args.cwd or os.getcwd()
    started_at = time.perf_counter()

    completed = subprocess.run(
        command_parts,
        cwd=cwd,
        capture_output=True,
        text=True,
    )

    duration_ms = int((time.perf_counter() - started_at) * 1000)
    combined_output = "\n".join(part for part in [completed.stdout, completed.stderr] if part).strip()
    excerpt = combined_output[: args.max_output_chars] if combined_output else None

    payload = {
        "session_id": args.session_id,
        "event_type": "terminal_command",
        "source": "cli-runner",
        "payload": {
            "command": " ".join(command_parts),
            "argv": command_parts,
            "exit_code": completed.returncode,
            "cwd": cwd,
            "output_excerpt": excerpt,
            "duration_ms": duration_ms,
        },
    }
    api_request("POST", "/events", payload)
    if getattr(args, "capture_snapshot", False):
        create_workspace_snapshot_event(args.session_id, cwd, "cli-command-run")

    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)

    raise SystemExit(completed.returncode)


def command_run_current(args: argparse.Namespace) -> None:
    _, session, _ = resolve_current_session(
        project_id=args.project_id,
        project_slug=args.project_slug,
        cwd=args.cwd,
        require_open=True,
    )
    assert session is not None

    delegated = argparse.Namespace(
        session_id=session["id"],
        cwd=args.cwd,
        max_output_chars=args.max_output_chars,
        command_parts=args.command_parts,
        capture_snapshot=not args.skip_snapshot,
    )
    command_run(delegated)


def workspace_snapshot_current(args: argparse.Namespace) -> None:
    _, session, _ = resolve_current_session(
        project_id=args.project_id,
        project_slug=args.project_slug,
        cwd=args.cwd,
        require_open=True,
    )
    assert session is not None
    print_json(create_workspace_snapshot_event(session["id"], args.cwd, "cli-workspace-snapshot"))


def resume_get(_: argparse.Namespace) -> None:
    print_json(api_request("GET", "/resume"))


def resume_get_filtered(args: argparse.Namespace) -> None:
    if args.project_slug and not args.project_id:
        args.project_id = resolve_project_id(None, args.project_slug)

    if args.current_repo:
        project_id = resolve_project_id(args.project_id, args.project_slug)
        detected = detect_git_repository(args.cwd)
        repository = find_repository_for_path(project_id, detected["root"] or "")
        if repository is None:
            print("Current repository is not registered in Session Ledger.", file=sys.stderr)
            raise SystemExit(1)
        args.repository_id = repository["id"]
        if args.branch_name is None:
            args.branch_name = detected["branch"]

    query: list[tuple[str, str]] = []
    if args.project_id:
        query.append(("project_id", args.project_id))
    if args.repository_id:
        query.append(("repository_id", args.repository_id))
    if args.branch_name:
        query.append(("branch_name", args.branch_name))

    suffix = ""
    if query:
        suffix = "?" + parse.urlencode(query)

    print_json(api_request("GET", f"/resume{suffix}"))


def handoff_get(args: argparse.Namespace) -> None:
    print_json(api_request("GET", f"/sessions/{args.session_id}/handoff"))


def handoff_current(args: argparse.Namespace) -> None:
    _, session, _ = resolve_current_session(
        project_id=args.project_id,
        project_slug=args.project_slug,
        cwd=args.cwd,
        require_open=True,
    )
    assert session is not None
    print_json(api_request("GET", f"/sessions/{session['id']}/handoff"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Session Ledger CLI")
    subparsers = parser.add_subparsers(dest="command_group", required=True)

    project_parser = subparsers.add_parser("project", help="Project actions")
    project_subparsers = project_parser.add_subparsers(dest="project_command", required=True)
    project_create_parser = project_subparsers.add_parser("create", help="Create a project")
    project_create_parser.add_argument("--name", required=True)
    project_create_parser.add_argument("--slug", required=True)
    project_create_parser.add_argument("--description")
    project_create_parser.set_defaults(func=project_create)
    project_list_parser = project_subparsers.add_parser("list", help="List projects")
    project_list_parser.set_defaults(func=project_list)

    repository_parser = subparsers.add_parser("repository", help="Repository actions")
    repository_subparsers = repository_parser.add_subparsers(dest="repository_command", required=True)
    repository_create_parser = repository_subparsers.add_parser("create", help="Create a repository")
    repository_create_parser.add_argument("--project-id", required=True)
    repository_create_parser.add_argument("--name", required=True)
    repository_create_parser.add_argument("--local-path")
    repository_create_parser.add_argument("--default-branch")
    repository_create_parser.add_argument("--remote-url")
    repository_create_parser.set_defaults(func=repository_create)
    repository_detect_parser = repository_subparsers.add_parser("detect", help="Detect current git repository")
    repository_detect_parser.add_argument("--cwd")
    repository_detect_parser.set_defaults(func=repository_detect)
    repository_register_current_parser = repository_subparsers.add_parser(
        "register-current",
        help="Detect and register the current git repository",
    )
    repository_register_current_parser.add_argument("--project-id")
    repository_register_current_parser.add_argument("--project-slug")
    repository_register_current_parser.add_argument("--cwd")
    repository_register_current_parser.add_argument("--name")
    repository_register_current_parser.add_argument("--default-branch")
    repository_register_current_parser.add_argument("--remote-url")
    repository_register_current_parser.set_defaults(func=repository_register_current)
    repository_list_parser = repository_subparsers.add_parser("list", help="List repositories")
    repository_list_parser.add_argument("--project-id")
    repository_list_parser.set_defaults(func=repository_list)

    session_parser = subparsers.add_parser("session", help="Session actions")
    session_subparsers = session_parser.add_subparsers(dest="session_command", required=True)
    session_create_parser = session_subparsers.add_parser("create", help="Create a session")
    session_create_parser.add_argument("--project-id", required=True)
    session_create_parser.add_argument("--repository-id")
    session_create_parser.add_argument("--branch-name")
    session_create_parser.add_argument("--title", required=True)
    session_create_parser.add_argument("--goal")
    session_create_parser.set_defaults(func=session_create)
    session_list_parser = session_subparsers.add_parser("list", help="List sessions")
    session_list_parser.add_argument("--project-id")
    session_list_parser.add_argument("--repository-id")
    session_list_parser.add_argument("--branch-name")
    session_list_parser.add_argument("--status", choices=["open", "closed"])
    session_list_parser.set_defaults(func=session_list)
    session_start_current_parser = session_subparsers.add_parser(
        "start-current",
        help="Detect the current repo and start a session for it",
    )
    session_start_current_parser.add_argument("--project-id")
    session_start_current_parser.add_argument("--project-slug")
    session_start_current_parser.add_argument("--cwd")
    session_start_current_parser.add_argument("--branch-name")
    session_start_current_parser.add_argument("--title")
    session_start_current_parser.add_argument("--goal")
    session_start_current_parser.add_argument("--reuse-open", action="store_true")
    session_start_current_parser.add_argument("--skip-snapshot", action="store_true")
    session_start_current_parser.set_defaults(func=session_start_current)
    session_detail_parser = session_subparsers.add_parser("detail", help="Get session detail")
    session_detail_parser.add_argument("--session-id", required=True)
    session_detail_parser.set_defaults(func=session_detail)
    session_current_parser = session_subparsers.add_parser(
        "current",
        help="Get the current workspace repository and open session",
    )
    session_current_parser.add_argument("--project-id")
    session_current_parser.add_argument("--project-slug")
    session_current_parser.add_argument("--cwd")
    session_current_parser.set_defaults(func=session_current)
    session_close_parser = session_subparsers.add_parser("close", help="Close a session")
    session_close_parser.add_argument("--session-id", required=True)
    session_close_parser.set_defaults(func=session_close)

    note_parser = subparsers.add_parser("note", help="Note event actions")
    note_subparsers = note_parser.add_subparsers(dest="note_command", required=True)
    note_add_parser = note_subparsers.add_parser("add", help="Add a note event")
    note_add_parser.add_argument("--session-id", required=True)
    note_add_parser.add_argument("--text", required=True)
    note_add_parser.add_argument("--tags", nargs="*", default=[])
    note_add_parser.set_defaults(func=note_add)
    note_current_parser = note_subparsers.add_parser("current", help="Add a note to the current open session")
    note_current_parser.add_argument("--project-id")
    note_current_parser.add_argument("--project-slug")
    note_current_parser.add_argument("--cwd")
    note_current_parser.add_argument("--text", required=True)
    note_current_parser.add_argument("--tags", nargs="*", default=[])
    note_current_parser.set_defaults(func=note_add_current)

    command_parser = subparsers.add_parser("command", help="Terminal command event actions")
    command_subparsers = command_parser.add_subparsers(dest="command_command", required=True)
    command_add_parser = command_subparsers.add_parser("add", help="Add a terminal command event")
    command_add_parser.add_argument("--session-id", required=True)
    command_add_parser.add_argument("--command", required=True)
    command_add_parser.add_argument("--exit-code", type=int, default=0)
    command_add_parser.add_argument("--cwd")
    command_add_parser.add_argument("--output")
    command_add_parser.add_argument("--duration-ms", type=int)
    command_add_parser.set_defaults(func=command_add)

    command_run_parser = command_subparsers.add_parser("run", help="Run a command and log it")
    command_run_parser.add_argument("--session-id", required=True)
    command_run_parser.add_argument("--cwd")
    command_run_parser.add_argument("--max-output-chars", type=int, default=2000)
    command_run_parser.add_argument("command_parts", nargs=argparse.REMAINDER)
    command_run_parser.set_defaults(func=command_run)
    command_run_current_parser = command_subparsers.add_parser(
        "run-current",
        help="Run a command and log it to the current open session",
    )
    command_run_current_parser.add_argument("--project-id")
    command_run_current_parser.add_argument("--project-slug")
    command_run_current_parser.add_argument("--cwd")
    command_run_current_parser.add_argument("--max-output-chars", type=int, default=2000)
    command_run_current_parser.add_argument("--skip-snapshot", action="store_true")
    command_run_current_parser.add_argument("command_parts", nargs=argparse.REMAINDER)
    command_run_current_parser.set_defaults(func=command_run_current)

    workspace_parser = subparsers.add_parser("workspace", help="Workspace context actions")
    workspace_subparsers = workspace_parser.add_subparsers(dest="workspace_command", required=True)
    workspace_snapshot_parser = workspace_subparsers.add_parser(
        "snapshot-current",
        help="Capture a workspace snapshot for the current open session",
    )
    workspace_snapshot_parser.add_argument("--project-id")
    workspace_snapshot_parser.add_argument("--project-slug")
    workspace_snapshot_parser.add_argument("--cwd")
    workspace_snapshot_parser.set_defaults(func=workspace_snapshot_current)

    resume_parser = subparsers.add_parser("resume", help="Get latest resume payload")
    resume_parser.add_argument("--project-id")
    resume_parser.add_argument("--project-slug")
    resume_parser.add_argument("--repository-id")
    resume_parser.add_argument("--branch-name")
    resume_parser.add_argument("--cwd")
    resume_parser.add_argument("--current-repo", action="store_true")
    resume_parser.set_defaults(func=resume_get_filtered)

    handoff_parser = subparsers.add_parser("handoff", help="Generate a session handoff payload")
    handoff_subparsers = handoff_parser.add_subparsers(dest="handoff_command", required=True)
    handoff_session_parser = handoff_subparsers.add_parser("session", help="Get handoff for a specific session")
    handoff_session_parser.add_argument("--session-id", required=True)
    handoff_session_parser.set_defaults(func=handoff_get)
    handoff_current_parser = handoff_subparsers.add_parser(
        "current",
        help="Get handoff for the current open workspace session",
    )
    handoff_current_parser.add_argument("--project-id")
    handoff_current_parser.add_argument("--project-slug")
    handoff_current_parser.add_argument("--cwd")
    handoff_current_parser.set_defaults(func=handoff_current)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
