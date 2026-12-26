// Mirrors backend/app/api/people_schemas.py. The selector list carries names only: no activity numbers.

import type { AppliedRange, AvailableRange, DataSource, WorkStatus } from "./types";

/** The approved period codes. The backend works out the exact dates for each one. */
export type PeriodCode = "7d" | "14d" | "30d" | "3m" | "6m" | "12m";

export interface PersonOption {
  ref: string;
  display_name: string;
}

export interface PeopleMeta {
  team_id: string;
  team_name: string;
  data_source: DataSource;
}

export interface PeopleResponse {
  meta: PeopleMeta;
  people: PersonOption[]; // confirmed people only, sorted by name
}

export interface PersonActivityMeta {
  team_id: string;
  timezone: string;
  data_source: DataSource;
  period: PeriodCode;
  available_range: AvailableRange;
  applied_range: AppliedRange; // the exact window, with notes such as "History starts on…"
  last_successful_sync_at: string;
  generated_at: string;
}

/** Counts for the period, all counted from the same records the backend lists. */
export interface PersonSummary {
  commits: number;
  pushes: number;
  prs_opened: number;
  prs_merged_as_author: number;
  prs_merged_for_others: number;
  reviews_submitted: number;
  tickets_created: number;
  tickets_completed: number;
  tickets_updated: number;
  qa_actions: number;
}

export interface OpenTicketItem {
  key: string;
  title: string;
  project_key: string;
  status: WorkStatus;
  status_label: string;
  in_status_since: string | null;
}

/** A snapshot as of the last successful sync, not a period count. */
export interface CurrentWorkSummary {
  as_of: string;
  outstanding_tickets: number;
  work_in_progress: number;
  open_tickets: OpenTicketItem[];
}

/** What happened. Mirrors RecordKind in backend/app/services/person_activity.py. */
export type RecordKind =
  | "commit"
  | "push"
  | "pr_opened"
  | "pr_merged"
  | "pr_review"
  | "ticket_created"
  | "ticket_status_changed"
  | "ticket_reassigned"
  | "ticket_field_updated";

export interface ActivityRecordItem {
  occurred_at: string;
  source: "github" | "jira";
  kind: RecordKind;
  reference: string;
  title: string;
  project_key: string;
  status: string | null;
  person_part: string;
}

export interface RecordsPage {
  page: number;
  page_size: number;
  total_records: number;
  total_pages: number;
  items: ActivityRecordItem[]; // newest first
}

/** A median in hours and how many PRs or requests it is based on. null = "No data for this period". */
export interface MedianFigure {
  median_hours: number | null;
  count: number;
}

/** Snapshot as of the last sync: this person's ready PRs with no review from anyone else yet. */
export interface StillWaiting {
  count: number;
  oldest_wait_hours: number | null;
}

export interface ReviewTurnaround {
  waiting_for_review: MedianFigure;
  giving_reviews: MedianFigure;
  still_waiting: StillWaiting;
}

export interface PersonActivityResponse {
  meta: PersonActivityMeta;
  person: PersonOption;
  summary: PersonSummary;
  current_work: CurrentWorkSummary;
  review_turnaround: ReviewTurnaround;
  records: RecordsPage;
}