# Session Ledger PRD

## 1. Product Summary

Session Ledger is a self-hosted developer memory platform that captures coding-session context and turns it into a structured timeline, searchable history, and resume-ready summary.

It is designed to reduce the cost of interruption, context switching, and forgotten intent.

## 2. Problem Statement

Developers lose time because context evaporates.

Typical pain points:

- Returning to a repo after a day or a week and forgetting what was in progress
- Remembering what changed, but not why it changed
- Losing the chain between commands, diffs, errors, and decisions
- Handing work off poorly because there is no structured session record
- Repeating the same troubleshooting or setup work across projects

Existing tools help write code, store commits, or manage issues, but they rarely preserve the narrative of development work.

## 3. Product Vision

Give developers a durable memory layer for software work.

A good Session Ledger instance should answer:

- What was I doing?
- Why was I doing it?
- What did I change?
- What blocked me?
- What should I do next?

## 4. Target Users

### Primary User

Individual developers who:

- work across multiple repos
- frequently pause and resume work
- value local/self-hosted tools
- want better handoff and context preservation

### Secondary User

Small engineering teams that want:

- better async handoffs
- searchable development timelines
- evidence-backed summaries for tickets and PRs

## 5. Goals

### Product Goals

- Reduce time to resume a paused software task
- Preserve development intent, not just raw artifacts
- Make session history searchable and explainable
- Keep the system local-first and privacy-conscious

### MVP Goals

- Capture structured project/session data
- Ingest notes, terminal commands, and git events
- Generate basic session summaries with source evidence
- Provide a "resume work" view

## 6. Non-Goals

- Fully autonomous coding agent
- Full IDE replacement
- Multi-user collaboration suite in v1
- Audio/video recording of work sessions
- Deep enterprise integrations in the MVP

## 7. User Stories

### Resume and Recall

- As a developer, I want to see the latest session for a repo so I can resume quickly.
- As a developer, I want to know what files I changed and why.
- As a developer, I want to ask natural-language questions about past work.

### Capture and Evidence

- As a developer, I want commands, notes, and git activity tied to the same session.
- As a developer, I want every summary to reference source events so I can verify it.
- As a developer, I want to manually pin key decisions so they are not lost.

### Sharing and Handoff

- As a developer, I want to generate a clean handoff summary for a project or task.
- As a developer, I want a session summary I can reuse in issues, PRs, or standups.

## 8. Functional Requirements

### MVP

1. Project management
   - Create and list projects
   - Associate repos with projects

2. Session management
   - Create sessions
   - Close sessions
   - Fetch latest session by project/repo/branch

3. Event ingestion
   - Notes
   - Terminal commands
   - Git events
   - Error and test-result events

4. Summaries
   - Store machine-generated session summary
   - Store blockers, goals, and next steps
   - Show supporting source events

5. Search
   - Keyword search over sessions and events
   - Semantic search as an optional enhancement

6. Resume workflow
   - Return the latest summary, touched files, pinned notes, and probable next actions

### Post-MVP

- Team accounts and permissions
- Editor extension
- Automatic repo watchers
- Issue tracker integrations
- Branch/PR-aware session grouping

## 9. Non-Functional Requirements

- Local-first operation
- Reasonable performance on a small VPS
- Explainable AI output with citations
- Graceful degradation when AI provider is unavailable
- Exportable data
- Redaction support for secrets in terminal output

## 10. Success Metrics

### MVP Metrics

- Resume time reduced for repeat work on the same repo
- Number of sessions captured per week
- Number of searches answered with useful context
- Number of handoffs generated

### Qualitative Signals

- "I can pick work back up quickly"
- "I remember why I changed this"
- "This saved me from repeating investigation"

## 11. Risks

- Capturing too much noisy data
- Low trust in AI summaries
- Privacy concerns around command/output capture
- Heavy setup burden

## 12. Mitigations

- Start with explicit ingestion only
- Keep source evidence visible
- Make AI optional
- Provide redaction hooks
- Keep the first install simple
