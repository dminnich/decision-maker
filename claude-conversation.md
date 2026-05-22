
I work at a company that values open source, privacy and soverigntry.  i want to develop an application that will help people make decisions.  The application will be an exploding time based polling system.

It will need a backend and I prefer pythons FastAPI
It will need a webui but only for recording votes.

Functionally it will work in the following way:
1. A general markdown template is created.  Sections
Question:  The topic the pollster wants people to vote on
Pollster: Who initiated the voting process
Participants: the email addresses of people who will vote on the topic
Closes in: 1 hour | 1 day | 1 week | 2 weeks | 3 weeks
Options: A list of choices to vote on

2. the user submits a filled in template via an API call using an API key for auth.  the data is stored in a database with a "opened at" timestamp for when it was submitteed. The pollster gets back a magic URL in the API response where they can go and view what the poll looks like.  If they click approve after reviewing the polls appearnce or if an API option is passed to skip human review then

3. the participants recive an email with the subject "Your vote is needed to help decide: <Question>"  the body will contain a magic link that they can use to get to the site where they can cast their vote initially or edit their vote before the polling closes.  if they try to use the magic link after the "closes at" time they should get a message saying the polling has closed.

4.  when a voting magic link is clicked the site should show all the details from the markdown in a pretty format.  They should be able to choose one option and they should get a free form text field to record any comments they may have.  And then there should be a submit button.

5. When the poll closes based on the time window chosen or if all partifcpants have voted on it, the application should create a markdown file that explains the results.  It should show: question, pollster, opened at, closed at, winning option, a table that shows how many votes each options got sorted by vote count in descending order, a table of the participants that shows which ones voted and which ones didn't what they voted for and the comment they left.

6. this markdown file should be sent to the pollster and to all the participants

When somebody goes to the main website and not a magic link they should see a page that explains how the application works.  A link to the sample markdown template and an example API call should be given.   Also signup instructions should be given.

Also there should be a signup option.  When clicked on the user will enter their email address.  The application will then email them a magic link.  When they click the magic link they will see an API key.  they will need to use this API key to submit polls.  On the signup screen or modal there should also be a "Forgot/Rotate my API key".  This does the same thing as the signup process, they get a magic link and when clicked on a new API key is given to them and the old one is invalidated.

there should be an API option, mainly for debugging, that allows pollster to get an array of participant = their magic link back in an API response.  when that option is passed the application should not attempt to send any emails.

there should be an API option that allows somebody with a valid API key to rotate their API key.

this needs to run in a docker container and support https natively.  it also needs to support multiple databases.  mainly sqlite and postgres.  any options that  can be configurable should be via ENV variables in a docker-compose.yml and secret data should be able to be stored in .env files.  Meaning things like database URL, database pasword, SMTP URL, SMTP password, etc.

it needs to support rich and flexible logging standards.  it should always censor any senstivie content.  DEBUG should show each method called, its results and how long it took to call.  INFO should show any and all actions by users so I can capture audit level details.  it should be able to stream logs to stdout or to a file i specify.

the application should have a health endpoint that a monitoring system can hit to determine if its functional or not.  the health endpoint should access the health of the API backend as well as the health of the database.

note that i do NOT want the web page to allow people to create polls, see polls they need to vote on or see past polls they voted on and their results.  the ultimate intent is for this application to be used in gitops flows.  meaning somebody commits a poll template to a repo and a ci/cd flow runs to submit it to the app.  then particpants get emails.  once everybody has voted or the polling window closes the resulting markdown is commited to that same repo and people would recive a link back to the repo to see the results insted of the markdown results in the email.  go ahead and do your best to implement this as well but give me an option in the app settings to either post the results to git or send it to the participants as an attachment.

i'd like you to plan this out with me before we build it.  ask as many clarifying questions as needed.  when i tell you to build it i want you to use specification and test driven development practices.  meaning refer to this information and build your own test cases to ensure the code you write is functional.
Let me check what's already in the working directory and any existing memory before diving into questions.

Bash List project directory contents
IN
ls -la /home/dminnich/git/gitlab.cee/dminnich/decision-maker/

OUT
total 0
drwxr-xr-x. 1 dminnich dminnich   0 May 17 15:29 .
drwxr-xr-x. 1 dminnich dminnich 376 May 17 15:29 ..
Bash Check existing memory files
IN
ls /home/dminnich/.claude/projects/-home-dminnich-git-gitlab-cee-dminnich-decision-maker/memory/ 2>/dev/null || echo "No memory files yet"

OUT
(Bash completed with no output)
Clean slate. Let me save some context about you and this project, then get into the clarifying questions.

Write user_profile.md
15 lines
---
name: user-profile
description: User works at an open-source/privacy/sovereignty-focused company, prefers Python FastAPI, values gitops workflows
metadata:
  type: user
---

- Values open source, privacy, and sovereignty
- Prefers Python with FastAPI for backends
- Works with GitLab (gitlab.cee domain suggests internal/enterprise GitLab)
- Thinks in gitops patterns — CI/CD-driven workflows over manual UI interactions
- Wants spec-driven and test-driven development practices
- Prefers Docker-based deployments with docker-compose
- Wants configurable systems via environment variables
Write project_decision_maker.md
22 lines
---
name: project-decision-maker
description: Exploding time-based polling system — polls submitted via API, votes cast via web UI with magic links, results delivered as markdown
metadata:
  type: project
---

Decision Maker is a time-boxed polling application designed for gitops integration.

**Why:** Enable structured decision-making where polls are committed as markdown templates to git repos, submitted via CI/CD, and results are committed back as markdown.

**How to apply:** The web UI is intentionally minimal — vote casting only, no poll creation or history browsing. The primary interface is the API. All poll lifecycle management (create, approve, close, report) happens server-side or via API. Results can be posted to git or emailed as attachments, configurable per deployment.

Key architectural decisions:
- FastAPI backend, minimal web UI (voting + landing page + signup only)
- Magic link auth for voters and pollsters (no passwords)
- API key auth for poll submission
- Multi-database support (SQLite + PostgreSQL)
- Docker-native with HTTPS support
- Rich structured logging with sensitive data censoring
- GitOps integration for results delivery
Write MEMORY.md
5 lines
# Memory Index

- [User Profile](user_profile.md) — open-source values, Python/FastAPI, gitops-oriented, prefers TDD
- [Decision Maker Project](project_decision_maker.md) — exploding time-based polling system for gitops-driven decision making
Great project concept. I have a solid understanding of the core vision. Here are my clarifying questions, grouped by area:

Authentication & Security
Magic link expiry — How long should magic links stay valid? Separate durations for voter links (tied to poll close time?) vs. signup/API-key links (e.g., 24 hours)?

API key format — Any preference? I'm thinking URL-safe base64 tokens prefixed with dm_ so they're easy to identify and grep for in logs (where they'd be censored). Something like dm_a1b2c3d4....

Rate limiting — Should we rate-limit the signup/forgot-key flow to prevent email abuse? If so, what threshold feels right (e.g., 3 requests per email per hour)?

Poll approval magic link — When the pollster gets the preview URL, should that link also expire, or is it valid until they approve/reject or the poll's close time passes?

Email & Delivery
Email sender identity — Any preference for the "From" name/address format? e.g., Decision Maker <noreply@yourdomain.com>? Should this be configurable via ENV?

Email format — Plain text, HTML, or both (multipart)? The markdown results could render nicely as HTML, but plain text is more sovereignty-friendly (no tracking pixels, etc.).

Results delivery to git — Which git forges should we support? I see you're on GitLab. Should I target the GitLab API specifically, or also GitHub/Gitea? And what's the commit mechanism — should the app commit directly to a branch, or create an MR/PR with the results?

Poll Mechanics
Single choice only? — You mentioned "choose one option." Should we design the schema to support multi-select or ranked choice in the future, or keep it strictly single-choice for now?

Anonymous voting? — The results markdown shows who voted for what. Is there a use case for anonymous polls where only aggregates are shown? Or is full transparency the intent?

Poll editing — Once a poll is approved and emails are sent, can the pollster modify it (add options, extend the deadline, add participants)? Or is it immutable once live?

Minimum options — Should we enforce a minimum of 2 options? What about a maximum?

Duplicate participants — If the same email appears twice in the participant list, should we deduplicate silently or return an error?

Closing & Results
Early close — Should the pollster be able to force-close a poll before the time window expires (via API)?

Tie-breaking — If two options tie for the most votes, how should we report the winner? Options: "Tie" label, earliest-voted option wins, pollster decides, etc.

Close-time precision — "Closes in: 1 hour" — is this from the moment the poll is submitted or from when it's approved (emails sent)?

Infrastructure & Deployment
HTTPS natively — Do you want the FastAPI app to terminate TLS itself (with cert/key paths as ENV vars), or would you prefer a reverse proxy pattern (e.g., Caddy/Traefik in docker-compose) that handles TLS and proxies to the app? The reverse proxy approach is more standard and handles cert renewal automatically.

Database migrations — Alembic for schema migrations? This matters for the multi-database support story.

Background tasks — Poll closing and email sending need to happen asynchronously. Preferences between: (a) FastAPI background tasks + an in-process scheduler, (b) Celery + Redis/RabbitMQ, or (c) a simpler approach like APScheduler? Given the sovereignty angle, I'd lean toward (a) or (c) to minimize external dependencies.

Containerized SMTP — Should docker-compose include an optional dev SMTP server (like Mailpit) for local testing?

Web UI
Frontend framework — For the minimal voting UI, I'm thinking server-side rendered Jinja2 templates with minimal CSS (no JS framework). This keeps it simple, fast, and dependency-light. Any objection, or do you want something like HTMX for a slightly more interactive feel?

Branding — Any specific look/feel, or should I go with clean, minimal, accessible defaults? Dark mode support?

Take these in whatever order you like — answer the ones you have opinions on, and I'll use reasonable defaults for anything you want to skip.

/init
Bash List all files in the project
IN
find /home/dminnich/git/gitlab.cee/dminnich/decision-maker -maxdepth 3 -type f 2>/dev/null | head -50

OUT
(Bash completed with no output)
The repository is completely empty — no code, no README, no config files yet. Since we're in the planning phase and haven't built anything, I'll create a CLAUDE.md that captures the architectural decisions and project intent from our conversation so far. This will serve as the foundation that gets updated once we start building.

Write CLAUDE.md
30 lines
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Decision Maker is an exploding time-based polling system. Polls are submitted via API (designed for gitops/CI-CD workflows), participants vote through a minimal web UI using magic links, and results are delivered as markdown — either committed back to a git repo or emailed as attachments.

The web UI is intentionally minimal: voting, signup, and a landing page only. No poll creation, history, or dashboards in the UI.

## Architecture

- **Backend:** Python with FastAPI
- **Frontend:** Server-side rendered (Jinja2 templates), minimal JS
- **Database:** Multi-database support — SQLite (dev/small deployments) and PostgreSQL (production). Uses SQLAlchemy with Alembic migrations.
- **Auth:** API keys for poll submission (prefixed `dm_`), magic links for voting and signup (no passwords)
- **Deployment:** Docker container with docker-compose, HTTPS support, all configuration via environment variables, secrets via `.env` files

## Development Practices

This project uses specification-driven and test-driven development. Tests are written before or alongside implementation, derived from the functional specification in the planning conversations.

## Key Design Constraints

- No passwords anywhere — all user-facing auth is magic-link based
- Sensitive data (API keys, email addresses, magic link tokens) must be censored in all log output
- The web UI must NOT allow poll creation, poll listing, or viewing past results
- Results delivery is configurable: git commit (GitLab API) or email attachment
- All configurable options use ENV variables; secrets go in `.env` files
Created CLAUDE.md with the project overview, architecture, and key design constraints from our planning conversation. It's intentionally lean since there's no code yet — it'll get fleshed out with build commands, test instructions, and structural details once we start implementing.

Now, back to the planning — I had 21 questions queued up. What are your thoughts on those?

ive changed my mind on how some of the app should work.

the polllster should be able to start a poll by submitting a markdown file to the API or by submitting an https link to one.  once submitted the app should return a preview magic link.  this link should be good for 24 hours.  when it is clicked on the pollster should see what the poll would look like.  they should not be given any options to edit the text of the poll and should be told that once the poll is posted no further edits can be made.   they should then be presented with next steps.  One next step posting the poll.  there should be a button that does this and also an explination of how to do this via the API.  doing it via the api would be basically calling the magic url with some option.  the other next step if they don't like what they see is instructions to edit their markdown and make an API call like they originally did to create this draft.  You can tell them they don't need to worry about cleaning up the draft because it will self-destruct in 24 hours.

we can remove the option to have a poll immiedately posted.  instead a bot calling the API can post the draft and then immideatly make another call to approve the preview even if it doesn't actually preview it.

when a poll has closed the application will either send the results markdown file as an attachment to the particpants and the pollster via email.  or it will post it to an application specific git repo and send the pollster and participants a link to the results.

the applicaiton should implement cleanup procedures.  any draft polls that aren't posted in 24 hours should be purged.  once the poll results are sent out those polls should also be purged.  the database should only contain polls that haven't closed due to their close date or full participation and any draft polls that haven't been posted for up to 24 hours.  make a scheudled task to ensure this cleanup happens.

for the particpants i no longer want to let them edit their responses.  their magic link is good for whichever is shorter: the duration of the poll if they take no action or them clicking submit when they vote.  if they use a magic link after they vote they should be told thanks for your previous vote the results will be emailed to you when the poll closes.

for the signup and API token reset flows the magic link should be good for 24 hours.

URL safe token formats like dm_ sound good to me.

lets implement the simple email abuse rate limiting you suggest.  i'm not terribly concerned about this security measure as it will be hosted on a LAN so make any implementation simple.

Email sender identity:  this needs to be configurable via ENV.   lets start with Decision Maker  Tool <noreply@example.com>

Email format: HTML

Results delivery to git :  lets start with gitlab and gitea support.  i want it to commit directly to a branch.  to attempt to ensure there are no conflicts each resutls file should be named something like date_question_pollster.md  Date should be UTC like  2026-05-17T23:20:51Z.   special chars and spaces and such should be dropped where it makes sense to do so to make the filenames more manageable.

Single choice only:  lets keep it single choice for now

Anonymous voting:  full transparency is the intent. no anon voting and who voted for what and the comments they left are displayed for all to see

Poll editing: the poll is immutable once live.

Minimum options: 2 options minimum.  10 options max.

Duplicate participants: return an error

Early close: yes.  a pollster can force close the poll before it ends.  if they do this they must also supply a comment as to why they are doing it.  the results markdown file should clearly state pollster closed the poll before its end date and before full participation and then it should show their comment on why they did it.

Tie-breaking:  label the "winners" as a tie.  state that the pollster will start outside discussions to determine the next steps.

Close-time precision:  this is based on once the draft poll is accepted to go live and emails are sent to the participants to vote.

HTTPS natively : lets put Caddy in the docker-compose to support https via a reverse proxy

Frontend framework: jinja2 sounds fine.  this can be stupid simple for just accepting a draft poll or voting on a poll

Branding: keep it clean and minimal.  dark/light mode toggle would be cool.

lets continue to discuss:
Database migrations  - i don't know anything about alembic.  tell me about it and pros/cons of different approaches.
Background tasks - i think i like (a) because it sounds self-contained.  but tell me more about (c) and the pros/cons and the architecture of (a) vs (c)
Great, lots of solid decisions. Let me update the project memory and then dive into your two open questions.

Write project_decision_maker.md
69 lines
---
name: project-decision-maker
description: Exploding time-based polling system — polls submitted via API, votes cast via web UI with magic links, results delivered as markdown
metadata:
  type: project
---

Decision Maker is a time-boxed polling application designed for gitops integration.

**Why:** Enable structured decision-making where polls are committed as markdown templates to git repos, submitted via CI/CD, and results are committed back as markdown.

**How to apply:** The web UI is intentionally minimal — vote casting only, no poll creation or history browsing. The primary interface is the API.

## Refined Design Decisions (2026-05-17)

### Poll Lifecycle
- Poll created by submitting markdown file or HTTPS link to one via API
- API returns a preview magic link (valid 24h) — pollster reviews how it looks
- Preview page is read-only; no editing. Shows "next steps": post the poll (button or API), or edit markdown and resubmit
- No skip-preview option in UI, but bots can auto-approve by calling the preview magic URL with an approval flag
- Once approved: emails sent, close timer starts from approval moment
- Poll is immutable once live
- 2-10 options enforced, single choice only
- Duplicate participant emails return an error
- Full transparency — no anonymous voting

### Participant Voting
- Magic link is one-time use: valid until they submit OR poll closes (whichever first)
- After voting, revisiting link shows "thanks, results will be emailed when poll closes"
- No vote editing

### Poll Closing
- Closes when time expires OR all participants vote (whichever first)
- Pollster can force-close via API with a required comment explaining why
- Ties labeled as "Tie" with note that pollster will facilitate outside discussion
- Results markdown shows: early close reason if applicable, vote tallies, per-participant votes/comments

### Results Delivery (configurable)
- Option A: Email results markdown as attachment to pollster + all participants
- Option B: Commit to git repo (GitLab or Gitea API), send link to everyone
- Git filename format: `{UTC-datetime}_{question}_{pollster}.md` with special chars/spaces sanitized

### Cleanup
- Draft polls purged after 24 hours if not approved
- Completed polls purged after results are delivered
- Database should only contain: active polls + unexpired drafts
- Scheduled cleanup task enforces this

### Auth & Security
- API keys prefixed `dm_`, URL-safe tokens
- Signup/API-key-reset magic links valid 24 hours
- Simple email rate limiting (3 req/email/hour) — LAN deployment, keep it simple
- Poll preview magic links valid 24 hours
- Voter magic links valid until vote submitted or poll closes

### Email
- Sender configurable via ENV, default: `Decision Maker Tool <noreply@example.com>`
- HTML format
- Subject for votes: "Your vote is needed to help decide: {Question}"

### Infrastructure
- Caddy reverse proxy in docker-compose for HTTPS
- Jinja2 SSR, clean/minimal UI with dark/light mode toggle
- Multi-DB: SQLite + PostgreSQL via SQLAlchemy
- All config via ENV vars, secrets via .env files

### Related memories
- [[user-profile]]
Now for your two open questions.

Alembic — What It Is and Why It Matters
Alembic is the database migration tool built specifically for SQLAlchemy. Think of it like version control for your database schema.

The problem it solves: You deploy v1 of Decision Maker with a polls table. Later you add a force_close_comment column. Without migrations, you'd have to manually ALTER TABLE on every deployment, or blow away the database and recreate it. Alembic tracks these schema changes as numbered migration scripts that can be applied (upgrade) or rolled back (downgrade) in order.

How it works in practice:

You define your SQLAlchemy models (Python classes that map to tables)
Alembic compares your models to the current database state and generates a migration script (a Python file describing the diff)
On deployment, alembic upgrade head applies any pending migrations
Migrations live in your repo under alembic/versions/ — they're just Python files
For Decision Maker specifically, here's what a migration cycle looks like:


# You add a new column to a model
# Then run:
alembic revision --autogenerate -m "add force_close_comment to polls"
# Alembic generates a migration file
# On next deploy:
alembic upgrade head
# The column is added without data loss
Alternatives and trade-offs
Approach	Pros	Cons
Alembic	Industry standard for SQLAlchemy, autogenerate from models, rollback support, works with both SQLite and Postgres	Another dependency, learning curve, migration files accumulate over time
Manual SQL scripts	Full control, no dependencies	Error-prone, no rollback, you maintain two versions per DB engine
SQLAlchemy create_all()	Zero setup — creates tables if they don't exist	Cannot modify existing tables, ever. Fine for prototyping, catastrophic for production. If you add a column to a model, existing databases don't get it.
No migrations (destroy & recreate)	Simplest possible	Loses all data on schema change. Completely unacceptable for a system where polls are in flight.
My recommendation: Alembic. Since we're using SQLAlchemy already, it's the natural fit and the only option that handles the "I deployed v1, polls are in flight, and I need to ship a schema change" scenario safely. The learning curve is minimal — you'll interact with two commands: alembic revision --autogenerate and alembic upgrade head. I'd wire the upgrade into the Docker entrypoint so migrations auto-apply on container start.

Background Tasks — (a) vs (c)
Both approaches are self-contained (no external broker like Redis/RabbitMQ). Here's the detailed comparison:

(a) FastAPI BackgroundTasks + In-Process Scheduler
Architecture:


┌─────────────────────────────────────┐
│         FastAPI Process             │
│                                     │
│  ┌─────────┐  ┌──────────────────┐  │
│  │  API     │  │  asyncio loop    │  │
│  │  Routes  │  │                  │  │
│  │         ─┼──▶ send_emails()   │  │
│  │          │  │ check_closures() │  │
│  │          │  │ purge_drafts()   │  │
│  └─────────┘  └──────────────────┘  │
└─────────────────────────────────────┘
After a poll is approved, FastAPI's BackgroundTasks kicks off email sending in the same process
For scheduled work (poll closure checks, draft cleanup), you use asyncio.create_task() with a simple loop that wakes up periodically — essentially a while True: await asyncio.sleep(60) pattern baked into FastAPI's startup event
Everything runs in one process, one event loop
Pros:

Zero dependencies beyond FastAPI itself
Trivially simple to implement and debug
Single process = single container = simple deployment
Async email sending doesn't block API responses
Cons:

If the process crashes, scheduled tasks stop — no retry unless you restart the container (Docker's restart: always handles this)
All tasks share the event loop — a blocking operation (like a slow SMTP server) can degrade API response times if not handled carefully (solvable with asyncio.to_thread() for blocking I/O)
No task persistence — if the app restarts mid-email-send, that batch is lost (solvable by tracking "emails_sent" state in the DB)
(c) APScheduler
Architecture:


┌─────────────────────────────────────┐
│         FastAPI Process             │
│                                     │
│  ┌─────────┐  ┌──────────────────┐  │
│  │  API     │  │  APScheduler     │  │
│  │  Routes  │  │  ┌────────────┐  │  │
│  │         ─┼──▶  │ Job Store  │  │  │
│  │          │  │  │ (DB-backed)│  │  │
│  │          │  │  └────────────┘  │  │
│  │          │  │  poll_closer     │  │
│  │          │  │  draft_purger    │  │
│  │          │  │  email_sender    │  │
│  └─────────┘  └──────────────────┘  │
└─────────────────────────────────────┘
APScheduler is a mature Python scheduling library. Think of it as cron-in-a-library.
It can store scheduled jobs in the database itself (SQLAlchemy job store), so if the process restarts, pending jobs survive.
Supports cron-like schedules, interval triggers, and one-shot date triggers.
Pros:

Job persistence across restarts (DB-backed job store)
Built-in missed-job handling — if the app was down when a poll should have closed, it catches up on restart
Clean API for scheduling: scheduler.add_job(close_poll, trigger='date', run_date=poll.closes_at, args=[poll_id])
Handles concurrency, coalescing (don't run the same job twice), and max instances
Cons:

One more dependency (apscheduler)
Slightly more complex setup and configuration
APScheduler v4 (current) is a significant rewrite from v3 — documentation is still catching up
The DB job store adds tables to your database
My Assessment for Decision Maker
Both work well for this use case. The workload is modest — you're checking for poll closures, purging old drafts, and sending emails. This isn't a high-throughput job queue.

If you value simplicity and zero extra dependencies: Go with (a). We track task state in the DB (e.g., emails_sent_at on a poll), and the periodic loop picks up anything that needs action. If the process restarts, the loop resumes and the DB tells it what still needs doing. Docker restart: always handles crash recovery.

If you value the "schedule a job for an exact future time" pattern: Go with (c). Instead of a loop that checks "are any polls past their close time?", you schedule close_poll(poll_id) to fire at exactly closes_at. This is more precise and arguably more elegant, at the cost of one dependency and DB job tables.

For a LAN-deployed, sovereignty-focused tool, I'd lean toward (a) — fewer moving parts, the workload doesn't justify a scheduler framework, and we can make it robust by using the DB as the source of truth for what needs doing. The periodic check loop is simple enough to be obviously correct.

What's your call on these two? And do any of my other answers/assumptions need adjusting before we move to the build phase?

project_decision_maker.md
lets move forward with Alembic  and Background Tasks
Good choices. Alembic for migrations, FastAPI background tasks + async loop for scheduled work. Let me update the project memory and CLAUDE.md.

Edit project_decision_maker.md
Added 3 lines
Edit CLAUDE.md
Added 1 line
All design decisions are locked in. Here's a summary of where we stand before I build the implementation plan:

Decided:

Alembic for migrations, auto-upgrade on start
FastAPI background tasks + async loop (approach a), no external dependencies
Poll creation via markdown file upload or HTTPS link to one
Two-step flow: draft (preview) then approve (post)
Voter magic links are one-time use, no vote editing
2-10 options, single choice, full transparency
Early close with required comment, ties labeled as tie
Results via email attachment or git commit (GitLab/Gitea)
Cleanup: purge 24h-old drafts + completed polls after results delivery
Caddy for HTTPS, Jinja2 SSR, dark/light mode toggle
Simple email rate limiting, HTML emails
API keys prefixed dm_
No remaining open questions on my side.

Ready for me to enter plan mode and lay out the full implementation plan? I'll break it into phases — data models, API endpoints, background tasks, web UI, email, git integration, Docker/deployment — with test cases for each. Then you can review and tell me to build.

yes. lets enter plan mode and proceed
EnterPlanMode
OUT
Entered plan mode. You should now focus on exploring the codebase and designing an implementation approach.

In plan mode, you should:
1. Thoroughly explore the codebase to understand existing patterns
2. Identify similar features and architectural approaches
3. Consider multiple approaches and their trade-offs
4. Use AskUserQuestion if you need to clarify the approach
5. Design a concrete implementation strategy
6. When ready, use ExitPlanMode to present your plan for approval

Remember: DO NOT write or edit any files yet. This is a read-only exploration and planning phase.
No existing code to explore — this is greenfield. Let me go straight to designing the full implementation plan.

Agent:Design full implementation plan
IN
Design a detailed implementation plan for "Decision Maker" — a greenfield exploding time-based polling system. The project directory is completely empty at `/home/dminnich/git/gitlab.cee/dminnich/decision-maker/`. There is only a CLAUDE.md file.

## Full Requirements

### Core Concept
A time-boxed polling application designed for gitops integration. Polls are submitted via API as markdown templates, participants vote through a minimal web UI using magic links, and results are delivered as markdown — either committed to a git repo or emailed as attachments.

### Tech Stack
- **Backend:** Python FastAPI
- **Frontend:** Jinja2 server-side rendered templates, minimal JS, dark/light mode toggle
- **Database:** SQLAlchemy ORM, multi-DB support (SQLite for dev, PostgreSQL for prod)
- **Migrations:** Alembic (auto-applied on container start via Docker entrypoint)
- **Background Tasks:** FastAPI in-process async loop + BackgroundTasks (no external broker like Celery/Redis). DB is source of truth for pending work. Docker `restart: always` handles crash recovery.
- **HTTPS:** Caddy reverse proxy in docker-compose
- **Config:** All options via ENV vars, secrets via `.env` files

### Poll Lifecycle
1. **Draft Creation:** Pollster submits a markdown file (upload) or HTTPS link to one via API, authenticated with API key (`dm_` prefixed). App parses the markdown, validates it, stores it as a draft poll with "opened_at" timestamp.
2. **Preview:** API returns a preview magic link (valid 24 hours). Pollster clicks it, sees read-only preview of how poll will look. Page shows "next steps": a button to post the poll (or API instructions to approve via calling the magic URL with an option), or instructions to edit markdown and resubmit. No editing on the preview page. Note: drafts self-destruct after 24 hours.
3. **Approval/Posting:** Pollster approves (via button or API call). Close timer starts from this moment. Emails sent to all participants with their individual magic voting links.
4. **Voting:** Participant clicks magic link, sees poll details in a pretty format, chooses one option, optionally leaves a comment, clicks submit. Magic link is one-time use: valid until they submit OR poll closes (whichever first). After voting, revisiting link shows "thanks, results will be emailed when poll closes." No vote editing.
5. **Closing:** Poll closes when time expires OR all participants have voted (whichever first). Pollster can force-close via API with a required comment explaining why.
6. **Results:** App generates a results markdown file. Delivery is configurable: (a) email as attachment to pollster + all participants, or (b) commit to git repo (GitLab or Gitea API) and email everyone a link.
7. **Cleanup:** Scheduled task purges draft polls older than 24 hours and completed polls after results are delivered. DB should only contain active polls + unexpired drafts.

### Markdown Template Format
```markdown
Question: The topic the pollster wants people to vote on
Pollster: Who initiated the voting process
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 hour | 1 day | 1 week | 2 weeks | 3 weeks
Options:
- Option A
- Option B
- Option C
```

### Results Markdown Format
Should include:
- Question, Pollster, Opened at, Closed at
- If early-closed: clear statement that pollster closed early + their comment
- Winning option (or "Tie" with note that pollster will facilitate outside discussion)
- Table of options sorted by vote count descending
- Table of participants: who voted, who didn't, what they voted for, their comments

### Auth System
- **API keys:** URL-safe tokens prefixed `dm_` for poll submission. Stored hashed in DB.
- **Signup flow:** User enters email on landing page → app emails magic link (valid 24h) → clicking link shows their API key.
- **API key rotation:** Via signup page "Forgot/Rotate" button (same flow as signup, old key invalidated) OR via API endpoint with valid current API key.
- **Voter magic links:** URL-safe tokens, one-time use (valid until vote or poll close).
- **Preview magic links:** URL-safe tokens, valid 24 hours.
- **Email rate limiting:** Simple, 3 requests per email per hour (LAN deployment, keep implementation simple).

### API Endpoints Needed
1. `POST /api/v1/polls` — Submit poll markdown (file upload or URL). Requires API key. Returns preview magic link. Optional `debug` flag to return participant magic links in response instead of sending emails (no emails sent).
2. `POST /api/v1/polls/{poll_id}/approve` — Approve a draft poll via API (alternative to clicking button on preview page). Uses magic token auth.
3. `POST /api/v1/polls/{poll_id}/close` — Force-close a poll. Requires API key + comment.
4. `POST /api/v1/auth/signup` — Request signup email. Takes email address.
5. `POST /api/v1/auth/rotate` — Rotate API key. Requires current valid API key.
6. `GET /api/v1/health` — Health check. Tests API + database connectivity.
7. Debug option on poll creation: returns array of participant→magic_link mappings, skips email sending.

### Web Pages (Jinja2 SSR)
1. **Landing page** (`/`) — Explains how the app works, sample markdown template, example API call, signup instructions.
2. **Signup page/modal** — Enter email, or "Forgot/Rotate API Key" flow.
3. **API key reveal page** (`/auth/verify/{token}`) — Shows API key after clicking signup magic link.
4. **Poll preview page** (`/polls/preview/{token}`) — Read-only poll preview for pollster. Shows next steps (approve button + API instructions, or edit & resubmit instructions).
5. **Voting page** (`/polls/vote/{token}`) — Poll details + single-choice vote + comment field + submit button.
6. **Already voted page** — "Thanks for your previous vote" message.
7. **Poll closed page** — "Polling has closed" message.

### Email Configuration
- Sender: configurable via ENV, default `Decision Maker Tool <noreply@example.com>`
- Format: HTML
- Vote request subject: "Your vote is needed to help decide: {Question}"
- SMTP settings via ENV: host, port, username, password, TLS settings

### Git Integration for Results
- Support GitLab and Gitea APIs
- Commit results markdown directly to a configured branch
- Filename format: `{UTC-datetime}_{question}_{pollster}.md` with special chars/spaces sanitized
- Git settings via ENV: forge type, API URL, token, repo, branch, results directory

### Logging
- Rich, flexible, structured logging
- Always censor sensitive data (API keys, emails, magic tokens)
- DEBUG: each method called, its results, how long it took
- INFO: all user actions (audit-level)
- Output: stdout or configurable file path
- Format should be structured (JSON logging recommended)

### Docker/Deployment
- Dockerfile for the FastAPI app
- docker-compose.yml with: app service, Caddy service (reverse proxy/HTTPS), optional PostgreSQL service
- Caddy handles TLS termination
- Alembic migrations auto-run on container start (entrypoint script)
- All config via ENV, secrets via .env
- `restart: always` on app service

### Validation Rules
- 2-10 options per poll
- Duplicate participant emails → error
- Valid "Closes in" values: 1 hour, 1 day, 1 week, 2 weeks, 3 weeks
- Email format validation on participants
- Markdown must contain all required fields

### Development Practices
- Specification-driven and test-driven development
- Tests written before/alongside implementation
- Use pytest with async support (pytest-asyncio, httpx for async test client)

---

## Deliverable

Please produce a phased implementation plan with:

1. **Project structure** — full directory layout
2. **Phase breakdown** — ordered phases, each with specific files to create, what they contain, and test cases
3. **Database models** — all tables, columns, relationships
4. **API contracts** — request/response schemas for each endpoint
5. **Background task design** — what the async loop checks, how often, what actions it takes
6. **Configuration** — all ENV variables with defaults
7. **Test strategy** — what to test at each phase, how to run tests

Design for a clean, maintainable codebase. Prefer flat-ish structure over deep nesting. Keep it pragmatic — this is a focused tool, not a framework.
Read CLAUDE.md
Bash Check available Python version and installed packages
IN
python3 --version 2>/dev/null; pip3 show fastapi sqlalchemy alembic 2>/dev/null | grep -E "^(Name|Version):"

OUT
Python 3.14.4
any python modules you plan on using need to be baked into the Dockerfile you are writing to build this app out into a container
Good note — the Dockerfile will install all dependencies from pyproject.toml so everything is baked in. Let me write the full plan now.

Write stateless-hatching-starfish.md
333 lines
# Decision Maker — Implementation Plan

## Context

Building a greenfield exploding time-based polling system designed for gitops workflows. Polls are submitted via API as markdown, participants vote through a minimal web UI with magic links, and results are delivered as markdown (email attachment or git commit). The project directory is empty except for CLAUDE.md.

---

## Project Structure

```
decision-maker/
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── Caddyfile
├── entrypoint.sh
├── .env.example
├── .gitignore
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_initial_schema.py
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory, lifespan, middleware
│   ├── config.py                # Settings via pydantic-settings (ENV vars)
│   ├── database.py              # Engine, sessionmaker, Base, get_db
│   ├── models.py                # All SQLAlchemy ORM models
│   ├── schemas.py               # Pydantic request/response schemas
│   ├── security.py              # Token gen, hashing, API key validation
│   ├── markdown_parser.py       # Parse + validate poll markdown
│   ├── markdown_renderer.py     # Render results markdown
│   ├── email_service.py         # SMTP sending, HTML templates, rate limiting
│   ├── git_service.py           # GitLab/Gitea API for committing results
│   ├── background.py            # Async loop: close polls, cleanup, deliver
│   ├── logging_config.py        # Structured JSON logging with censoring
│   ├── dependencies.py          # FastAPI deps (auth, rate limiting)
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── api.py               # /api/v1/ endpoints
│   │   └── pages.py             # Jinja2 SSR page routes
│   └── templates/
│       ├── base.html
│       ├── landing.html
│       ├── signup.html
│       ├── api_key_reveal.html
│       ├── poll_preview.html
│       ├── vote.html
│       ├── already_voted.html
│       └── poll_closed.html
├── static/
│   ├── style.css
│   └── theme.js
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_markdown_parser.py
    ├── test_markdown_renderer.py
    ├── test_security.py
    ├── test_models.py
    ├── test_api_auth.py
    ├── test_api_polls.py
    ├── test_pages.py
    ├── test_email_service.py
    ├── test_git_service.py
    ├── test_background.py
    └── test_config.py
```

---

## Database Models

### `users`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| email | String(320) UNIQUE | |
| api_key_hash | String(128) | HMAC-SHA256 of `dm_`-prefixed key |
| created_at | DateTime(tz) | |
| updated_at | DateTime(tz) | |

### `polls`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id | FK(users.id) | The pollster |
| question | Text | |
| pollster_name | String(255) | Display name from markdown |
| status | String(20) | draft → open → closed → delivered |
| options | JSON | List of option strings |
| closes_in_seconds | Integer | Duration from approval |
| preview_token_hash | String(128) | |
| preview_token_expires_at | DateTime(tz) | created_at + 24h |
| opened_at | DateTime(tz) | Draft creation time |
| approved_at | DateTime(tz) | Nullable |
| closes_at | DateTime(tz) | approved_at + duration |
| closed_at | DateTime(tz) | Actual close time |
| force_close_comment | Text | Required if force-closed |
| debug_mode | Boolean | If true, no emails sent |
| results_delivered | Boolean | |
| results_delivered_at | DateTime(tz) | |

### `participants`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| poll_id | FK(polls.id, CASCADE) | |
| email | String(320) | |
| vote_token_hash | String(128) | |
| voted_option | String(1024) | Nullable |
| comment | Text | Nullable |
| voted_at | DateTime(tz) | Nullable |
| email_sent | Boolean | Track delivery |

UNIQUE(poll_id, email).

### `magic_tokens`
For signup/rotate flows only (preview tokens live on polls, vote tokens on participants).

| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| token_hash | String(128) UNIQUE | |
| purpose | String(20) | signup or rotate |
| email | String(320) | |
| expires_at | DateTime(tz) | +24h |
| used | Boolean | |

### `email_rate_limits`
Simple append-only log. Query `WHERE email = ? AND sent_at > now() - 1h` with `COUNT >= 3` to enforce.

| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| email | String(320) | |
| sent_at | DateTime(tz) | |

---

## API Contracts

### `POST /api/v1/polls` — Create draft poll
- **Auth:** `Authorization: Bearer dm_<key>`
- **Body:** multipart — `file` (upload) XOR `url` (HTTPS link) + optional `debug` bool
- **201 Response:** `{ poll_id, status: "draft", question, options, participants, closes_in, preview_url, draft_expires_at }`
- **201 + debug=true:** adds `debug_participant_links: { email: vote_url, ... }`

### `POST /api/v1/polls/{poll_id}/approve` — Post the poll
- **Auth:** query param `token` (preview token) OR `Authorization: Bearer dm_<key>`
- **200 Response:** `{ poll_id, status: "open", approved_at, closes_at, participants_notified }`
- **200 + debug:** `participants_notified: 0` + `debug_participant_links`

### `POST /api/v1/polls/{poll_id}/close` — Force close
- **Auth:** `Authorization: Bearer dm_<key>` (must be the pollster)
- **Body:** `{ "comment": "..." }` (required)
- **200 Response:** `{ poll_id, status: "closed", closed_at, force_closed: true, comment }`

### `POST /api/v1/auth/signup` — Request signup email
- **Body:** `{ "email": "..." }`
- **200:** `{ "message": "If this email is valid, a signup link has been sent." }` (generic to prevent enumeration)

### `POST /api/v1/auth/rotate` — Rotate API key via API
- **Auth:** `Authorization: Bearer dm_<key>`
- **200:** `{ "api_key": "dm_newkey", "message": "Previous API key has been invalidated." }`

### `GET /api/v1/health` — Health check
- **200:** `{ "status": "healthy", "database": "connected", "version": "1.0.0" }`

### Web Page Routes (Jinja2)
| Route | Purpose |
|-------|---------|
| `GET /` | Landing page |
| `GET /auth/signup` | Signup form |
| `POST /auth/signup` | Handle signup form |
| `GET /auth/verify/{token}` | Show API key after magic link click |
| `GET /polls/preview/{token}` | Read-only poll preview |
| `POST /polls/preview/{token}/approve` | Approve via button |
| `GET /polls/vote/{token}` | Voting page |
| `POST /polls/vote/{token}` | Submit vote |

---

## Background Task Design

Single async loop started in FastAPI lifespan, runs every 30 seconds:

1. **close_expired_polls** — `WHERE status='open' AND closes_at <= now()` → set closed
2. **close_fully_voted_polls** — `WHERE status='open'` + all participants have voted → set closed
3. **deliver_results** — `WHERE status='closed' AND results_delivered=False` → generate markdown, deliver (email or git), mark delivered
4. **cleanup_expired_drafts** — `WHERE status='draft' AND preview_token_expires_at <= now()` → DELETE
5. **cleanup_delivered_polls** — `WHERE results_delivered=True` → DELETE
6. **cleanup_rate_limit_records** — `WHERE sent_at < now() - 1h` → DELETE

Each task wrapped in try/except — failures logged, loop continues. DB is source of truth; crash recovery is just restarting the container.

---

## Configuration (ENV Variables)

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./decision_maker.db` | DB connection |
| `BASE_URL` | `http://localhost:8000` | Public URL for magic links |
| `SECRET_KEY` | (required) | HMAC key for token hashing |
| `BACKGROUND_INTERVAL_SECONDS` | `30` | Loop sleep |
| `DRAFT_TTL_HOURS` | `24` | Draft expiry |
| `MAGIC_LINK_TTL_HOURS` | `24` | Signup/rotate link validity |
| `SMTP_HOST` | `localhost` | |
| `SMTP_PORT` | `587` | |
| `SMTP_USERNAME` | `""` | |
| `SMTP_PASSWORD` | `""` | |
| `SMTP_USE_TLS` | `true` | |
| `EMAIL_FROM` | `Decision Maker Tool <noreply@example.com>` | |
| `EMAIL_RATE_LIMIT_COUNT` | `3` | Per email per window |
| `EMAIL_RATE_LIMIT_WINDOW_SECONDS` | `3600` | |
| `RESULTS_DELIVERY_METHOD` | `email` | `email` or `git` |
| `GIT_FORGE_TYPE` | `gitlab` | `gitlab` or `gitea` |
| `GIT_API_URL` | `""` | |
| `GIT_API_TOKEN` | `""` | |
| `GIT_REPO` | `""` | |
| `GIT_BRANCH` | `main` | |
| `GIT_RESULTS_DIR` | `decisions/` | |
| `LOG_LEVEL` | `INFO` | |
| `LOG_OUTPUT` | `stdout` | `stdout` or file path |

---

## Build Phases

### Phase 1: Project Skeleton & Config
- `pyproject.toml` with all deps (fastapi, uvicorn, sqlalchemy, aiosqlite, asyncpg, alembic, pydantic-settings, jinja2, python-multipart, httpx, aiosmtplib, argon2-cffi, structlog; dev: pytest, pytest-asyncio, pytest-cov, freezegun)
- `app/config.py`, `app/logging_config.py`, `app/database.py`, `app/main.py`, `app/__init__.py`
- `.gitignore`, `.env.example`
- `tests/conftest.py`, `tests/test_config.py`

### Phase 2: Database Models & Migrations
- `app/models.py` — all 5 tables
- `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`
- Generate `alembic/versions/001_initial_schema.py`
- `tests/test_models.py`

### Phase 3: Security Utilities
- `app/security.py` — token gen, HMAC-SHA256 hashing, API key creation/validation
- `app/dependencies.py` — `require_api_key` dep, rate limit dep
- `tests/test_security.py`

### Phase 4: Markdown Parser & Renderer
- `app/markdown_parser.py` — parse template, validate (2-10 options, valid emails, no dupes, valid closes_in)
- `app/markdown_renderer.py` — results markdown with tables, tie handling, early close
- `app/schemas.py` — all Pydantic request/response models
- `tests/test_markdown_parser.py`, `tests/test_markdown_renderer.py`

### Phase 5: Auth Endpoints & Pages
- Auth routes in `app/routes/api.py` and `app/routes/pages.py`
- `app/email_service.py` — SMTP sending, rate limiting
- Templates: `base.html`, `landing.html`, `signup.html`, `api_key_reveal.html`
- Static: `style.css`, `theme.js`
- `tests/test_api_auth.py`, `tests/test_pages.py` (auth portion)

### Phase 6: Poll Creation & Preview
- Poll routes in `app/routes/api.py` and `app/routes/pages.py`
- Template: `poll_preview.html`
- Extend email service for vote-request emails
- `tests/test_api_polls.py`

### Phase 7: Voting Flow
- Vote routes in `app/routes/pages.py`
- Templates: `vote.html`, `already_voted.html`, `poll_closed.html`
- `tests/test_pages.py` (voting portion)

### Phase 8: Background Tasks & Results Delivery
- `app/background.py` — full async loop
- `app/git_service.py` — GitLab/Gitea commit API
- Extend email service for results delivery
- `tests/test_background.py`, `tests/test_email_service.py`, `tests/test_git_service.py`

### Phase 9: Docker & Deployment
- `Dockerfile` — python:3.13-slim base, installs all deps from pyproject.toml via `pip install .`, copies app code, uses entrypoint.sh
- `entrypoint.sh` — runs `alembic upgrade head` then `exec "$@"`
- `docker-compose.yml` — app (restart: always), caddy (TLS), postgres (optional)
- `Caddyfile`
- `README.md`

### Phase 10: Integration Tests & Polish
- Full lifecycle test: signup → create → preview → approve → vote → close → results
- Force-close, draft expiry, debug mode, rate limiting, tie, edge cases
- Update CLAUDE.md with build/test/run commands

---

## Dockerfile (All Deps Baked In)

```dockerfile
FROM python:3.13-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml .
RUN pip install --no-cache-dir .
COPY alembic.ini alembic/ ./alembic/
COPY app/ ./app/
COPY static/ ./static/
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

All Python dependencies declared in `pyproject.toml` are installed via `pip install .` during the Docker build — nothing is fetched at runtime. System deps (`gcc`, `libpq-dev`) are installed for asyncpg/argon2 compilation.

---

## Verification

1. **Unit tests:** `pytest -v --cov=app` — target >90% coverage
2. **Local dev:** `pip install -e '.[dev]'` then `uvicorn app.main:app --reload`
3. **Docker:** `docker-compose up --build` — verify health endpoint, create a poll, vote, check results
4. **Full lifecycle:** signup → API key → submit markdown → preview → approve → vote all participants → verify auto-close → verify results email/git commit

---

## Key Design Decisions

- **HMAC-SHA256 for all token hashing** (not argon2) — tokens are high-entropy `secrets.token_urlsafe(32+)`, brute-force infeasible regardless of hash speed. Enables direct DB lookup by computed hash. SECRET_KEY adds defense-in-depth.
- **Single background loop** (not per-task scheduler) — all checks are cheap queries, 30s interval is fine-grained enough, avoids APScheduler dependency.
- **Two route files** (`api.py` + `pages.py`) — right granularity for ~10 routes. Separates JSON API from HTML concerns.
- **DB-based rate limiting** — survives restarts, trivial overhead for LAN deployment.
The plan covers the full architecture across 10 build phases. A few things worth highlighting:

Dockerfile explicitly installs all Python deps from pyproject.toml via pip install . during build — nothing fetched at runtime. System deps (gcc, libpq-dev) are included for compiling asyncpg and argon2-cffi.
Token hashing uses HMAC-SHA256 (keyed with SECRET_KEY) rather than argon2 for all tokens — they're high-entropy random values so brute-force is irrelevant, and this enables direct DB lookups by hash instead of loading-and-comparing.
TDD flow — each phase lists its test files. Tests are written alongside implementation, using in-memory SQLite, mock SMTP, and mock httpx for isolation.
Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Good call — simpler and more reliable. The pollster is already authenticated by API key, so we know exactly who they are from the users table. No need to trust a self-reported name in the markdown.

Changes:

Remove Pollster: field from the markdown template format
Remove pollster_name column from the polls table
Use poll.user.email everywhere we need to identify the pollster (results markdown, emails, etc.)
Markdown parser validates one fewer field
Let me update the plan.

Read stateless-hatching-starfish.md
Edit stateless-hatching-starfish.md
Removed 1 line
Now let me also update the markdown template format references and the key design decisions section to reflect this change.

Edit stateless-hatching-starfish.md
Added 1 line
Updated the plan. The pollster_name column is removed from the polls table, and the markdown template no longer has a Pollster: field. The pollster is identified by the API key they authenticated with — we look up their email from the users table via poll.user_id. This flows through to the results markdown, emails, and git filenames where the pollster's email is used instead of a self-reported name.

The simplified markdown template is now:


Question: The topic to vote on
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 day
Options:
- Option A
- Option B
Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Good question. Let me break down what actually needs compilation and what the alternatives are:

What needs gcc/libpq-dev and why
asyncpg — PostgreSQL async driver. It's a C extension for performance.

Alternative: psycopg[binary] (psycopg3) ships pre-compiled wheels for all major platforms — no compiler needed. It also has async support via psycopg.AsyncConnection. SQLAlchemy supports it as a backend via postgresql+psycopg.
argon2-cffi — We're already using HMAC-SHA256 for token hashing (per our design decision), so we don't actually need argon2 at all. It was in the original dependency list by inertia. We can drop it entirely — hashlib and hmac are in the Python standard library, no compilation needed.

The fix
Replace asyncpg with psycopg[binary] — pre-built wheels, no compiler, still async-capable with SQLAlchemy
Drop argon2-cffi entirely — we're using HMAC-SHA256 from stdlib
The Dockerfile no longer needs gcc or libpq-dev
The simplified Dockerfile becomes:


FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir .
COPY alembic.ini alembic/ ./alembic/
COPY app/ ./app/
COPY static/ ./static/
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
No apt-get at all. Everything installs from pure Python wheels via pip.

Let me update the plan with this change.

Edit stateless-hatching-starfish.md
Removed 1 line
Edit stateless-hatching-starfish.md
Modified
Edit stateless-hatching-starfish.md
Modified
Plan updated. No more compilation step in the Dockerfile — asyncpg replaced with psycopg[binary] (pre-built wheels), argon2-cffi dropped entirely (using stdlib hmac/hashlib for HMAC-SHA256). The container builds from a clean python:3.13-slim with nothing but pip install.

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
asyncpg → psycopg[binary]
No security tradeoff. Both are well-maintained, production-grade PostgreSQL drivers. psycopg3 is actually the "official" PostgreSQL adapter for Python (maintained by the PostgreSQL community). The [binary] extra just means the pre-compiled libpq is bundled in the wheel instead of linking against a system-installed one — the cryptographic behavior (TLS to Postgres, parameterized queries preventing SQL injection) is identical. psycopg3 is widely used in production at scale.

argon2-cffi → HMAC-SHA256 (stdlib)
No tradeoff in our case, but this deserves a longer explanation of why:

Argon2 is designed for password hashing — where the input has low entropy (humans pick predictable passwords) and you need the hash function to be deliberately slow to resist brute-force. It's the right tool when the attacker can make billions of guesses.

Our tokens are generated with secrets.token_urlsafe(32), which produces 256 bits of randomness. To brute-force that, an attacker would need to try ~2^256 possibilities — more than the number of atoms in the observable universe. It doesn't matter whether the hash function takes 1 nanosecond or 1 second per attempt; the search space is astronomically infeasible either way.

HMAC-SHA256 (keyed with our SECRET_KEY) gives us:

Pre-image resistance — can't reverse the hash to get the token
Key binding — even if the DB is fully dumped, hashes are useless without SECRET_KEY
Direct DB lookup — deterministic hash means WHERE hash = ? instead of loading all rows and comparing
If we were hashing user-chosen passwords, we'd absolutely need argon2. But we're hashing machine-generated high-entropy tokens. HMAC-SHA256 is the standard approach for this (it's what GitHub, Stripe, and others use for API key storage).

Bottom line: Both changes are lateral moves in terms of security, not downgrades. Want me to proceed with the plan as-is?

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Great instinct — it is a chicken-and-egg problem, and here's why the separate magic_tokens table is the right call:

Preview tokens on polls: The poll already exists when the preview token is created. The token is a property of that specific poll draft. 1:1 relationship, clean fit.

Vote tokens on participants: The participant row already exists when the vote token is created. The token is a property of that participant's invitation. 1:1 relationship, clean fit.

Signup tokens on users: The user doesn't exist yet when the signup token is created. The whole point of the signup flow is:

Someone provides an email (no user row exists)
We generate a magic token and email it to them
They click the link
Now we create the user row and their API key
We can't store the signup token on a users row because there's no row to store it on. We'd have to either:

Create a "pending" user row (adds a status field, partial/invalid state in the users table, complicates queries)
Use the separate magic_tokens table (clean, purpose-built, no pollution of the users table)
The rotate flow has the same issue — when someone says "I forgot my API key," we email them a magic link before we know their new key. We could technically store the rotate token on the existing user row (they do exist at that point), but then the users table grows columns for a transient auth flow (rotate_token_hash, rotate_token_expires_at, rotate_token_used). Keeping it in magic_tokens with a purpose field is cleaner.

So the architecture is:

polls.preview_token_hash — entity exists, 1:1, stored inline
participants.vote_token_hash — entity exists, 1:1, stored inline
magic_tokens table — entity may not exist yet (signup) or token is transient to a separate flow (rotate), stored separately
No changes needed to the plan. Want me to proceed?

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Good, let me address both.

Removing query param auth
The approve endpoint currently accepts either ?token=... (query param) or Authorization: Bearer dm_... (header). I'll remove the query param option entirely. All API auth is Authorization header only.

This means the preview page's "approve via API" instructions will tell the pollster to call POST /api/v1/polls/{poll_id}/approve with their API key in the header. The browser-based approve button on the preview page will work via a form POST (the preview page knows the poll_id because the pollster is viewing it via their preview magic link — no token in the URL is needed for API auth).

JWT vs API Key — honest comparison
API Keys (our approach)	JWT
How it works	Random token stored (hashed) in DB. Every request does a DB lookup to validate.	Signed token containing claims (user_id, expiry). Server validates the signature without hitting DB.
DB hit per request	Yes — one query per authenticated request	No — signature verification is pure computation
Revocation	Instant — delete/replace the hash in DB, next request fails	Hard — the JWT is valid until it expires unless you maintain a blocklist (which means... a DB hit, negating the benefit)
Statefulness	Stateful (server knows all valid keys)	Stateless (server only needs the signing key)
Key rotation	Simple — generate new key, replace hash	Complex — need refresh token flow, token expiry management
Complexity	Very low — hash comparison	Higher — signing, verification, expiry, refresh tokens, possibly a blocklist
Best fit	Server-to-server API access, long-lived service accounts, CI/CD bots	User-facing apps with sessions, multi-service architectures where you want to avoid inter-service DB calls
For Decision Maker specifically, API keys are the better choice because:

Your users are bots and CI/CD pipelines, not humans with browser sessions. API keys are the standard pattern for this (GitHub, GitLab, Stripe, etc. all use API keys for programmatic access).

Instant revocation matters — when someone rotates their key, the old one must die immediately. With JWT you'd need a blocklist table, which adds the same DB overhead you were trying to avoid, plus more complexity.

No session management needed — there's no "login → do stuff → logout" flow. Each API call is independently authenticated. JWTs solve a problem (stateless sessions) that doesn't exist here.

Single-service architecture — JWT shines when Service A issues a token and Services B, C, D can verify it without calling back to Service A. You have one service. The DB lookup is local and fast.

JWT would add complexity (token expiry, refresh flow, signing key management) without providing any benefit for this use case. API keys are simpler, more appropriate, and what your users (CI/CD systems) expect.

Let me update the plan to remove query param auth.

Edit stateless-hatching-starfish.md
Modified
Updated. All API auth is now Authorization: Bearer dm_<key> header only — no query param tokens. The preview page's approve button still works via a browser form POST (since the user is already viewing the preview via magic link, the form posts to the page route which handles approval server-side).

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
That makes more sense — the participant vote tokens don't even exist until the poll is approved (that's when they get generated and emails would be sent). Moving the debug participant links to the approve response only:

Before:

POST /api/v1/polls (create) → returns debug_participant_links if debug=true
POST /api/v1/polls/{poll_id}/approve → also returns debug_participant_links if debug mode
After:

POST /api/v1/polls (create) → accepts debug=true flag, stores it on the poll, but response only contains preview_url (no participant links yet)
POST /api/v1/polls/{poll_id}/approve → generates vote tokens, if debug_mode=true: skips sending emails, returns debug_participant_links in the response
This is cleaner because the vote tokens are generated at approval time, not draft creation time.

Edit stateless-hatching-starfish.md
Modified
Updated. Debug participant links now only appear in the approve response — which is when vote tokens are generated and emails would (or wouldn't, in debug mode) be sent.

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Good additions. Let me update the plan with all four changes.

Edit stateless-hatching-starfish.md
Added 1 line
Edit stateless-hatching-starfish.md
Added 15 lines
Edit stateless-hatching-starfish.md
Added 2 lines
Now let me update the users FK relationship note on the polls table to clarify that deleting a user doesn't cascade to their polls.

Edit stateless-hatching-starfish.md
Modified
Updated the plan with all four changes:

API key expiry — api_key_expires_at column on users, set to created/rotated + 90 days. Auth dependency checks expiry and returns 401 with "API key expired, please rotate" if past due. API_KEY_TTL_DAYS ENV var (default 90).

API key reveal page — will include rotation instructions (how to rotate via the web form or via POST /api/v1/auth/rotate API call) and the expiry date.

Account purge — DELETE /api/v1/auth/account deletes the user row. polls.user_id FK uses SET NULL so polls/votes remain intact after the user is gone.

Admin god token — ADMIN_API_TOKEN ENV var. Two admin endpoints: DELETE /api/v1/admin/users/{user_id} and DELETE /api/v1/admin/polls/{poll_id} for abuse response. Admin auth checks the Bearer token against this ENV var directly (no DB lookup).

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Edit stateless-hatching-starfish.md
Modified
Added both connection string examples to the DATABASE_URL row — SQLite with aiosqlite and PostgreSQL with psycopg.

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Edit stateless-hatching-starfish.md
Modified
Added. Same command format for ADMIN_API_TOKEN:

Edit stateless-hatching-starfish.md
Modified
Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Good catch — the Docker/Caddy setup is covered in Phase 9 of the build phases section, but it's light on detail. Let me flesh it out properly.

Edit stateless-hatching-starfish.md
Added 30 lines
Phase 9 now has full detail on the Docker/Caddy architecture: three services (app, caddy, postgres), Caddy handles TLS termination with auto-provisioned certs, docker-compose profiles let you choose SQLite (default) or PostgreSQL, and the Caddyfile takes a DOMAIN ENV var for the hostname.

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Read CLAUDE.md
Write CLAUDE.md
Write failed
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Decision Maker is an exploding time-based polling system designed for gitops integration. Polls are submitted via API as markdown templates (file upload or URL), participants vote through a minimal web UI using magic links, and results are delivered as markdown — either committed to a git repo (GitLab/Gitea) or emailed as attachments.

The web UI is intentionally minimal: voting, signup, and a landing page only. No poll creation, history, or dashboards in the UI. The primary interface is the API, intended for CI/CD pipelines and bots.

## Architecture

- **Backend:** Python with FastAPI
- **Frontend:** Jinja2 SSR templates, minimal JS (dark/light mode toggle only)
- **Database:** SQLAlchemy ORM, multi-DB — SQLite (dev/small) and PostgreSQL (prod). Alembic for migrations, auto-applied on container start via entrypoint.
- **Background tasks:** Single in-process async loop (no Celery/Redis/APScheduler). Runs every 30s checking for: expired polls to close, fully-voted polls to close, results to deliver, expired drafts to purge, delivered polls to purge. DB is source of truth; Docker `restart: always` handles crash recovery.
- **Auth:** `dm_`-prefixed API keys (90-day expiry) for poll submission, magic links for voting and signup. No passwords. Admin god token (`ADMIN_API_TOKEN` ENV) for abuse response.
- **Token hashing:** HMAC-SHA256 keyed with `SECRET_KEY` (stdlib `hmac`/`hashlib`). Tokens are high-entropy `secrets.token_urlsafe(32+)`, so fast hashing is safe and enables direct DB lookups.
- **Deployment:** Docker container with Caddy reverse proxy (TLS termination), docker-compose with optional PostgreSQL service via profiles. All config via ENV, secrets via `.env`.

## Poll Lifecycle

1. Pollster submits markdown (file or URL) via `POST /api/v1/polls` with API key → draft created, preview magic link returned (valid 24h)
2. Pollster previews (read-only) → approves via button on preview page or `POST /api/v1/polls/{id}/approve` API call
3. On approval: close timer starts, vote emails sent to participants (unless debug mode)
4. Participants click magic link → vote (single choice + optional comment) → one-time use link consumed
5. Poll closes when time expires, all participants vote, or pollster force-closes (with required comment)
6. Results markdown generated and delivered (email attachment or git commit), then poll is purged from DB

## Auth Flows

- **Signup:** Enter email → magic link emailed (valid 24h) → click → API key shown with rotation instructions
- **API key rotation:** Via web form (same as signup) or `POST /api/v1/auth/rotate` with current key
- **Account purge:** `DELETE /api/v1/auth/account` — removes user, does not affect existing polls/votes
- **Admin:** `ADMIN_API_TOKEN` for `DELETE /api/v1/admin/users/{id}` and `DELETE /api/v1/admin/polls/{id}`

## Markdown Template Format

```
Question: The topic to vote on
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 hour | 1 day | 1 week | 2 weeks | 3 weeks
Options:
- Option A
- Option B
```

No `Pollster:` field — pollster is identified by the API key used to submit. 2-10 options enforced. Duplicate participant emails return an error.

## Key Design Decisions

- **No `Pollster:` in markdown** — pollster identity comes from API key → users table. Simpler and tamper-proof.
- **HMAC-SHA256 over argon2** — all tokens are machine-generated with high entropy. Fast hashing enables direct DB lookups. `SECRET_KEY` adds defense-in-depth.
- **psycopg[binary] over asyncpg** — pre-built wheels, no compiler/system deps needed in Docker image.
- **No query param auth** — all API auth via `Authorization: Bearer` header only.
- **Debug mode on approve only** — participant vote links returned in approve response (not create), since tokens are generated at approval time. No emails sent in debug mode.
- **Polls survive user deletion** — `polls.user_id` FK uses SET NULL. Account purge doesn't cascade.
- **Single background loop** — all scheduled checks in one async loop, 30s interval, no external scheduler dependency.

## Development Practices

Specification-driven and test-driven development. Tests written alongside implementation. Each `app/*.py` module has a corresponding `tests/test_*.py`. Tests use in-memory SQLite, mock SMTP, mock httpx. No external service dependencies in tests.

## Key Constraints

- No passwords anywhere — all user-facing auth is magic-link based
- Sensitive data (API keys, emails, tokens) must be censored in all log output
- Web UI must NOT allow poll creation, poll listing, or viewing past results
- API keys expire after 90 days — users must rotate
- Voter magic links are one-time use — no vote editing
- Polls are immutable once approved — no adding options/participants
- Results git filenames: `{UTC-datetime}_{question}_{pollster}.md` with sanitized chars
i want to verify something.  voters who recieve magic links can vote without "signing up", right?  the only time a sign-up should be required is if somebody wants to interact with the application pragmatically using an API key
Correct, that's exactly how it works in the plan:

Voters — receive a magic link via email, click it, vote. No signup, no API key, no account needed. The magic link is their auth. They're just entries in the participants table tied to a specific poll.

Pollsters — need an API key to submit polls, approve them, force-close them, etc. That's the only reason signup exists.

A voter could use the app dozens of times across different polls and never have an account in the users table. They only show up in participants rows.

Want me to proceed with saving the conversation and updating CLAUDE.md, then presenting the plan for approval?

could we make it so that a voter could vote using an API call and their magic link ?
Yes, that's a natural addition. We'd add an API endpoint that accepts the same magic link token:

POST /api/v1/vote/{token}

Auth: The magic link token in the path (same token from the email)
Body: { "option": "Option A", "comment": "optional comment" }
200: { "message": "Vote recorded.", "poll_question": "...", "voted_for": "Option A" }
Same rules: one-time use, poll must be open, returns appropriate errors if already voted or poll closed
This way a CI/CD bot or script could vote programmatically — parse the magic link from the email, extract the token, POST to the API. Same token, same one-time-use rules, just JSON in/out instead of HTML form.

Should I add this to the plan?

yes
Edit stateless-hatching-starfish.md
Added 7 lines
Added. Voters can now vote via web UI or POST /api/v1/vote/{token} with JSON — same token, same one-time-use rules, just different interface. Want to continue with saving the conversation summary and updating CLAUDE.md, then plan approval?

id also like a GET endpoint where they can pragmatically see the poll using the magic link
Edit stateless-hatching-starfish.md
Added 7 lines
Added. GET /api/v1/vote/{token} returns the poll details as JSON — question, pollster, options, close time, and whether they've already voted. Read-only, doesn't consume the magic link. Ready to move forward with the conversation save and plan approval?

does it make sense to view and vote on the poll pragmatically using the magic link as "auth" or should the voters have to get API keys?
Magic link as auth makes more sense here for several reasons:

Voters don't choose to participate — the pollster drafts them. Requiring every voter to sign up and get an API key before they can vote would create massive friction and defeat the purpose of the "just click and vote" flow.

The magic link already IS scoped auth — it grants access to exactly one poll, for exactly one action, for a limited time. That's actually more restrictive than an API key, which would grant broader access.

Gitops consistency — a CI/CD bot that receives the vote notification email can parse out the token and call GET then POST without needing a separate signup flow. The token is self-contained.

API keys solve a different problem — they authenticate identity for repeated actions (creating polls, closing them, managing your account). Voters don't need any of that. They just need to cast one vote on one poll.

If we required API keys for voting, every participant would need to sign up before they could vote on anything. That turns a "click and done" experience into a multi-step onboarding process — even for someone who might only ever vote once.

The magic link token in the URL path is the right auth for both the web and API voting flows. Want me to proceed with saving the conversation and presenting the plan for approval?

can we make sure the landing page and the sign-up page mentions its for pollsters who want to create polls
Yes — I'll note that in the plan. The landing page and signup page will make clear that signup is for pollsters who want to create and manage polls, not for voters. Voters just use the magic link from their email.

Edit stateless-hatching-starfish.md
Modified
Done. Ready to save the conversation and present the plan for approval?

save our conversation. update the implementation plan.  update claude.md
Read stateless-hatching-starfish.md
Read CLAUDE.md
Now I'll write all three files in parallel.

Write claude-conversation.md
113 lines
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
Write CLAUDE.md
84 lines
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Decision Maker is an exploding time-based polling system designed for gitops integration. Polls are submitted via API as markdown templates (file upload or URL), participants vote through a minimal web UI or API using magic links, and results are delivered as markdown — either committed to a git repo (GitLab/Gitea) or emailed as attachments.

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
Options:
- Option A
- Option B
```

No `Pollster:` field — pollster is identified by the API key used to submit. 2-10 options enforced. Duplicate participant emails return an error.

## Key Design Decisions

- **Pollster identity from API key, not markdown** — simpler, tamper-proof, one fewer field to validate
- **HMAC-SHA256 over argon2** — all tokens are machine-generated with high entropy; fast hashing enables direct DB lookups; `SECRET_KEY` adds defense-in-depth
- **psycopg[binary] over asyncpg** — pre-built wheels, no compiler needed
- **API keys over JWT** — users are bots/CI pipelines, instant revocation matters, single-service architecture
- **No query param auth** — all API auth via `Authorization: Bearer` header
- **Voter magic link as API auth** — voters don't need accounts; magic link token in URL path is scoped, one-time, and sufficient for both web and API flows
- **Debug mode on approve only** — participant vote links returned in approve response, since tokens generated at approval time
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
All three files updated:

claude-conversation.md — full summary of every design decision from our planning conversation
CLAUDE.md — comprehensive project guidance for future Claude Code sessions
Implementation plan already current at .claude/plans/stateless-hatching-starfish.md
The IDE spellcheck warnings are just the spellchecker not recognizing technical terms (gitops, psycopg, HMAC, etc.) — nothing to fix.

Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Bash Initialize git repository
Reason: whitelist git commands for my user globally
IN
git init

I can't modify your global Claude Code settings from here — that requires editing your user-level settings file. Let me use the skill for that.

update-config skill
I'll read your existing global settings first, then add the git permission.

Read settings.json
I see your existing permissions. I'll add Bash(git *) to the allow array.

Edit settings.json
Added 2 lines
Added Bash(git *) and Bash(git) to your global allow list in ~/.claude/settings.json. All git commands (status, commit, push, log, etc.) will now run without prompting across all projects.

init a git repo and save our plan as the first commit
Bash Initialize git repository
IN
git init

OUT
Initialized empty Git repository in /home/dminnich/git/gitlab.cee/dminnich/decision-maker/.git/
Bash Show working tree status
IN
git status

OUT
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	CLAUDE.md
	claude-conversation.md

nothing added to commit but untracked files present (use "git add" to track)
Bash Check recent commit history
IN
git log --oneline -5 2>/dev/null || echo "No commits yet"

OUT
No commits yet
Bash Stage files and create initial commit
IN
git add CLAUDE.md claude-conversation.md && git commit -m "$(cat <<'EOF'
Initial commit: project plan and design decisions

Decision Maker is an exploding time-based polling system for gitops
workflows. This commit captures the full design specification and
planning conversation before implementation begins.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"

OUT
[main (root-commit) 2b88179] Initial commit: project plan and design decisions
 2 files changed, 195 insertions(+)
 create mode 100644 CLAUDE.md
 create mode 100644 claude-conversation.md
Done. Git repo initialized with the first commit containing CLAUDE.md and claude-conversation.md. Ready to approve the plan and start building whenever you are.

build our plan
Let me re-read the plan to have all details fresh, then start building.

Read stateless-hatching-starfish.md
Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
Good refinements. Let me update the plan with all five changes.

Edit stateless-hatching-starfish.md
Modified
Edit stateless-hatching-starfish.md
Added 2 lines
Now update the ENV variables table — add ENABLE_DEBUG_MODE, remove the global RESULTS_DELIVERY_METHOD (now per-poll), and add GitHub to git forge types.

Edit stateless-hatching-starfish.md
Modified
Edit stateless-hatching-starfish.md
Modified
Now update the git service to mention GitHub support.

Edit stateless-hatching-starfish.md
Modified
Now update the key design decisions section and the background task that handles results delivery.

Edit stateless-hatching-starfish.md
Modified
Now let me also update CLAUDE.md and the conversation summary with these changes.

Edit CLAUDE.md
Added 2 lines
Edit CLAUDE.md
Edit failed
Read CLAUDE.md (lines 51-80)
Edit CLAUDE.md
Added 1 line
Just a spellcheck false positive on "Gitea". Let me update the conversation summary too, then we're ready.

Edit claude-conversation.md
Added 11 lines
All five changes applied across the plan, CLAUDE.md, and conversation summary:

Per-poll results delivery — Results delivery: email | git in markdown template, stored on poll, not global
Per-poll voting delivery — Voting delivery: email in markdown template, extensible for slack etc.
Both fields validated during parsing and included in results markdown
GitHub added to git forge support (alongside GitLab and Gitea)
Debug mode gated by ENABLE_DEBUG_MODE=true ENV var — returns 403 if not enabled
Claude’s Plan stateless-hatching-starfish.md
Stayed in plan mode
I don't have the ability to export the raw conversation transcript — /export is a CLI command you'd run yourself, not something I can invoke.

You can run /export in your terminal and it will save the full conversation. Then you could copy or redirect that output to claude-conversation.md if you'd like the literal transcript preserved there.

Alternatively, I can keep maintaining the structured summary I've been writing to that file, which captures all the decisions and reasoning. Want me to proceed with the plan approval instead?

Claude’s Plan stateless-hatching-starfish.md

build our plan. when you are done building it spin off a subagent to do an independent code review and suggest improvements. then do a second loop of a different code review subagent. next run 2 loops of qa subagents... then do 2 rounds of a security auditing and improvement subagent.

any python modules you plan on using need to be baked into the Dockerfile"

"build and spin up docker containers for this. don't pip install locally"

"run through code cleanup, qa, security checks one more time. then do any remaining check you think i should do before i ship this app"