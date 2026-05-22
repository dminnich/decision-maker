# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Decision Maker is an exploding time-based polling system designed for gitops integration. Polls are submitted via API as markdown templates (file upload or URL), participants vote through a minimal web UI or API using magic links, and results are delivered as markdown — either committed to a git repo (GitLab/Gitea/GitHub) or emailed as attachments.

The web UI is intentionally minimal: voting, signup, and a landing page only. No poll creation, history, or dashboards in the UI. The primary interface is the API, intended for CI/CD pipelines and bots.

## Architecture

- **Backend:** Python with FastAPI
- **Frontend:** Jinja2 SSR templates, minimal JS (dark/light mode toggle only)
- **Database:** SQLAlchemy ORM, multi-DB — SQLite (dev/small) and PostgreSQL (prod). `psycopg[binary]` for PostgreSQL (pre-built wheels, no compiler needed). Alembic for migrations, auto-applied on container start via entrypoint.
- **Background tasks:** Single in-process async loop (no Celery/Redis/APScheduler). Runs every 30s checking for: expired polls to close, fully-voted polls to close, results to deliver, expired drafts to purge, delivered polls to purge. DB is source of truth; Docker `restart: always` handles crash recovery.
- **Auth:** `dm_`-prefixed API keys (90-day expiry) for pollsters. Magic link tokens for voting and signup — no passwords anywhere. Admin god token (`ADMIN_API_TOKEN` ENV) for abuse response.
- **Token hashing:** HMAC-SHA256 keyed with `SECRET_KEY` (stdlib `hmac`/`hashlib`). Tokens are high-entropy `secrets.token_urlsafe(32+)`, so fast hashing is safe and enables direct DB lookups. No argon2 needed.
- **Deployment:** Docker container with Caddy reverse proxy (TLS termination), docker-compose with optional PostgreSQL service via profiles. All config via ENV, secrets via `.env`.
- **No compiled C extensions** — all Python deps install from pre-built wheels. Dockerfile needs no `gcc` or system dev packages.

## Poll Lifecycle

1. Pollster submits markdown (file or URL) via `POST /api/v1/polls` with API key → draft created, preview magic link returned (valid 24h)
2. Pollster previews (read-only) → approves via button on preview page or `POST /api/v1/polls/{id}/approve` API call
3. On approval: close timer starts, vote emails sent to participants (unless debug mode)
4. Participants click magic link → vote via web UI or `POST /api/v1/vote/{token}` API → one-time use link consumed
5. Poll closes when time expires, all participants vote, or pollster force-closes (with required comment)
6. Results markdown generated and delivered (email attachment or git commit), then poll is purged from DB

## Auth Flows

- **Voters:** No signup needed. Magic link from email is their auth, scoped to one poll. Can view poll via `GET /api/v1/vote/{token}` and vote via `POST /api/v1/vote/{token}`.
- **Pollster signup:** Enter email → magic link emailed (valid 24h) → click → API key shown with rotation instructions and 90-day expiry notice
- **API key rotation:** Via web form (same as signup) or `POST /api/v1/auth/rotate` with current key
- **Account purge:** `DELETE /api/v1/auth/account` — removes user, does not affect existing polls/votes (FK SET NULL)
- **Admin:** `ADMIN_API_TOKEN` for `DELETE /api/v1/admin/users/{id}` and `DELETE /api/v1/admin/polls/{id}`
- **All API auth:** `Authorization: Bearer` header only — no query param auth

## Markdown Template Format

```
Question: The topic to vote on
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 hour | 1 day | 1 week | 2 weeks | 3 weeks
Results delivery: email | git
Voting delivery: email
Options:
- Option A
- Option B
```

No `Pollster:` field — pollster is identified by the API key used to submit. 2-10 options enforced. Duplicate participant emails return an error. Results and voting delivery methods are per-poll, set by the pollster, and validated against supported options.

## Key Design Decisions

- **Pollster identity from API key, not markdown** — simpler, tamper-proof, one fewer field to validate
- **HMAC-SHA256 over argon2** — all tokens are machine-generated with high entropy; fast hashing enables direct DB lookups; `SECRET_KEY` adds defense-in-depth
- **psycopg[binary] over asyncpg** — pre-built wheels, no compiler needed
- **API keys over JWT** — users are bots/CI pipelines, instant revocation matters, single-service architecture
- **No query param auth** — all API auth via `Authorization: Bearer` header
- **Voter magic link as API auth** — voters don't need accounts; magic link token in URL path is scoped, one-time, and sufficient for both web and API flows
- **Debug mode on approve only** — participant vote links returned in approve response, since tokens generated at approval time. Gated by `ENABLE_DEBUG_MODE=true` ENV var — disabled in production.
- **Per-poll delivery methods** — results delivery (email attachment or git commit) and voting delivery (email, extensible for slack etc.) set per-poll in markdown, not globally. Git supports GitLab, Gitea, and GitHub.
- **Polls survive user deletion** — `polls.user_id` FK uses SET NULL
- **Single background loop** — all scheduled checks in one async loop, 30s interval, no external dependencies
- **Magic tokens table for signup/rotate** — separate from users table because user may not exist yet (chicken-and-egg at signup time)
- **Landing/signup pages** — clearly state signup is for pollsters who want to create polls, not for voters

## Cleanup Behavior

- Draft polls purged after 24 hours if not approved
- Completed polls purged after results are delivered
- Rate limit records purged after 1 hour
- DB only contains: active polls + unexpired drafts

## Development Practices

Specification-driven and test-driven development. Tests written alongside implementation. Each `app/*.py` module has a corresponding `tests/test_*.py`. Tests use in-memory SQLite, mock SMTP, mock httpx. No external service dependencies in tests.

## Reference

- Full implementation plan: `.claude/plans/stateless-hatching-starfish.md`
- Planning conversation summary: `claude-conversation.md`
