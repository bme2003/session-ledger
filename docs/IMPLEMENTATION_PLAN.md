# Session Ledger Implementation Plan

## Phase 0: Foundations

- Finalize product scope
- Stand up repo structure
- Define API versioning and configuration pattern
- Decide first ingestion method: CLI + manual notes

## Phase 1: Core Backend

- Add SQLAlchemy models
- Add Alembic migrations
- Create project and session CRUD
- Add event ingestion endpoint
- Add basic repository/session listing

Deliverable:
- a backend that can store projects, sessions, and raw events

## Phase 2: Resume Workflow

- Add summary table and service layer
- Create a deterministic session digest before AI
- Add `/resume` endpoint
- Add touched-file extraction from git payloads

Deliverable:
- a usable resume view payload

## Phase 3: Search and AI

- Add embeddings provider abstraction
- Add semantic indexing
- Add `/search` endpoint
- Add source-cited AI summaries

Deliverable:
- search and AI-assisted recall

## Phase 4: Frontend

- Build dashboard shell
- Project list page
- Session detail page
- Resume view page
- Search UI

Deliverable:
- usable browser UI for the MVP

## Phase 5: CLI and Automation

- Build CLI note capture
- Build terminal command capture
- Add git enrichment jobs
- Add daily digest automation with n8n

Deliverable:
- end-to-end developer workflow

## Immediate Next Tasks

1. Define database models and migrations
2. Implement event ingestion schema
3. Implement project and session service layer
4. Add resume endpoint backed by stub summarization
5. Create the first CLI helper
