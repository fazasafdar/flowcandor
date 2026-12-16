# FlowCandor — Product Scope & Technical Plan

*Web dashboard + daily digest for evidence-based visibility into remote engineering teams*
*Version 4 — November 2026*

> **Conversion note (not part of the original document):** This file is a Markdown conversion of
> `FlowCandor_Product_Scope_and_Technical_Plan_v4.docx` in the project root. The Word document remains
> the authoritative source; if this file and the Word document ever differ, the Word document wins.
> Wording, headings, tables and figures in Sections 1–12 are reproduced as written. List-style paragraphs
> in the original are rendered here as Markdown bullet lists. **Section 13 is an addendum** that is not in
> the Word document. It records decisions the product owner approved after v4. Unresolved points are
> tracked as open questions in `CLAUDE.md`.

---

## 1. Executive Summary

FlowCandor is a SaaS product that gives a director evidence-based visibility into a remote engineering team without surveillance. It connects to the tools the team already uses — GitHub, Jira and Slack — through their official APIs, and presents the result two ways: a web dashboard the director opens on demand, and a daily digest pushed to Slack each morning.

The primary user is a director (or CEO) overseeing remote developers and a QA team. A key use case: when a manager claims a developer is missing targets, the director opens FlowCandor and sees the developer's factual output — commits, pull requests, review turnaround, tickets completed — to confirm or refute the claim.

Individual views show factual activity only. FlowCandor never generates performance scores, never ranks people, and never displays Slack message content.

Slack analysis is limited to team-level escalation signals (e.g., "elevated tension in #backend around topic Y"). The system suggests checking in; it never accuses individuals.

The MVP targets one team (a director with 5 developers plus QA). The data model is multi-tenant from day one so multiple teams and organizations can be added later.

Feasibility: HIGH. All three integrations use established, well-documented APIs.

## 2. Target Scenario & Users

| Role | Who they are | What they need from FlowCandor |
|---|---|---|
| Director / CEO (primary user) | Owns delivery outcomes, not close to day-to-day work | Open the dashboard, see what shipped, what is blocked, and whether reports from middle management match reality |
| Developers (observed, not users) | 5 remote engineers | Nothing to install, nothing to learn. Their existing GitHub/Jira/Slack activity feeds the system automatically |
| QA team (observed, not users) | Remote QA engineers | QA activity is visible through Jira ticket transitions and test-related status changes |
| Managers (secondary user, later) | Team leads between director and developers | Same evidence base as the director, reducing reliance on subjective status reports |

Current toolset assumed in scope: GitHub (code), Jira (tickets and sprints), Slack (communication). Additional tools can be added later through the same integration pattern.

## 3. What FlowCandor Delivers

### 3.1 Web Dashboard (on-demand view)

The director opens the dashboard and lands on the overview. Three further views are one click away.

| View | What it shows | Data source |
|---|---|---|
| Overview (landing page) | Code pushed and PRs merged today/this week; sprint status from Jira (items done, in progress, blocked); critical discussions and deadlines mentioned in Slack, surfaced as plain-language items | GitHub, Jira, Slack |
| Developer profile (by name) | Factual activity for each developer: commits, PRs opened/merged, review turnaround time, tickets completed, current work in progress. No scores, no rankings — evidence only | GitHub, Jira |
| QA view | QA activity: tickets moved through QA/test statuses, bugs raised vs closed, test-related bottlenecks waiting on QA | Jira (GitHub later) |
| Team health signals | Team-level escalation indicators: unusual thread volume spikes, threads with sustained negative sentiment, review disputes open for longer than normal. Reported per channel/topic, never per person; message content is never displayed | Slack |

### 3.2 Daily Digest (morning push)

A concise Slack message each morning summarizing the same verified facts: "3 tickets completed — 6 PRs merged — 2 features passed QA — Checkout flow has been waiting for review for 3 days — deadline for the billing migration mentioned in #backend yesterday." The digest complements the dashboard: it pushes the summary to the director; the dashboard is there when they want to dig in.

### 3.3 Admin Onboarding

A simple setup flow where the director (or an admin) connects the GitHub organization, Jira project and Slack workspace with minimum-permission tokens, and configures the reporting timezone and digest schedule.

## 4. Data Collection Approach

Decision (recorded 2026-10-22, confirmed 2026-11-02): FlowCandor collects data exclusively through the official APIs of GitHub, Jira and Slack. An alternative proposal — a browser extension installed on employee machines — was evaluated and rejected:

- A browser extension measures presence (time on websites), not output. The APIs measure actual work: commits, PRs, ticket transitions.
- Extensions can capture personal browsing and credentials, creating legal and trust exposure; API access is limited to work data employees already know exists in those systems.
- Extensions are fragile (browser updates, IT blocking) and are perceived as surveillance; transparent API-based collection is defensible to employees, works councils and clients.

Common data schema: every ingested event is normalized to team → person → source tool → activity type → timestamp → metric, so new tools plug into the same dashboard without redesign.

## 5. Recommended Technical Stack

| Layer | Recommendation | Reason |
|---|---|---|
| Backend | Python + FastAPI | Strong integration ecosystem, clean API architecture |
| Database | PostgreSQL (Supabase managed) | Managed, low-cost start; every table carries a team_id from day one for future multi-tenancy |
| Frontend | React + Next.js | Dashboard with server-side rendering; standard hiring pool |
| Charts | Recharts | Simple, React-native charting for the dashboard |
| GitHub | GitHub REST API | PRs, commits, reviews, authors, timing |
| Jira | Jira Cloud REST API | Tickets, sprints, workflow transitions (QA/Done mapping configurable per team) |
| Slack | Slack Web API | Digest delivery; activity metadata and aggregate signals only |
| AI | OpenAI API (low-cost model) | Language layer only: rewrites verified facts into plain business language and detects discussion topics. AI never calculates the numbers and never rates individuals |
| Scheduling | Render Cron Jobs | Ingestion and digest scheduling without a dedicated scheduler server |
| Hosting | Render | Suitable for a lightweight Python backend plus Next.js frontend |
| Testing | pytest + React Testing Library | Integration, metric and UI tests |

## 6. Privacy, Trust & Compliance Principles

These principles are product requirements, not marketing language. They are what makes FlowCandor sellable to directors and defensible to employees.

- Evidence, not judgment: the system shows facts (commits, PRs, tickets). It never produces performance scores, ratings or leaderboards for individuals.
- No surveillance mechanics: no screenshots, no keystroke or mouse tracking, no browser extensions, no always-on monitoring agents.
- Slack content is never displayed in the dashboard. Slack contributes metadata and aggregate team-level signals only (message counts, thread activity, sentiment aggregates by channel/topic).
- Escalation signals are advisory: they say "check in with the team", never "Employee X is in conflict with Employee Y".
- Transparency: the onboarding flow generates a plain-language notice listing exactly what is collected, which the company is encouraged to share with the team.
- Data protection: least-privilege API tokens, encrypted secret storage, no credentials in logs or source control, raw source responses retained for auditability.
- Multi-tenant isolation: every record belongs to a team/organization; cross-tenant access is impossible by construction (enforced at the data layer), even though the MVP serves one team.

## 7. Phased Scope

| Phase | Included | Explicitly excluded |
|---|---|---|
| MVP (this document) | GitHub + Jira ingestion; dashboard (overview, developer profiles, QA view); team-level Slack escalation signals; daily Slack digest; admin onboarding; one team | AI performance scoring; Slack content display; multi-team UI; mobile app |
| Phase 2 | Weekly trends and sprint-comparison reports; digest personalization; GitHub Actions / CI-CD analytics; TestRail or Zephyr for richer QA data; manager role | — |
| Future | Multiple teams and organizations (data model is already multi-tenant-ready); additional integrations (GitLab, Azure DevOps, Asana, Linear); mobile app; public API | — |

## 8. Delivery Timeline

| Phase | Weeks | Key deliverable |
|---|---|---|
| 1. Foundation | Week 1 | Architecture, repo, environments, multi-tenant-ready database schema, logging, secret management |
| 2. GitHub | Week 2–3 | Commit/PR/review ingestion and event storage |
| 3. Jira | Week 4–5 | Ticket, sprint and QA-status ingestion with configurable status mapping |
| 4. Metrics backend | Week 6–7 | Verified metrics: output counts, review turnaround, sprint progress, bottleneck detection |
| 5. Dashboard frontend | Week 8–10 | Overview, developer profiles, QA view, team health signals |
| 6. Slack digest + escalation signals | Week 11 | Automated morning digest; team-level escalation detection |
| 7. Hardening + UAT | Week 12 | Security review, edge cases, 7-day reliability check against a real team |

Overall estimate: approximately 10–12 weeks for an MVP usable by a real team of 5 developers plus QA.

## 9. Cost Estimate

### 9.1 Build / development budget

| Item | Estimate | Notes |
|---|---|---|
| Python, FastAPI, React, pytest | $0 | Open-source |
| GitHub / Jira / Slack APIs | $0 API usage | Within existing SaaS subscriptions |
| Supabase | $0 initially | Free tier sufficient for development |
| AI API | ~$5–$10 development budget | Low-volume summarization only |
| Build/testing reserve | ~$25–$50 total | Buffer for deployment and API testing |

### 9.2 Production operating cost (one team)

Approximately $20–$60/month: Render backend + frontend hosting ~$10–$25; Supabase free or paid tier depending on requirements; AI ~$1–$10 for a small team; domain ~$1–3/month. Client SaaS subscriptions are separate business costs.

### 9.3 Domain

flowcandor.com has been registered (2026-11-02) and is managed in Cloudflare. The name FlowCandor was selected after checking roughly 150 candidates against the live .com registry and searching for colliding products; none were found. "Candor" reflects the product's core principle — evidence, not judgment. Before public launch: secure matching social handles (@flowcandor), optionally register defensive TLDs (flowcandor.io/.dev/.app), and run a formal trademark search.

## 10. Main Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Jira workflows differ per company | Medium | Configurable status mapping (QA/Done defined per team at onboarding) |
| Escalation-signal false positives (sarcasm and heated debate read as conflict) | High | Team-level signals only, no person-to-person flags; advisory wording ("check in"), human judgment required; sentiment thresholds tunable per team |
| Individual activity profiles misread as performance ratings | High | No scores or rankings anywhere in the UI; onboarding notice; consistent "evidence, not judgment" framing in sales and docs |
| Slack consent / legal exposure | High | Metadata and aggregates only; no message content stored beyond topic labels; transparency notice; works-council review where required |
| Incorrect counts destroy director trust | High | Database/SQL owns facts; spot-check against GitHub/Jira; raw source data retained for audit |
| AI hallucination | High | AI receives aggregated facts only; automated validation tests; safe fallback to non-AI digest |
| API rate limits / outages | Medium | Centralized retry, backoff and graceful degradation; digest still sent with a warning |
| Duplicate ingestion | Medium | Idempotent event storage with external event IDs |
| Timezone ambiguity | Medium | Team timezone stored; "yesterday" and sprint boundaries computed from it |
| Credential exposure | High | Least-privilege tokens, encrypted secret storage, no token logging |
| Scope creep toward surveillance features | High | Privacy principles in Section 6 are binding product requirements; feature requests reviewed against them |

## 11. Definition of Success

- A real team (5 developers + QA) can be connected in about 10 minutes via the onboarding flow.
- The director opens the dashboard and sees yesterday's overview in under 10 seconds.
- Developer profile numbers match GitHub/Jira when spot-checked during acceptance testing.
- The digest arrives every scheduled morning without manual intervention.
- A simulated "developer underperforming" report can be confirmed or refuted from the developer profile view — this is the core acceptance test for the product's main use case.
- Quiet days are reported honestly; temporary GitHub/Jira failures produce a visible warning, not silent data loss.
- AI failures never stop the core dashboard or digest.
- 7 consecutive days of reliable operation before MVP sign-off.

## 12. Overall Feasibility & Next Steps

Feasibility: HIGH. The product is built entirely on established APIs and standard web technology. The main engineering challenge is the accuracy and reliability of the GitHub/Jira data pipeline, not the AI. Recommended principle: "The database owns the facts; AI writes the sentences — and AI never judges people."

Next steps:

- Confirm this scope (this document) with all stakeholders, including the intern.
- Secure the @flowcandor social handles and optionally register defensive TLDs (flowcandor.io/.dev/.app); run a formal trademark check for FlowCandor.
- Identify the pilot team's GitHub organization, Jira project/workflow, Slack workspace, reporting timezone, and obtain minimum-permission API tokens.
- Begin Phase 1 (foundation) — in particular the multi-tenant-ready schema, since retrofitting it later is expensive.

---

## 13. Addendum — Decisions Approved After v4

> **Not part of the original Word document.** Recorded 2026-11-10 from decisions approved by the product owner;
> Sections 13.4 and 13.5 updated 2026-11-12; Section 13.5 updated again 2026-11-19 and 2026-11-20.
> Sections 1–12 above are unchanged. Where an item below changes or narrows Sections 1–12, the item below is
> the product owner's later decision. Points that are still unresolved are listed as open questions in `CLAUDE.md`.

### 13.1 Organization and team structure

- The MVP serves **one organization with one team**.
- The database design must **support multiple teams per organization in the future**. Every table still carries a
  `team_id` from day one (Sections 5 and 6).

### 13.2 Organization reporting timezone

- Each organization selects **one reporting timezone** during onboarding.
- The timezone must be a **valid IANA timezone identifier**, such as `Asia/Karachi`, `Europe/London` or `America/New_York`.
- All daily reporting schedules follow the organization's reporting timezone. Employee locations and individual
  timezones do not create separate reporting schedules.
- Daylight-saving changes are handled automatically.
- Timestamps are stored internally in UTC and displayed in the organization's reporting timezone.

### 13.3 Daily synchronization

- GitHub and Jira are synchronized **once daily**, starting at **5:00 AM** in the organization's reporting timezone.
- Permitted Slack information is processed as part of the daily reporting cycle.
- Dashboard readiness target: **6:00 AM**. Daily Slack digest delivery target: **6:00 AM**, after a successful synchronization.
- Synchronization is **incremental, based on the last successful sync timestamp**, so activity is not missed after a
  failed or delayed synchronization.
- No automatic 30-minute polling and no webhooks in the MVP.
- A manual **Sync Now** option is available to administrators only.
- Sync status, failures and the last successful sync are logged.

### 13.4 Historical reporting

- Historical dashboard activity is available for **up to 12 months**.
- History **grows from the date of connection**. There is **no initial 12-month historical import**.
- The CEO can review previous days and compare periods such as 7 days, 14 days, one month and six months.
- **Individual activity history is an MVP requirement** (approved 2026-11-12). The individual activity view
  (Section 13.5) can be filtered by these periods: **last 7 days, last 14 days, last 30 days, last 3 months,
  last 6 months and last 12 months**. Period boundaries are calculated in the organization's reporting
  timezone (Section 13.2).
  - Every period counts an **exact number of days**: 7, 14, 30, 90 (3 months), 180 (6 months) and
    365 (12 months).
  - The count includes the end date. For example, on 12 November, "last 3 months" (90 days) is 15 August to
    12 November.
- If a selected period starts before the connection date, the view shows data from the connection date only and
  states that date clearly. It never suggests that activity before the connection date was zero.
- Filtering individual activity by these periods is **not** the Phase 2 item "weekly trends and
  sprint-comparison reports" (Section 7). It stays in the MVP.

### 13.5 Individual activity records

- **MVP requirement** (approved 2026-11-12). The individual activity view extends the "Developer profile" view
  in Section 3.1. It keeps the items listed there (including review turnaround time and current work in
  progress) and adds the items below.
- The CEO/director can select any individual developer, project-team member or QA team member and view their
  factual GitHub and Jira activity (approved 2026-11-19 for who appears):
  - Each sync finds everyone with GitHub or Jira activity in the team's connected GitHub organization or
    Jira project.
  - The admin confirms which of those people are team members, during onboarding and later. Only confirmed team
    members appear in the CEO's selector.
  - People found later who are not yet confirmed are shown to the admin for review.
  - The admin can exclude automated accounts (bots) and people who are not on the team, and links each confirmed
    person's GitHub and Jira accounts.
  - Removing a person (approved 2026-11-20) only hides them from the CEO's selector. Their past activity
    records are kept, team totals for earlier periods stay unchanged, and the removal can be undone.  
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
  - QA-related tasks and activity, based on the team's configured QA/Done status mapping (Section 10).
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
- For the selected period (Section 13.4), the view shows both **numerical summaries** and the **actual
  underlying activity records** the summaries are counted from.
- All numbers are calculated by the backend/database, not by AI (Sections 5 and 12).
- **Fairness and privacy:**
  - Factual activity only.
  - No employee performance scores, rankings, ratings or leaderboards (restates Sections 1, 3.1 and 6).
  - AI is never used to judge employee performance (Sections 6 and 7).
  - Individual reporting covers GitHub and Jira only. Slack is never used for individual reporting, and Slack
    reporting stays team-level only (Sections 6 and 13.6).

### 13.6 Slack operational intelligence

- Slack analysis provides **team-level operational intelligence**, using **organization-defined keywords combined with
  contextual discovery**.
- Relevant Slack content may be **processed temporarily**. Raw Slack message text is **never stored permanently**.
- Only approved discussion topic labels, team-level aggregate activity and approved team-level signals are stored.
  These Slack-derived reports are retained for 12 months.
- No individual employee sentiment or performance reports are generated from Slack.
- **Pending decision:** processing Slack message content with an external AI service (such as the OpenAI API) is
  **not approved**. It remains pending a product-owner decision.

### 13.7 Privacy and security

- All restrictions in Section 6 remain in force, as does the credential handling in Section 10.

### 13.8 First development module

- The first client-preview module is the **CEO Overview Dashboard** (authorized 2026-11-10). It runs on clearly
  labelled sample data and is never presented as real GitHub, Jira or employee activity.
