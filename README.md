# Decision Maker

An exploding time-based polling system designed for gitops workflows. Polls are submitted via API as markdown templates, participants vote through a web UI or API using magic links, and results are delivered as markdown — committed to a git repo or emailed as attachments.

The primary interface is the API, intended for CI/CD pipelines and bots. The web UI handles voting, signup, and a landing page only.

## Philosophy

Endless discussion is the enemy of progress. Decision Maker is built on the belief that good decisions require a clear moment of commitment.

Every poll is immutable once approved: the question, options, and deadline cannot be changed. Every vote is final. Results are delivered as plain text and optionally committed to a git repo, creating a permanent, auditable record of who decided what and when. This is intentional.

Short, enforced deadlines force conversations to turn into structured outcome. Transparency — full visibility of every vote and comment is seen by at least all participants and preferably by anybody in the organization. Together these constraints move teams from discussion to decision.

## How it works

1. Pollster submits a markdown poll template via API → gets a preview link
2. Pollster approves the poll → participants receive magic link vote emails
3. Participants click their link → vote in the browser or via API
4. Poll closes when the timer expires or all participants have voted
5. Results are delivered as markdown (git commit or email attachment) and the poll is purged

## Running

### Requirements

- Docker and Docker Compose

### Setup

Copy the example env file and fill in required values:

```bash
cp .env.example .env
```

Required variables:

| Variable | Description |
|---|---|
| `SECRET_KEY` | Random secret for token signing (e.g. `openssl rand -hex 32`) |
| `ADMIN_API_TOKEN` | Admin token for abuse response |
| `BASE_URL` | Public URL of your instance (e.g. `https://dm.example.com`) |
| `SMTP_HOST` | SMTP server for sending vote emails |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | SMTP credentials |
| `EMAIL_FROM` | From address for outgoing emails |

Optional git delivery:

| Variable | Description |
|---|---|
| `GIT_FORGE_TYPE` | `gitlab`, `gitea`, or `github` |
| `GIT_API_URL` | Git API base URL |
| `GIT_API_TOKEN` | Personal access token |
| `GIT_REPO` | `owner/repo` |
| `GIT_BRANCH` | Target branch (default: `main`) |
| `GIT_RESULTS_DIR` | Directory for result files (default: `decisions/`) |

### Start

```bash
# SQLite (development/small deployments)
docker compose up -d

# PostgreSQL
docker compose --profile postgres up -d
```

The app runs behind Caddy at ports 80/443. Set `DOMAIN` in your `.env` to your public domain for automatic TLS via Let's Encrypt. Defaults to `localhost` with a self-signed cert.

### Without Caddy (external reverse proxy)

Add a `ports` mapping to the `decision-maker` service in `docker-compose.yml` and remove the `dm-caddy` service:

```yaml
decision-maker:
  ports:
    - "8000:8000"
```

Then point your reverse proxy at `localhost:8000`.

---

## Poll markdown format

Polls are defined as plain text markdown files submitted to the API. All fields are required unless noted.

```
Question: The decision to be made
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 day
Results delivery: email
Voting delivery: email
Options:
- Option A
- Option B
- Option C
```

### Fields

**`Question`**
The topic participants are voting on. Single line, max 500 characters.

**`Participants`**
A list of email addresses, one per line prefixed with `- `. Each participant receives a personal one-time magic link to vote. Min 1, max 100. Duplicate addresses are rejected.

**`Closes in`**
How long the poll stays open after approval. Must be one of:

| Value | Duration |
|---|---|
| `1 hour` | 1 hour |
| `1 day` | 24 hours |
| `1 week` | 7 days |
| `2 weeks` | 14 days |
| `3 weeks` | 21 days |

The poll also closes automatically if all participants vote before the timer expires.

**`Results delivery`**
How the results markdown is delivered when the poll closes. Options:

| Value | Behavior |
|---|---|
| `email` | Results sent to the pollster as a markdown email attachment |
| `git` | Results committed to the configured git repo (requires `GIT_*` env vars) |

**`Voting delivery`**
How participants are notified to vote. Options:

| Value | Behavior |
|---|---|
| `email` | Magic vote link sent to each participant by email |

**`Options`**
The choices participants vote on. One per line prefixed with `- `. Min 2, max 10. Each option can be up to 1024 characters.

---

## Example 1: Browser voting flow

This flow uses the API to create and approve a poll, then lets participants vote in their browser.

**Step 1 — Sign up for an API key**

Go to `https://your-instance/` and enter your email. You'll receive a magic link. Click it to get your API key. Store it securely — it expires in 90 days.

**Step 2 — Create a poll markdown file**

```
Question: Should we migrate the auth service to OAuth2?
Participants:
- alice@example.com
- bob@example.com
- carol@example.com
Closes in: 1 day
Results delivery: email
Voting delivery: email
Options:
- Yes, migrate now
- Yes, but after the Q3 release
- No, keep current auth
```

**Step 3 — Submit the poll**

```bash
curl -X POST https://your-instance/api/v1/polls \
  -H "Authorization: Bearer dm_your_api_key" \
  -F "file=@poll.md"
```

Response includes a `preview_url`. Open it in your browser to review the poll.

**Step 4 — Approve the poll**

Click the approve button in the browser.

**Step 5 — Voting**

Participants receive an email with their personal magic link. They click it, land on the voting page, pick an option, and submit. Each link is one-time use.

**Step 6 — Results**

When the poll closes (timer or all votes in), results are emailed to the pollster and participants as a markdown attachment.

---

## Example 2: Full curl flow (API only)

This flow does everything via curl — useful for CI/CD pipelines. Uses `ENABLE_DEBUG_MODE=true` to get vote links back in the API response instead of sending emails.

**Step 1 — Sign up**

```bash
curl -X POST https://your-instance/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "bot@example.com"}'
```

Check your email for the magic link. The link will take you to a page that shows your API key.

**Step 2 — Create a poll (from inline content)**

Save your poll markdown to a file, then submit it:

```bash
cat > poll.md << 'EOF'
Question: Deploy v2.3.1 to production?
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 hour
Results delivery: email
Voting delivery: email
Options:
- Approve
- Reject
- Needs more testing
EOF

curl -X POST https://your-instance/api/v1/polls \
  -H "Authorization: Bearer dm_your_api_key" \
  -F "file=@poll.md" \
  -F "debug=true"
```

Note the `poll_id` from the response.

**Step 3 — Approve the poll**

```bash
curl -X POST https://your-instance/api/v1/polls/{poll_id}/approve \
  -H "Authorization: Bearer dm_your_api_key"
```

Because `debug=true` was set at creation time, the response includes vote URLs for each participant instead of sending emails:

```json
{
  "poll_id": "abc123",
  "status": "open",
  "closes_at": "2024-01-15T14:00:00Z",
  "debug_participant_links": {
    "alice@example.com": "https://your-instance/polls/vote/TOKEN_A",
    "bob@example.com": "https://your-instance/polls/vote/TOKEN_B"
  }
}
```

**Step 4 — View the poll (as a participant)**

```bash
curl https://your-instance/api/v1/vote/TOKEN_A
```

**Step 5 — Submit a vote**

```bash
curl -X POST https://your-instance/api/v1/vote/TOKEN_A \
  -H "Content-Type: application/json" \
  -d '{"option": "Approve", "comment": "Staging looked good"}'
```

```bash
curl -X POST https://your-instance/api/v1/vote/TOKEN_B \
  -H "Content-Type: application/json" \
  -d '{"option": "Approve"}'
```
**Step 6 — Results**

Once all participants have voted the poll closes automatically and results are delivered.

## Other pollster API calls

**Rotate your API key**

```bash
curl -X POST https://your-instance/api/v1/auth/rotate \
  -H "Authorization: Bearer dm_your_api_key"
```

**Force-close a poll**

```bash
curl -X POST https://your-instance/api/v1/polls/{poll_id}/close \
  -H "Authorization: Bearer dm_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{"comment": "Cancelling due to incident"}'
```

---

## API reference

Interactive API docs are available at `/docs` (Swagger UI) or `/redoc`.
