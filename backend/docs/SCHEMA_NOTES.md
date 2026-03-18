# Schema Notes

These are the first concrete persistence models added to the backend:

- `projects`
- `sessions`
- `events`

This is enough to support the first usable vertical slice:

1. create a project
2. open a session
3. ingest notes/commands/git events
4. build a resume response from those records

Next persistence additions:

- `repositories`
- `summaries`
- `tags`
- `handoffs`
- `embeddings`
