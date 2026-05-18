# Decision Maker — Planning Conversation Summary

Captured: 2026-05-17

## Initial Vision

User wants an "exploding time-based polling system" for their company (values open source, privacy, sovereignty). The app is designed for gitops workflows — polls are committed as markdown templates to repos, submitted via CI/CD, and results are committed back.

## Core Requirements Established

- **Backend:** Python FastAPI
- **Frontend:** Minimal web UI for voting only (Jinja2 SSR), not for poll creation/management
- **Poll lifecycle:** Markdown template → API submission → preview → approve → vote → close → results
- **Auth:** API keys for pollsters, magic links for voters (no passwords anywhere)
- **Deployment:** Docker with HTTPS, multi-database (SQLite + PostgreSQL)
- **Results delivery:** Email attachment or git commit (GitLab/Gitea)

## Key Decisions Made During Planning

### Poll Lifecycle Refinements
- Poll creation accepts markdown file upload OR HTTPS link to a markdown file
- Two-step flow: draft (preview, valid 24h) → approve (go live)
- No skip-preview option in UI, but bots can create draft then immediately call approve API
- Preview page is read-only with "next steps" — approve button + API instructions, or edit & resubmit
- Drafts self-destruct after 24 hours
- Close timer starts from approval moment, not draft creation
- Immutable once approved — no editing options/participants

### Pollster Identity
- **Decision:** Remove `Pollster:` field from markdown template. Pollster identified by cross-referencing the API key used to submit the poll against the `users` table.
- **Rationale:** Simpler, tamper-proof, one fewer field to validate.

### Voting
- Single choice only (no multi-select or ranked choice)
- Full transparency — who voted for what is visible to all
- Voter magic links are one-time use — no vote editing
- After voting, revisiting link shows "thanks" message
- **Voters can vote via web UI OR API** — `GET /api/v1/vote/{token}` to view poll, `POST /api/v1/vote/{token}` to cast vote
- Voters do NOT need to sign up — magic link is their auth, scoped to one poll

### Poll Closing
- Closes when time expires OR all participants vote (whichever first)
- Pollster can force-close via API with required comment
- Ties labeled as "Tie" — pollster facilitates outside discussion
- Valid "Closes in" values: 1 hour, 1 day, 1 week, 2 weeks, 3 weeks

### Auth & Security
- API keys prefixed `dm_`, URL-safe tokens
- **API keys expire after 90 days** — users must rotate before expiry
- API key reveal page includes rotation instructions
- Signup/rotate magic links valid 24 hours
- Simple email rate limiting: 3 requests per email per hour (LAN deployment)
- **All API auth via `Authorization: Bearer` header only** — no query param auth
- Admin god token (`ADMIN_API_TOKEN` ENV) for abuse response endpoints

### Account Management
- `DELETE /api/v1/auth/account` — user can purge their account, polls/votes remain (FK SET NULL)
- Admin can remove users/polls via god token endpoints

### Token Hashing
- **Decision:** HMAC-SHA256 (stdlib `hmac`/`hashlib`) instead of argon2
- **Rationale:** All tokens are machine-generated with `secrets.token_urlsafe(32+)` = 256+ bits entropy. Brute-force infeasible regardless of hash speed. HMAC-SHA256 enables direct DB lookups. `SECRET_KEY` adds defense-in-depth if DB is exfiltrated.
- **No security tradeoff** — argon2 is for low-entropy passwords, not high-entropy tokens

### Database Dependencies
- **Decision:** `psycopg[binary]` instead of `asyncpg` for PostgreSQL
- **Rationale:** Pre-built wheels, no compiler or system dev packages needed in Docker image. No security tradeoff — both are production-grade, well-maintained drivers.
- **Decision:** Drop `argon2-cffi` entirely — using stdlib for HMAC-SHA256
- **Result:** Dockerfile needs no `gcc`, `libpq-dev`, or any `apt-get` — pure pip install

### Database Migrations
- **Decision:** Alembic
- **Rationale:** Industry standard for SQLAlchemy, autogenerate from models, rollback support, works with both SQLite and PostgreSQL. `create_all()` can't handle schema changes on existing databases. Migrations auto-applied on container start via entrypoint.

### Background Tasks
- **Decision:** FastAPI in-process async loop (approach a) — no Celery, Redis, or APScheduler
- **Rationale:** Zero external dependencies, single process, workload is modest (poll closures, cleanup, email sending). DB is source of truth for pending work. Docker `restart: always` handles crash recovery. Loop runs every 30 seconds.

### JWT vs API Keys
- **Decision:** API keys
- **Rationale:** Users are bots and CI/CD pipelines, not humans with sessions. Instant revocation matters (rotate = old key dies immediately). No session management needed. Single-service architecture — JWT's stateless benefit doesn't apply.

### Magic Tokens Table
- Preview tokens stored on `polls` table (1:1, poll exists when token created)
- Vote tokens stored on `participants` table (1:1, participant exists when token created)
- Signup/rotate tokens in separate `magic_tokens` table (chicken-and-egg: user doesn't exist yet at signup time)

### Infrastructure
- Caddy reverse proxy in docker-compose for HTTPS (auto-provisions TLS certs)
- Jinja2 SSR, clean/minimal UI with dark/light mode toggle
- Docker-compose profiles: default (SQLite + Caddy), `--profile postgres` adds PostgreSQL
- All config via ENV vars, secrets via `.env` files

### UI/UX
- Landing page and signup page clearly state signup is for pollsters who want to create polls, not for voters
- Email format: HTML
- Email sender configurable via ENV, default: `Decision Maker Tool <noreply@example.com>`

### Cleanup
- Draft polls purged after 24 hours if not approved
- Completed polls purged after results delivered
- Rate limit records purged after 1 hour
- DB only contains: active polls + unexpired drafts

### Validation
- 2-10 options per poll
- Duplicate participant emails → error
- Valid email format required on participants

### Results Delivery to Git
- GitLab and Gitea support (direct branch commit)
- Filename: `{UTC-datetime}_{question}_{pollster}.md` with special chars/spaces sanitized
