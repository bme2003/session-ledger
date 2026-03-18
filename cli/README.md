# Session Ledger CLI

This folder contains the first lightweight CLI helper for Session Ledger.

Git-aware commands also work for non-git directories. If the current path is not a git repo yet, Session Ledger will fall back to using the directory itself as a local workspace and leave branch/remote metadata empty.

Current supported actions:

- create a project
- list projects
- create a repository
- detect the current repository
- register the current repository automatically
- list repositories
- create a session
- start a session from the current repository automatically
- list sessions
- inspect the current workspace session
- inspect session detail
- close a session
- add a note event
- add a note to the current workspace session
- add a terminal command event
- run and automatically log a terminal command
- run and log a command against the current workspace session
- fetch the current resume payload
- capture a workspace snapshot for the current session
- generate a structured handoff for a session

Example usage:

```bash
python3 cli/session_ledger.py project create --name "Session Ledger" --slug "session-ledger"
python3 cli/session_ledger.py project list
python3 cli/session_ledger.py repository detect
python3 cli/session_ledger.py repository register-current --project-slug session-ledger --cwd /home/brodyengland/session-ledger
python3 cli/session_ledger.py session start-current --project-slug session-ledger --reuse-open --cwd /home/brodyengland/session-ledger
python3 cli/session_ledger.py session current --project-slug session-ledger --cwd /home/brodyengland/session-ledger
python3 cli/session_ledger.py session list --project-id <project_id> --status open
python3 cli/session_ledger.py note current --project-slug session-ledger --cwd /home/brodyengland/session-ledger --text "Swapped in SQLAlchemy-backed repositories."
python3 cli/session_ledger.py command add --session-id <session_id> --command "pytest -q" --exit-code 1 --output "Import error in app.repositories"
python3 cli/session_ledger.py command run --session-id <session_id> --cwd /home/brodyengland/session-ledger -- python3 -m py_compile backend/app/main.py
python3 cli/session_ledger.py command run-current --project-slug session-ledger --cwd /home/brodyengland/session-ledger -- python3 -m py_compile backend/app/main.py
python3 cli/session_ledger.py workspace snapshot-current --project-slug session-ledger --cwd /home/brodyengland/session-ledger
python3 cli/session_ledger.py session detail --session-id <session_id>
python3 cli/session_ledger.py resume --project-slug session-ledger --current-repo --cwd /home/brodyengland/session-ledger
python3 cli/session_ledger.py handoff current --project-slug session-ledger --cwd /home/brodyengland/session-ledger
python3 cli/session_ledger.py session close --session-id <session_id>
```

## Optional shell helpers

You can also source:

```bash
source /home/brodyengland/session-ledger/cli/session-ledger-shell.sh
```

That exposes convenience helpers:

- `slrepo`
- `slregister <project-slug> [repo-path]`
- `slstart <project-slug> [repo-path]`
- `slresume <project-slug> [repo-path]`
- `slhandoff <project-slug> [repo-path]`
- `slsession <project-slug> [repo-path]`
- `slnote <project-slug> [repo-path] --text "..."`
- `slsnapshot <project-slug> [repo-path]`
- `slrun <session-id> -- <command...>`
- `slrunhere <project-slug> [repo-path] -- <command...>`
