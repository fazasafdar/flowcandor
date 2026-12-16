// Mirrors backend/app/api/schemas.py. Team-level only: no person identifiers, scores or rankings.

export type WorkStatus = "to_do" | "in_progress" | "in_review" | "in_qa" | "blocked" | "done";
export type ItemType = "story" | "bug" | "task";
export type Granularity = "day" | "week" | "month";
export type Severity = "high" | "medium";
export type RiskCategory =
  | "blocked_item"
  | "pr_awaiting_review"
  | "qa_queue_aging"
  | "target_date_passed"
  | "repeated_qa_returns";

export interface DataSource {
  kind: "demo" | "live";
  label: string;
  disclaimer: string;
}

export interface AvailableRange {
  earliest: string;
  latest: string;
  connected_on: string;
  history_limit_months: number;
}

export interface AppliedRange {
  start: string;
  end: string;
  days: number;
  adjusted: boolean;
  notes: string[];
}

export interface OverviewMeta {
  organization_name: string;
  team_id: string;
  team_name: string;
  timezone: string;
  data_source: DataSource;
  available_range: AvailableRange;
  applied_range: AppliedRange;
  last_successful_sync_at: string;
  generated_at: string;
}

export interface ActivitySummary {
  commits: number;
  pull_requests_opened: number;
  pull_requests_merged: number;
  first_reviews: number;
  median_hours_to_first_review: number | null;
  items_created: number;
  items_completed: number;
}

export interface ActivityBucket {
  start: string;
  end: string;
  commits: number;
  pull_requests_opened: number;
  pull_requests_merged: number;
  items_created: number;
  items_completed: number;
  bugs_raised: number;
  bugs_closed: number;
  qa_passed: number;
  qa_returned: number;
}

export interface WorkItemSummary {
  key: string;
  title: string;
  item_type: ItemType;
  status: WorkStatus;
  status_label: string;
  days_in_status: number;
  project_key: string;
  project_name: string;
}

export interface ProjectSummary {
  key: string;
  name: string;
  target_date: string | null;
  total_items: number;
  done_items: number;
  percent_complete: number;
  to_do: number;
  in_progress: number;
  blocked: number;
  open_pull_requests: number;
  completed_in_range: number;
  flags: { code: "target_date_passed" | "due_soon" | "has_blocked_items"; label: string }[];
  open_items: WorkItemSummary[];
}

export interface RiskItem {
  id: string;
  category: RiskCategory;
  category_label: string;
  severity: Severity;
  title: string;
  detail: string;
  project_name: string;
  age_days: number | null;
  rule: string;
}

export interface QASummary {
  entered_qa: number;
  passed: number;
  returned: number;
  median_days_in_qa: number | null;
  bugs_raised: number;
  bugs_closed: number;
  in_queue: number;
  oldest_in_queue_days: number | null;
  queue: WorkItemSummary[];
}

export interface OverviewResponse {
  meta: OverviewMeta;
  is_quiet_period: boolean;
  summary: ActivitySummary;
  series: { granularity: Granularity; buckets: ActivityBucket[] };
  work: {
    completed_total: number;
    completed_by_type: { item_type: ItemType; label: string; count: number }[];
    outstanding_total: number;
    outstanding_by_status: { status: WorkStatus; label: string; count: number }[];
    as_of: string;
  };
  projects: ProjectSummary[];
  risks: RiskItem[];
  qa: QASummary;
}

export interface DateRange {
  start: string; // YYYY-MM-DD, organization's reporting timezone
  end: string;
}
