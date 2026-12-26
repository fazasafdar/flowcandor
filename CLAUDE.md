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
  *Historical reporting*, *Individual employee activity reporting*, *Individual activity API* and
  *Sample/demo data*. They add to the PRD.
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
- **GitHub pushes:** pushes come from the GitHub Events API, which only keeps recent events. Since a 2025
  GitHub change, push events no longer include commit counts or summaries, only identifiers; look up commit
  details separately. Collect pushes on every daily sync. If a long sync outage means pushes can no longer be
  retrieved, show a visible warning (see *Resilience*); never lose them silently.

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
  - **Who appears in the selector (approved 2026-11-19):** automatic discovery plus admin confirmation.
    - Each sync finds everyone with GitHub or Jira activity in the team's connected GitHub organization or
      Jira project.
    - The admin confirms which of those people are team members, during onboarding and later. **Only confirmed
      team members appear in the CEO's selector.**
    - People found later who are not yet confirmed are shown to the admin for review, so nobody is missed
      silently.
    - The admin can exclude automated accounts (bots) and people who are not on the team.
    - **Removing a person (approved 2026-11-20):** the admin can remove a confirmed person at any time.
      Removal only hides them from the CEO's selector. Their past activity records are kept, team totals
      for earlier periods stay unchanged, and the removal can be undone. Removal never deletes data.
    - When confirming a person, the admin links that person's GitHub and Jira accounts.
    - Lists shown to the admin are never ordered by activity volume.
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
- **Whose work it is (approved 2026-11-19):** every person's profile shows all of their own work: the work
  assigned to them and every action they personally took in GitHub or Jira.
  - Commits, pushes, PRs opened, PRs reviewed and tickets created appear for the person who did them.
  - A merged PR appears for its author and for the person who merged it.
  - Tickets completed count for the person the ticket was assigned to when it reached Done.
  - Tickets updated and status changes appear for the person who made the change (for example, a QA tester
    who moves a ticket to Done), with the date and the status.
  - Outstanding tickets appear for the person they are currently assigned to.
  - QA activity covers QA tickets assigned to the person and every QA status change they made.
  - One record can appear on more than one profile, each labelled with that person's part (for example,
    "assigned, completed" or "moved to Done").
- **Period filters:** last 7 days, 14 days, 30 days, 3 months, 6 months and 12 months (see *Historical reporting*).
- For the selected period, show both **numerical summaries** and the **actual underlying records** the
  summaries are counted from. The backend/database calculates every number. AI never does.
- **Fairness and privacy:**
  - Factual activity only.
  - No employee performance scores, rankings, ratings or leaderboards.
  - Never use AI to judge employee performance.
  - Individual reporting covers **GitHub and Jira only**. Never use Slack for individual reporting; Slack
    reporting stays **team-level only**.
- **Approved domain-model additions (2026-11-20, built and tested 2026-11-30)** in
  `backend/app/domain/models.py`, to record who did what. These are Python data shapes, not database tables
  (tables are designed with the product owner first). Every "who" field holds a `Person.ref`; `None` means the
  source did not say and is shown as unknown, never guessed.
  1. `Person`: stable `ref`, `display_name` and `status` (`PersonStatus`: `pending`, `confirmed` or `removed`;
     defaults to `pending`). Only `confirmed` people appear in the CEO's selector.
  2. `StatusChange.actor_ref`: who made each ticket status change.
  3. `WorkItem.creator_ref`: who created each ticket.
  4. `WorkItem.assignment_history` (`AssigneeChange`: when, assignee, who made the change) and
     `WorkItem.assignee_as_of(moment)`. Completion credit uses the assignee at the moment of Done; the current
     `assignee_ref` is never used as a guess.
  5. `WorkItem.updates` (`TicketUpdate`: when, field name, who). Field contents are never stored.
  6. `PullRequest.reviews` (`Review`: when, `ReviewResult`, reviewer). Results: `approved`,
     `changes_requested`, `commented`, `dismissed`. Review comment text is never stored.
  7. `PullRequest.merged_by_ref`. A merger without a merge time is rejected.
  8. `TeamActivity.people`, with `selectable_people()` (confirmed) and `people_needing_review()` (pending),
     both sorted by name, never by activity. Duplicate person refs are rejected.
  9. `Push` (`event_id`, `pushed_at`, `project_key`, `branch`, `before_sha`, `after_sha`, `pusher_ref`) and
     `TeamActivity.pushes`. `event_id` keeps re-runs from storing the same push twice.
  10. `ReviewRequest` (`requested_at`, `reviewer_ref`, `requested_by_ref`) and `PullRequest.review_requests`
      (approved and built 2026-12-07). Every request is kept as a fact, including repeat requests to the same
      person. A request to a whole team has `reviewer_ref = None` and counts for no one.
  11. `PullRequest.is_draft` (default `False`) and `PullRequest.ready_for_review_at` (when it left draft;
      `None` = never a draft), approved and built 2026-12-07. `review_wait_started_at()` returns `None` for a
      draft, otherwise `ready_for_review_at`, otherwise `opened_at`. A ready time earlier than the opened time
      is rejected. Tests: `backend/tests/test_pull_request_review_wait.py`.
  New fields have defaults so existing code and tests keep working.    
- Tests must cover: summary counts matching the underlying records, period boundaries in the reporting
  timezone, the connection-date limit, and tenant isolation of individual records.

## Individual activity API (approved design 2026-12-01, built)

Follows the style of the Overview API (`/api/v1/teams/{team_id}/overview`). Two endpoints: the selector list loads
once, and the activity endpoint loads one person at a time (no side-by-side comparison).

- **`GET /api/v1/teams/{team_id}/people`**: the CEO's selector list.
  - **Confirmed people only**, sorted by display name.
  - Each person: `ref` and `display_name` only. **No activity numbers in the list**: names with counts beside
    them would work as a ranking.
  - Includes `meta.data_source` (`kind = "demo"` for sample data).
  - **Selector default (approved 2026-12-15):** the People page opens with a "Choose a person" placeholder and
    nobody selected. No person is preselected, so no one is put first, and no activity loads until the CEO
    chooses.
  - **Page address (approved 2026-12-15, normal practice):** the selected person and period are kept in the web
    address, for example `/people/demo-qa-1?period=30d`, so Back, refresh, bookmarks and shared links show the
    same view. `/people` alone shows the selector with nobody chosen.
  - **Default period (approved 2026-12-15):** 7 days, the same as the Overview, so totals on both pages cover
    the same dates. A missing or unknown period in the address shows 7 days, not an error page.
  - **Period when switching people (approved 2026-12-15, normal practice):** a period the CEO has chosen stays
    when they switch to another person, so people are viewed over the same dates. 7 days applies only when no
    period has been chosen yet.   
- **`GET /api/v1/teams/{team_id}/people/{person_ref}/activity?period=30d&page=1`**: one person's activity for
  one period.
  - `period`: `7d`, `14d`, `30d`, `3m`, `6m` or `12m`. The **backend** calculates the window (exact day counts,
    end date included, organization's reporting timezone; see *Historical reporting*). The frontend never
    calculates period boundaries.
  - `page`: optional, default 1. **Page size: 50 records.**
  - Response sections:
    - `meta`: data source (sample-data label), the exact window (start, end, number of days), the connection
      date, the last successful sync time, and notes (such as "History starts on…").
    - `person`: `ref` and `display_name`.
    - `summary`: commits, pushes, PRs opened, PRs merged (as author), PRs merged for others, PRs reviewed,
      tickets created, tickets completed, tickets updated, QA actions, the two review turnaround figures (see
      *Review turnaround time* below), plus outstanding tickets and work in progress. Outstanding tickets and
      work in progress are a **snapshot as of the last sync**, labelled as such, not period counts.
    - `records`: the underlying activities for the period, **newest first, one page at a time**, with
      `total_records`, `page` and `page_size`. Each record has: date and time, source (GitHub or Jira), what
      happened, the reference (commit ID, PR number or ticket key), the title, the status, and this person's
      part (for example "assigned, completed" or "moved to Done").
  - **Pagination (approved 2026-12-01, the normal dashboard pattern):** the summary plus the first page of
    records come in one response; further pages are requested with `page`. Page numbers (not cursors) are
    used because data changes only at the daily sync or a manual Sync Now, so pages do not shift while the
    CEO browses.
  - **Summary and records come from the same full record set**, using the same query and filters as the
    pages. The summary is never counted from the current page only, and never counted separately. A test
    proves each summary number equals the matching count over the full record set, and that `total_records`
    equals the full record count.
- **Counting rules:** an activity counts in a period if it happened inside the window.

  | Number | Counts |
  |---|---|
  | Commits / pushes / PRs opened | By this person, in the window |
  | PRs merged (as author) | This person's PRs merged in the window |
  | PRs merged for others | PRs this person merged, written by someone else, in the window |
  | PRs reviewed | Reviews this person submitted in the window |
  | Tickets created | Tickets this person created in the window |
  | Tickets completed | Tickets that reached Done in the window while assigned to this person |
  | Tickets updated | Different tickets where this person changed a status, an assignment or a field in the window (a ticket counts once, however many changes) |
  | QA actions | Status changes this person made into or out of the team's configured QA status(es) in the window |
  | Outstanding / work in progress | Open tickets assigned to them as of the last sync (a snapshot, not a period count) |

- **Activity records (approved 2026-12-07):** the evidence behind every summary number, built in
  `backend/app/services/person_activity.py`.
  - **One record per event per person.** If a person had several parts in one event, the parts are combined on
    one record (for example "assigned, completed, moved to Done"). One event can appear on several profiles,
    each showing that person's parts.
  - **Nine kinds.** GitHub: `commit` (author), `push` (pushed), `pr_opened` (author), `pr_merged` (author
    and/or merged), `pr_review` (reviewer; status = review result). Jira: `ticket_created` (created),
    `ticket_status_changed` (the person who moved it, and the assignee at that moment if it reached Done:
    "assigned, completed"), `ticket_reassigned` (reassigned), `ticket_field_updated` (updated *field name*).
  - Commit records show the short commit ID and project. Commit messages are never stored.
  - A ticket's first history entry is its creation (`ticket_created`), not a status change.
  - **QA actions** are status-change records this person made into or out of In QA (`WorkStatus.IN_QA` is the
    team's configured QA mapping).
  - Unknown people (`None`) are never guessed: an event with no known actor creates no record for that role.
  - **Tickets completed** and **tickets updated** count different tickets. A ticket completed twice shows two
    records but counts once.
  - An assignment made at the moment a ticket is created is part of creating it, not a `ticket_reassigned`
    record. A status "change" to the status a ticket already had is not a move and creates no record.
  - Built and tested 2026-12-08 in `backend/app/services/person_activity.py`: `build_records()` (all nine
    kinds, newest first, ties broken by kind and reference so pages are stable), `records_in_window()` (start
    included, end excluded), `summarize()` (the ten period numbers), `paginate()` (50 per page; a page past the
    end is empty but keeps the total; page numbers start at 1) and `current_work()` (open tickets assigned to the
    person now, most urgent first, with outstanding and work-in-progress counted from that list). Tests:
    `backend/tests/test_person_activity_*.py` and `backend/tests/test_activity_record.py`.  
    

- **Errors:**

  | Situation | Response |
  |---|---|
  | Unknown team | 404, the same as the Overview |
  | Unknown person, or a person who is pending or removed | 404. Only confirmed people can be viewed, so a removed person's profile cannot be opened by typing its URL. A person in another team is also 404, so their existence is not revealed |
  | Unknown period code, or a page number below 1 | 422 (approved 2026-12-14): FastAPI's automatic parameter check, the same as the Overview. The message lists the valid codes |

- **Review turnaround time (approved 2026-12-07):** two separate figures, each clearly labelled.
  - **Waiting time for review on their PRs:** for each PR this person authored, the time from when it became
    **ready for review** (opened as a non-draft, or switched from draft to ready) to the **first review by
    someone other than the author**.
  - **Time to give a review when asked:** for each review request made to this person, the time from the
    **request** to this person's **first review** of that PR.
  - A PR or request counts in a period if its first review happened inside the window.
  - Show the **median** and the **number of PRs or requests it is based on** (for example, "median 26 h, from
    8 PRs").
  - If nothing qualifies in the period, show "No data for this period", never 0.
  - Facts only: no colours, no "good" or "slow" labels and no team comparison.
  - **Domain-model addition (approved and built 2026-12-07):** see items 10 and 11 in *Individual employee
    activity reporting*. Waiting time starts at `PullRequest.review_wait_started_at()`. "Time to give a review
    when asked" measures from the **first** request to that person on that PR.
  - **PRs still waiting for a first review (approved 2026-12-07):** they have no end time, so they are not in
    the median. Show them next to it as a plain fact, a snapshot as of the last sync: the number of this
    person's open, ready-for-review PRs with no review from anyone else yet, and how long the oldest has
    waited (for example, "2 PRs still waiting for a first review (oldest: 5 days)"). Draft PRs are not
    counted, because they are not waiting for anyone.
  - **Detail rules (approved 2026-12-17, normal practice):** every review result counts as a review
    (approved, changes requested, commented, dismissed); only reviews at or after the start time end a wait
    (the ready-for-review time, or the first request to that person); reviews with an unknown reviewer are
    skipped, never guessed. Calculated from `PullRequest.reviews`, not the Overview's `first_review_at`.
  - **Built and tested 2026-12-17** in `backend/app/services/review_turnaround.py`: `wait_for_first_review()`,
    `time_to_review_when_asked()`, `median_figure()`, `review_turnaround()` (one person, one period, start
    included and end excluded) and `still_waiting()` (snapshot as of the last sync). Tests:
    `backend/tests/test_review_turnaround.py` and `backend/tests/test_demo_review_requests.py`.
  - **In the API (built 2026-12-26):** a `review_turnaround` section in the person-activity response, beside
    `current_work`: `waiting_for_review` and `giving_reviews` (each `median_hours`, `null` when no data, and
    `count`) and `still_waiting` (`count`, `oldest_wait_hours`). It uses the same window as the records
    (`window.start_utc` / `window.end_utc`). Tests: `backend/tests/test_people_api_review_turnaround.py`.
  - **On the People page (built 2026-12-26):** a "Review turnaround · GitHub" section under the ten tiles,
    in the same plain tile style: each median shown with its count ("10.4 h · Median, from 20 PRs"), "No data
    for this period" when nothing qualified, and the still-waiting count with the oldest wait "as of the last
    sync". Component: `frontend/components/people/ReviewTurnaroundPanel.tsx`.   

## Dashboard page structure (approved 2026-12-07, built together with build step 6)

Normal dashboard practice: the landing page summarizes; details are one click away. This follows PRD 3.1
(Overview as landing page; Developer profiles, QA view and Team health signals one click away) and PRD 11
(the director sees the overview in under 10 seconds).

- **Top menu:** Overview · People · Work · QA. *Team health* is added when Slack team-level signals are built.
- **Overview (landing page):** five blocks, nothing else:
  1. Title, period buttons, and **one line** of data status (last sync and history start; full sync details
     on hover).
  2. The six headline figure cards. **Each card is clickable** and opens the page with the evidence behind it.
  3. The team activity chart. Days without data stay visible and empty, never hidden.
  4. The **top 3** team-level blockers and risks (highest severity first) with a "See all" link.
  5. The "Evidence, not judgment" footer.
- **Same period buttons on every page (approved 2026-12-07):** 7d, 14d, 30d, 3m, 6m and 12m, using the
  exact day counts in *Historical reporting*. The Overview also keeps **Custom**. The Overview's former
  "1 month" becomes "30 days", and "3 months" is added, so totals on different pages always cover the
  same dates.
- **One date calculation for every page (approved 2026-12-26, normal practice):** the Overview API also
  accepts `?period=7d|14d|30d|3m|6m|12m`, resolved by the same backend function as the People page
  (`resolve_period`). Overview, Work and QA send period codes; only **Custom** sends `start`/`end`. The
  frontend never calculates period boundaries. The chosen period is kept in each page's web address.  
- **People:** the individual activity view (see *Individual activity API*).
- **Work:** completed and outstanding work, and active projects with work in progress (moved from the Overview).
- **QA:** QA activity and testing status, its chart, and work waiting in QA (moved from the Overview).
- Moving a section changes where it is shown, not how it is calculated. No figure, rule or label changes.
- **Ticket status pills (approved 2026-12-16, normal practice as in Jira):** one shared `StatusPill`
  (`components/ui/StatusPill.tsx`) on every page. To do is plain grey; In progress and In review are blue; In QA
  is orange; Done is green; Blocked is red and bold, so it stands out most. Colours use the `--pill-…` variables,
  with light and dark values. Status colours describe a ticket's place in the workflow, never a person.
- **Build order for the individual view (approved 2026-12-07, normal "thin end-to-end version first"
  practice):** period window → one person's records and summary → API endpoints → frontend (menu, page
  structure, People page) → then review turnaround figures and the sample data they need.

## Sample/demo data (approved for the client preview)

- The CEO Overview preview uses **generated sample data** (`backend/app/repositories/demo.py`).
- Sample data must **always be labelled as sample data** in the API response (`meta.data_source.kind = "demo"`)
  and in the UI (a persistent banner). Never present it as real GitHub, Jira or employee activity.
- Sample data uses fictional projects and `DEMO-` item keys. It contains no real people. The Overview exposes no
  individual identifiers.
- **Fictional sample people (approved 2026-11-19)** may be used for the individual activity view preview:
  - Names are clearly fictional placeholders, such as "Demo Developer 1" and "Demo QA 1".
  - Account references use `demo-` placeholders (for example, `demo-dev-1`). Never use real names, GitHub
    logins, Jira accounts or email addresses.
  - The sample-data banner and `meta.data_source.kind = "demo"` apply to the individual activity view too.
- **Sample team and who-did-what (built 2026-11-30):** 5 developers (`demo-dev-1`…`5`) and 2 QA engineers
  (`demo-qa-1`, `demo-qa-2`), all confirmed. Sample-only simulation rules: bugs are created by QA, stories and tasks
  by developers; each ticket is assigned to its owning developer at creation; leaving QA (passing or returning work)
  is done by the ticket's QA engineer, every other status change by the owner; each reviewed PR has one review by a
  developer other than the author, who also merges it; one push per person, per project, per local day; 0–2 field
  updates per ticket by the owner or creator. These are sample-data rules, not product rules.
- **Sample review requests and drafts (approved 2026-12-17):** every PR gets one review request from its
    author to one other developer (the reviewer, before the review; or, if not reviewed yet, a random other
    developer a few hours after it became ready). About 1 in 5 PRs start as drafts and become ready before
    their first review; no PR is still a draft at the sync, so the Overview and People pages agree. These use
    a third generator, `review_rng` (`DEMO_REVIEW_SEED`), so the Overview and existing who-did-what never shift.
- **QA assignments in the sample (decided 2026-12-26):** tickets stay assigned to their developer while in QA, so
  developers keep completion credit and Demo QA 1 and 2 show no current work. Their QA work shows in the
  "Moves into or out of QA" tile and their activity records. Real Jira data will show each company's own practice.     
- **Keep the original sample sequence stable.** All who-did-what choices use the separate `people_rng`
    (`DEMO_PEOPLE_SEED`). Never add calls to the original `rng`, and never change the number of developers in
    `_PERSON_REFS`: either would change every Overview figure and break its fixtures.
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

**Built so far (all on sample data):** CEO Overview Dashboard (FastAPI endpoint + Next.js page); the People API
and People page (selector, person/period/page in the address, exact dates, sync status, ten summary tiles,
current work, paginated activity records); shared menu, sample-data banner, sync status and status pills; the
review turnaround calculations and their sample data (backend only, not yet in the API or page). There is no
Slack integration, AI, external API connection, authentication or database.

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
  Also built: the people and person-activity endpoints (see *Individual activity API*).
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

## Jira bug lifecycle (approved 2026-12-17, built in the Jira ingestion step)

Normal practice in engineering analytics: map each company's statuses to groups for counting, but show the
company's own status names.

- **Real status names:** store each ticket's actual Jira status name (for example Open, In Progress, Resolved,
  Reopened, Closed, Rejected) beside its FlowCandor group. Tables show the real name; calculations use the group.
- **A seventh group, "Won't do":** for statuses such as Rejected, Declined or Out of scope, and for the
  resolutions Won't Fix, Duplicate and Cannot Reproduce (mapped per team at onboarding, never hard-coded).
  "Won't do" tickets are not counted as completed and not counted as open, but still appear in activity records.
- **Completed means work done:** "Tickets completed" counts only tickets reaching Done with a resolution the team
  maps as completed work (for example Fixed or Done). Requires storing the Jira Resolution field (domain-model
  addition, designed with the product owner first). Note: Resolution exists only in company-managed Jira projects.
- **Reopened:** a move from Done back to an open status. Shown as a team-level figure on the QA page, never as a
  per-person count.
- **QA page (team level):** bugs raised, bugs fixed, bugs reopened and bugs rejected in the period.
- **QA person's People page:** a factual list of the bugs they raised, each with its current real status and
  since when. **No per-person bug-count tiles** (such as "bugs reopened by this tester"): bug counts per tester
  are a known harmful practice that rewards volume over quality, and would work as a rating.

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
14. **Who appears in the individual activity selector.** *Partly answered:* automatic discovery plus admin
    confirmation; only confirmed team members appear in the CEO's selector (approved 2026-11-19; see
    *Individual employee activity reporting*). Still open:
    (a) Should FlowCandor suggest GitHub–Jira account matches (for example, by email address), or does the
    admin always link accounts by hand?
    (b) Should likely bots be flagged automatically? If so, how?
    (c) Is activity from people who are not yet confirmed still stored (so that a person confirmed later shows
    their earlier history), or is it discarded? How does this fit the transparency notice (PRD Section 6)?
    (d) How is a confirmed person who uses only one tool (GitHub but not Jira, or the reverse) shown?
15. **Review turnaround time.** *Answered 2026-12-07:* see *Review turnaround time* in *Individual activity API*.
16. **PRs closed without merging.** `PullRequest` records `merged_at` but not a close time, so on real GitHub
    data an abandoned PR would count as "still waiting for a first review" forever. Normal fix: add
    `closed_at` to the domain model. Decide before the real GitHub ingestion step; the sample data has no
    abandoned PRs.  
