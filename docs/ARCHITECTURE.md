# Session Ledger Architecture

## 1. Overview

Session Ledger is structured as a small collection of services:

- FastAPI backend for ingestion, querying, and orchestration
- Postgres for durable structured storage
- Redis for background jobs and caching
- Worker process for summarization and indexing
- Optional AI provider layer for embeddings and summaries
- Future frontend for dashboards and resume/search workflows

## 2. Architecture Goals

- Local-first and self-hosted
- Clear data lineage from raw events to summaries
- Easy to evolve from single-user to team workflows
- Modular AI provider support

## 3. High-Level Components

### API Service

Responsibilities:

- project and session CRUD
- event ingestion
- search requests
- resume-work responses
- auth and configuration

### Worker Service

Responsibilities:

- session summarization
- embedding generation
- index refresh
- handoff generation
- async enrichment

### Database

Postgres stores:

- users
- projects
- repositories
- sessions
- raw events
- summaries
- tags
- embeddings metadata

### Redis

Used for:

- background job dispatch
- rate-limited processing
- transient cache for resume/search results

### AI Provider Layer

Provider abstraction supports:

- local Ollama
- OpenAI-compatible endpoints
- fallback no-AI mode

## 4. Domain Model

### Core Entities

#### User

- `id`
- `email`
- `display_name`
- `created_at`

#### Project

- `id`
- `name`
- `slug`
- `description`
- `owner_id`

#### Repository

- `id`
- `project_id`
- `name`
- `local_path`
- `default_branch`
- `remote_url`

#### Session

- `id`
- `project_id`
- `repository_id`
- `branch_name`
- `title`
- `goal`
- `status`
- `started_at`
- `ended_at`

#### Event

- `id`
- `session_id`
- `event_type`
- `source`
- `payload_json`
- `created_at`

#### Summary

- `id`
- `session_id`
- `summary_type`
- `content`
- `supporting_event_ids`
- `generated_at`

## 5. Event Types

Planned event taxonomy:

- `note`
- `decision`
- `bookmark`
- `terminal_command`
- `terminal_output`
- `git_status`
- `git_diff`
- `git_commit`
- `branch_switch`
- `test_result`
- `error`

## 6. Key Flows

### Ingestion Flow

1. User or CLI submits event to API
2. API validates and stores raw event
3. API enqueues enrichment/summarization work
4. Worker derives metadata or summary artifacts

### Resume Flow

1. User requests resume for a repo or branch
2. API finds latest open or recent session
3. API fetches:
   - latest summary
   - recent events
   - touched files
   - pinned notes
4. API optionally asks AI provider for a resume brief
5. API returns evidence-backed response

### Search Flow

1. User sends query
2. API performs keyword and/or semantic retrieval
3. API ranks results
4. API returns either:
   - direct matching records
   - synthesized answer with citations

## 7. Proposed MVP API Surface

- `GET /health`
- `GET /api/v1/projects`
- `POST /api/v1/projects`
- `GET /api/v1/projects/{project_id}`
- `GET /api/v1/sessions`
- `POST /api/v1/sessions`
- `POST /api/v1/events`
- `GET /api/v1/sessions/{session_id}`
- `GET /api/v1/resume`
- `GET /api/v1/search`

## 8. Data Storage Strategy

### Raw Storage

All source artifacts should be preserved in structured form first.

### Derived Storage

Summaries, embeddings, and tags are derived outputs and can be recomputed.

### Traceability

Every summary should retain references to its source event IDs.

## 9. Security Considerations

- Local auth before multi-user support
- Secret redaction rules on ingestion
- Configurable provider keys via environment variables
- Auditability for generated summaries

## 10. Deployment Plan

MVP local deployment:

- backend service
- worker service
- Postgres
- Redis
- optional Ollama

All suitable for Docker Compose on the current server.
