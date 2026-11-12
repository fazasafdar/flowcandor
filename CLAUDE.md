# CLAUDE.md — FlowCandor

Instructions for Claude Code when working in this repository. Read this file before any work.

## Project status and sources of truth

- **Current stage:** MVP development has started (authorized 2026-11-10). The first client-preview module, the
  **CEO Overview Dashboard**, runs on **sample/demo data only**. There is no database, no connected
  integration and no authentication yet. The folder is not yet a git repository.
- **Authoritative product scope:** `FlowCandor_Product_Scope_and_Technical_Plan_v4.docx` (Version 4, November 2026).
  Never modify it.
- **Readable copy:** `docs/PRD.md`. Sections 1–12 are a verbatim Markdown conversion of the Word document; if they
  ever differ from it, the Word document wins. Report any difference you find; do not silently "fix" either one.
  **PRD Section 13** is an addendum recording decisions approved after v4.
- **Decisions approved after v4** are recorded in this file and in PRD Section 13: *Organization and team structure*,
  *Organization reporting timezone*, *Data synchronization*, *Slack data handling and retention*,
  *Historical reporting*, *Individual employee activity reporting* and *Sample/demo data*. They add to the PRD.
  Where one appears to conflict with the PRD, ask before implementing (see *Open questions*).

## What FlowCandor is

FlowCandor is a SaaS product that gives a director **evidence-based visibility into a remote engineering team
without surveillance**. It reads the tools the team already uses (GitHub, Jira and Slack) through their
official APIs and shows the results in two places:

1. **Web dashboard** (on demand). The *Overview* is the landing page. From there the director can open
   *Developer profiles*, the *QA view* and *Team health signals*.
2. **Daily digest**: a short Slack message each morning that summarizes the same verified facts.

There is also an **admin onboarding** flow. In it the admin connects the GitHub organization, the Jira project
and the Slack workspace using minimum-permission tokens. The admin also sets the organization's reporting
timezone and the digest schedule, and onboarding produces a plain-language transparency notice.

Main use case: a manager claims a developer is missing targets. The director opens the developer's profile and
checks the factual output (commits, PRs, review turnaround, tickets completed) to confirm or refute the claim.

Guiding principle: **"The database owns the facts; AI writes the sentences — and AI never judges people."**

## Users and observed subjects

| Role | MVP status |
|---|---|
| Director / CEO | **Primary user.** Uses the dashboard and receives the digest. |
| Admin (the director or a designated admin) | Runs onboarding and configuration, and is the only role that can trigger a manual sync. |
| Developers (5 remote engineers) | **Observed subjects, not product users.** |
| QA team (remote QA engineers) | **Observed subjects, not product users.** Their activity comes from Jira status transitions. |
| Managers | Secondary user, **later** (the manager role is Phase 2). Not part of the MVP. |

Developers and QA install nothing and learn nothing; their existing GitHub, Jira and Slack activity feeds the
system. In the MVP, do not build accounts, logins, views or notifications for developers or QA.

## Binding product principles (non-negotiable)

PRD Section 6 makes these product requirements, not guidelines. Review every feature and change against them.

### Evidence, not judgment
- Individual views show **factual activity only**: commits, PRs opened/merged, review turnaround time,
  tickets completed, current work in progress, plus the full GitHub and Jira list in *Individual employee
  activity reporting*. Individual reporting uses GitHub and Jira only, never Slack.
- **Never** produce performance scores, ratings, rankings or leaderboards for individuals. That includes
  composite or derived per-person indexes ("productivity score", per-person red/amber/green). It also includes
  output-sorted lists of people or side-by-side comparisons that work as a ranking. If something might read as a
  rating, ask first.
- AI performance scoring is explicitly excluded.
- Quiet days are reported honestly. Never pad, extrapolate or hide gaps.

### AI is a language layer only
- The **database/SQL computes every number**. AI (OpenAI API, low-cost model) only rewrites verified,
  aggregated facts into plain business language and detects discussion topics.
- AI never calculates metrics and never rates or judges individuals. It receives aggregated facts only.
- AI output needs automated validation tests. A **non-AI fallback digest** must exist, so AI failures never stop
  the dashboard or the digest.

### No surveillance mechanics
- No screenshots, no keystroke or mouse tracking, no browser extensions, no always-on monitoring agents.

### Slack
- **Slack message content is never displayed** in the dashboard.
- **Raw Slack message text is never stored permanently.** Messages may be processed temporarily, and only for
  approved team-level analysis.
- Only approved discussion topic labels, team-level aggregate activity and approved team-level signals may be
  stored (see *Slack data handling and retention*).
- Slack contributes metadata and aggregate **team-level** signals only: message counts, thread activity, and
  sentiment aggregates by channel or topic.
- **Never generate individual employee sentiment or performance reports from Slack.**
- **External AI processing of Slack messages is pending, not approved.** Until the product owner decides, never
  send Slack message content to the OpenAI API or any other external service.
- Escalation signals are reported per channel or topic, **never per person**, and are advisory ("check in with
  the team"). They never say "Employee X is in conflict with Employee Y". Sentiment thresholds can be tuned per team.

### Official APIs only
- Collect data **only** through the official APIs: GitHub REST API, Jira Cloud REST API, Slack Web API.
- No browser extensions, scraping, desktop agents or other collection methods. The extension approach was
  evaluated and rejected (decision recorded 2026-10-22, confirmed 2026-11-02).

### Multi-tenant isolation with `team_id`
- **Every table carries a `team_id` from day one**, even though the MVP serves one team.
- MVP: **one organization with one team**. The database design must **support multiple teams per organization**
  in the future (see *Organization and team structure*).
- Cross-tenant access must be impossible by construction, **enforced at the data layer** and not only in
  application code. Every query, job and API endpoint is scoped to a team.
- Tenant isolation must have automated tests that prove one team cannot read or write another team's data.

### Credentials and data protection
- Use least-privilege, minimum-permission API tokens.
- Store secrets encrypted. **Never** commit credentials, tokens or `.env` files to source control.
- **Never log tokens or credentials**, including in error messages, sync logs, stack traces or test output.
- Keep raw source API responses for auditability.
- Use placeholder values in examples and fixtures. Never use real tokens.

## Approved technology stack

| Layer | Choice |
|---|---|
| Backend | Python + FastAPI |
| Database | PostgreSQL (Supabase managed), `team_id` on every table |
| Frontend | React + Next.js (server-side rendering) |
| Charts | Recharts |
| GitHub | GitHub REST API (PRs, commits, reviews, authors, timing) |
| Jira | Jira Cloud REST API (tickets, sprints, workflow transitions; QA/Done mapping configurable per team) |
| Slack | Slack Web API (digest delivery; activity metadata and aggregate signals only) |
| AI | OpenAI API, low-cost model (language layer only) |
| Scheduling | Render Cron Jobs |
| Hosting | Render |
| Testing | pytest + React Testing Library |

Do not replace any of these, or add a major framework, service or infrastructure component, without asking first.

## Data model and pipeline rules

- **Common schema:** normalize every ingested event to team → person → source tool → activity type → timestamp → metric.
  New tools should plug in without redesigning the dashboard.
- **Idempotent ingestion:** store events using their external event IDs so re-runs never create duplicates.
- **Timestamps:** store all timestamps internally in **UTC**. Display them in the organization's reporting timezone.
- **Reporting timezone:** compute "yesterday", daily windows and sprint boundaries from the organization's
  reporting timezone (see *Organization reporting timezone*). The PRD calls this the "team timezone". All teams
  in an organization use the organization's reporting timezone.
- **History:** design storage so up to 12 months of history can be kept and queried (see *Historical reporting*
  and *Slack data handling and retention*).
- **Jira status mapping** (which statuses count as QA and Done) is configured per team at onboarding. Never hard-code it.
- **Resilience:** use centralized retry and backoff with graceful degradation. Temporary source failures must
  produce a visible warning, never silent data loss.

## Organization and team structure (approved decision, supplements the PRD)

- The MVP serves **one organization with one team**.
- The database design must **support multiple teams per organization in the future**. `team_id` stays on every
  table. A multi-team UI is still excluded from the MVP.

## Organization reporting timezone (approved decision, supplements the PRD)

- Each organization selects **one reporting timezone** during onboarding.
- It must be a **valid IANA timezone identifier**, such as `Asia/Karachi`, `Europe/London` or `America/New_York`.
  Validate it against the IANA timezone database and reject invalid values.
- **All daily reporting schedules follow the organization's reporting timezone.**
- Employee locations and individual timezones **do not** create separate reporting schedules.
- Handle **daylight-saving changes automatically**. Use timezone-aware date/time handling and never hard-code
  UTC offsets.

## Data synchronization (approved decision, supplements the PRD)

- **GitHub and Jira are collected once daily**, with the sync **beginning at 5:00 AM** in the
  **organization's reporting timezone**.
- **Permitted Slack information is processed as part of the daily reporting cycle** (see *Slack data handling
  and retention* for what is permitted).
- **Dashboard target readiness: 6:00 AM** (organization's reporting timezone).
- **Slack digest target delivery: 6:00 AM** (organization's reporting timezone), sent **after a successful
  synchronization**.
- These are local wall-clock times. They stay at 5:00 and 6:00 local time across daylight-saving changes.
- **Timestamps** are stored in UTC and displayed in the organization's reporting timezone.
- **Incremental synchronization only, based on the last successful sync timestamp.** Each run fetches
  everything changed since the last *successful* sync, not a fixed 24-hour window, so no activity is missed
  after a failed or delayed run. No full re-imports.
- **No initial 12-month historical import.** History starts from the date of connection (see *Historical reporting*).
- **No automatic 30-minute polling and no webhooks in the MVP.**
- **Manual "Sync Now"** is available to **administrators only**.
- **Log every sync run:** status (per run and per source), failures with error details (never credentials), and
  the **last successful sync** time per source per team. The last successful sync time and any failures must
  be visible so stale data is never presented as current.

## Slack data handling and retention (approved decision, supplements the PRD)

- **Retain 12 months** of historical Slack-derived reports.
- **May be stored:** approved discussion topic labels, team-level aggregate activity, and approved team-level signals.
- **Never stored permanently:** raw Slack message text. This includes database tables, logs, error reports and
  any other persistent storage.
- Slack messages **may be processed temporarily**, and only for approved team-level analysis.
- Slack analysis is **team-level operational intelligence**, using **organization-defined keywords combined with
  contextual discovery**.
- **Never generate individual employee sentiment or performance reports from Slack.**
- **Pending:** external AI processing of Slack messages is not approved (see *Slack* under the binding principles).

## Historical reporting (approved decision, supplements the PRD)

- Support viewing historical dashboard activity for **up to 12 months**.
- History **grows from the date of connection**. There is **no initial 12-month historical import**, so the
  earliest viewable date is the later of the connection date and 12 months before today.
- Viewing history for a selectable date range is part of the MVP. The CEO Overview module implements it, and the
  individual activity view must implement it too.
- **Individual activity period filters (MVP, approved 2026-11-12):** last 7 days, last 14 days, last 30 days,
  last 3 months, last 6 months and last 12 months. Calculate period boundaries in the organization's reporting
  timezone. **Do not move these to Phase 2.**
  - Every filter counts an **exact number of days**: 7, 14, 30, 90 (3 months), 180 (6 months) and
    365 (12 months).
  - The count includes the end date. For example, on 12 November, "last 3 months" (90 days) is 15 August to
    12 November.
- If a selected period starts before the connection date, show data from the connection date only and state
  that date clearly. Never suggest that activity before the connection date was zero.
- The CEO can **review previous days** and **compare periods** such as **7 days, 14 days, one month and six months**.
- The binding principles apply to all history and comparisons: factual figures only, with no scores, ratings,
  rankings or judgment labels for individuals. Slack-derived history stays team-level.
- How period *comparison* relates to the PRD's Phase 2 "weekly trends and sprint-comparison reports" is an open
  question. Ask before building period-comparison features. (Filtering one period at a time, as above, is
  not comparison and is already approved.)

## Individual employee activity reporting (approved decision, supplements the PRD)

- **MVP requirement** (approved 2026-11-12). This is the PRD's "Developer profile" view (PRD 3.1), extended as
  described in PRD Section 13.5. Keep the PRD 3.1 items (including review turnaround time and current work in
  progress) and add the items below.
- The CEO/director can **select any individual developer, project-team member or QA team member** and view their
  factual GitHub and Jira activity. Show one person at a time. Never order the people list by activity volume
  (see *Evidence, not judgment*).
- **GitHub activity:**
  - Commits and pushes.
  - Pull requests opened.
  - Pull requests merged.
  - Pull requests reviewed.
  - Review and merge history.
  - Actual activity records with dates and relevant statuses.
- **Jira activity:**
  - Tickets created.
  - Tickets completed.
  - Tickets updated.
  - Outstanding tickets.
  - QA-related tasks and activity, using the team's configured QA/Done status mapping (never hard-coded).
  - Actual ticket records with dates and statuses.
- **Period filters:** last 7 days, 14 days, 30 days, 3 months, 6 months and 12 months (see *Historical reporting*).
- For the selected period, show both **numerical summaries** and the **actual underlying records** the
  summaries are counted from. The backend/database calculates every number. AI never does.
- **Fairness and privacy:**
  - Factual activity only.
  - No employee performance scores, rankings, ratings or leaderboards.
  - Never use AI to judge employee performance.
  - Individual reporting covers **GitHub and Jira only**. Never use Slack for individual reporting; Slack
    reporting stays **team-level only**.
- Tests must cover: summary counts matching the underlying records, period boundaries in the reporting
  timezone, the connection-date limit, and tenant isolation of individual records.

## Sample/demo data (approved for the client preview)

- The CEO Overview preview uses **generated sample data** (`backend/app/repositories/demo.py`).
- Sample data must **always be labelled as sample data** in the API response (`meta.data_source.kind = "demo"`)
  and in the UI (a persistent banner). Never present it as real GitHub, Jira or employee activity.
- Sample data uses fictional projects and `DEMO-` item keys. It contains no real people. The Overview exposes no
  individual identifiers.
- Sample data stays behind the `ActivityRepository` interface so a real GitHub/Jira repository can replace it
  without changing the API or the UI.

## MVP scope

**In scope:** GitHub + Jira ingestion; dashboard (Overview, Developer profiles, QA view); the individual
employee activity view (factual GitHub and Jira activity per person, with numerical summaries, underlying records
and period filters of 7 days, 14 days, 30 days, 3 months, 6 months and 12 months); team-level Slack
escalation signals; daily Slack digest; admin onboarding (including the transparency notice); one organization
with one team; historical date-range viewing (up to 12 months, from the connection date); the organization
timezone, synchronization and Slack data handling decisions above.

**Approved, phase placement to confirm:** period comparison (see *Historical reporting* and *Open questions*).

**Explicitly excluded from the MVP:** AI performance scoring; Slack content display; multi-team UI; mobile app;
automatic polling; webhooks.

**Later phases (do not build now):** weekly trends and sprint-comparison reports, digest personalization,
GitHub Actions / CI-CD analytics, TestRail or Zephyr, the manager role (Phase 2). Multiple teams and
organizations, GitLab, Azure DevOps, Asana, Linear, mobile app and public API (Future).

Planned delivery order (PRD Section 8): Foundation → GitHub → Jira → Metrics backend → Dashboard frontend →
Slack digest + escalation signals → Hardening + UAT.

**Built so far:** CEO Overview Dashboard client preview on sample data (FastAPI endpoint + Next.js page). It has
no Slack integration, AI, external API connections, authentication or database.

## Codebase and local development

```
backend/    FastAPI service (Python 3.13). app/ = api, domain, repositories, services; tests/ = pytest
frontend/   Next.js + React + Recharts (TypeScript). app/ = routes, components/ = UI, lib/ = API client and helpers
docs/       PRD.md
```

- **Run the backend:** `cd backend` → `.venv\Scripts\python -m uvicorn app.main:app --port 8000`
- **Run the frontend:** `cd frontend` → `npm run dev` (or `npm run build` + `npm start`), then open
  http://localhost:3000. The frontend proxies `/api/*` to the backend (`FLOWCANDOR_API_URL`, default
  `http://127.0.0.1:8000`).
- **Tests:** backend `.venv\Scripts\python -m pytest`; frontend `npm test`, `npm run typecheck`, `npm run build`.
- **API:** `GET /api/v1/teams/{team_id}/overview?start=YYYY-MM-DD&end=YYYY-MM-DD` (dates in the organization's
  reporting timezone; the default is the last 7 days). `GET /api/health`. The sample team ID is `demo-team`.
- **Sample-data fixture:** `frontend/tests/fixtures/overview-7d.json` is a real API response, generated at a
  fixed date. Regenerate it if the API contract changes.
- `frontend/AGENTS.md` is generated by `next dev` and recreated automatically. Leave it.
- **Approved dependencies (2026-11-10):** frontend `next`, `react`, `react-dom`, `recharts`; dev `typescript`,
  `@types/react`, `@types/react-dom`, `@types/node`, `vitest`, `jsdom`, `@testing-library/react`,
  `@testing-library/dom`. Backend `fastapi`, `uvicorn`, `tzdata`; dev `pytest`, `httpx`. Ask before adding others.
- **Disk usage rule (product owner):** keep all dependencies, virtual environments and package caches on the
  **E: drive**. Do not use unnecessary space on C:. The npm cache lives in `E:\FlowCandor\.cache\npm` (set in
  `frontend/.npmrc`). Install Python packages with `--no-cache-dir` into `backend/.venv`.
- Next.js telemetry is disabled: the npm scripts run Next through `frontend/scripts/next.mjs`, which sets
  `NEXT_TELEMETRY_DISABLED=1`, so no usage data leaves the machine.

## How to work in this repository

### Ask before
- Implementing **any feature outside the approved MVP** above, including "small" extras.
- Making **significant architectural or scope changes**: changing the stack, adding services or major
  dependencies, changing the data model's tenancy approach, changing the sync model, or adding new data sources
  or collection methods.
- Resolving any item listed under *Open questions*.
- Connecting to live GitHub, Jira, Slack, Supabase or OpenAI accounts, using real tokens, or creating or
  migrating real database tables.
- Installing packages or creating project scaffolding, unless the current task explicitly asks for it.

### Tests and verification alongside implementation
- Write tests together with each piece of functionality, not afterwards: pytest for the backend, React Testing
  Library for the frontend.
- Always cover: metric correctness against known fixtures, idempotent re-ingestion, timezone boundaries,
  tenant isolation, sync failure handling and warnings, AI output validation plus the non-AI fallback, and the
  absence of secrets in logs.
- Also cover: daylight-saving transitions, UTC storage and conversion to the reporting timezone, IANA timezone
  validation, catch-up after a failed or delayed sync (no missed activity), and proof that raw Slack message
  text is never persisted.
- Use mocked or fixture API responses in tests. Do not call live services from tests.
- Run the relevant tests before calling work done, and report the results accurately, including failures and
  anything skipped.
- Acceptance criteria are in PRD Section 11. The core acceptance test: a simulated "developer underperforming"
  claim can be confirmed or refuted from the developer profile view.

## Open questions (do not resolve silently; ask the user)

1. **Digest when sync fails.** The approved decision sends the digest after a *successful* sync. The PRD says
   the digest "still sent with a warning" during API outages and "arrives every scheduled morning". What happens
   if the 5:00 AM sync fails or is still running at 6:00 AM: send with a warning, delay, or skip? (Incremental
   sync from the last successful timestamp makes sure the data catches up later, but does not decide the
   digest behavior.)
2. **Configurable digest schedule.** PRD 3.3 says onboarding configures the digest schedule; the approved
   decision fixes 5:00 sync / 6:00 delivery. Are these times fixed, defaults, or admin-configurable?
3. **Slack processing details.** *Partly answered:* Slack is processed as part of the daily reporting cycle.
   Still open: does Slack processing also run incrementally from the last successful sync timestamp? Must it
   succeed before the dashboard counts as ready or the digest is sent? What happens if Slack fails while
   GitHub and Jira succeed?
4. **"Today" on the Overview.** PRD 3.1 shows code pushed and PRs merged "today/this week". With one daily sync,
   "today" only reflects data up to 5:00 AM, or up to the last manual Sync Now. How should this be labeled?
5. **Sync Now behavior.** Does a manual sync re-send or update the digest? Does it need rate limiting? Which
   role counts as "administrator", given that the PRD says "the director (or an admin)"?
6. **Initial backfill.** *Partly answered:* there is no initial 12-month import, and history grows from the date of
   connection. Still open: should the first sync capture the *current state* of work that started before
   connection (open tickets, in-progress items, open PRs, the active sprint), so that outstanding work and sprint
   status are complete from day one? If so, how far back should that go?
7. **Scheduling implementation.** *Requirement answered:* one IANA reporting timezone per organization, with
   daylight-saving changes handled automatically. Still open: how to implement this, given that Render Cron
   Jobs run on fixed UTC schedules. Confirm the approach before building it.
8. **Non-working days.** Should the sync and digest run on weekends and holidays?
9. **Slack content vs. "deadlines mentioned in Slack".** *Partly answered:* temporary processing of relevant content
   for approved team-level analysis is allowed; raw text is never stored permanently; only approved topic labels,
   team-level aggregates and approved team-level signals are stored; topics come from organization-defined
   keywords combined with contextual discovery. Still open:
   (a) who in the organization defines the keywords and approves topic labels and signals? How does "contextual
   discovery" work if external AI is not approved (see (d))?
   (b) Do items such as "deadline for the billing migration mentioned in #backend" (PRD 3.1 and 3.2) count as
   approved labels or signals that may be shown on the Overview and in the digest?
   (c) How long may "temporary" processing last: in memory during the daily cycle only, or short-lived storage?
   (d) **Pending product-owner decision:** may Slack message content be processed by an external AI service
   (such as the OpenAI API)? Not approved. The PRD says AI receives aggregated facts only.
10. **Period comparison scope.** *Partly answered:* historical date-range viewing (up to 12 months, from the
    connection date) is in the MVP. Filtering the individual activity view by last 7 days, 14 days, 30 days,
    3 months, 6 months and 12 months is an MVP requirement (approved 2026-11-12), and every filter counts an
    exact number of days (3 months = 90, 6 months = 180, 12 months = 365; see *Historical reporting*). Still
    open: PRD Section 7 places "weekly trends and sprint-comparison reports" in Phase 2. Are the 7-day /
    14-day / one-month / six-month *comparisons* (periods side by side, not filtering one period) part of the
    MVP? Do comparisons apply to the team, to individual profiles, or both? Are comparison periods rolling
    windows or calendar periods? Is access limited to the CEO, or open to the director and admin as well?
    (The PRD treats Director/CEO as one primary user role.)
11. **Meaning of "12 months".** Is 12 months a maximum (older data deleted automatically) or a minimum? Does a
    limit also apply to GitHub/Jira data and to the raw source responses the PRD keeps for auditability?
12. **Organization vs. team.** *Partly answered:* the MVP has one organization with one team, and the design
    supports several teams per organization later. Still open: is the organization or the team the tenant
    boundary for isolation? Does the schema need an `organization_id` alongside `team_id` on every table?
13. **Changing the reporting timezone.** Can an organization change its timezone after onboarding? If so,
    how are the day boundaries of earlier daily reports treated?
14. **Who appears in the individual activity selector.** The approved requirement covers "any individual
    developer, project-team member or QA team member". What makes someone a "project-team member", beyond
    developers and QA? How should a person who appears in only one tool (GitHub but not Jira, or the reverse)
    be shown?
