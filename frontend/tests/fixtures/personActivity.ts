import type { PersonActivityResponse, PersonSummary } from "../../lib/peopleTypes";

/** Every number is different, so a test can tell if a number ends up under the wrong label. */
export const SUMMARY: PersonSummary = {
  commits: 128,
  pushes: 38,
  prs_opened: 19,
  prs_merged_as_author: 16,
  prs_merged_for_others: 15,
  reviews_submitted: 14,
  tickets_created: 8,
  tickets_completed: 17,
  tickets_updated: 22,
  qa_actions: 6,
};

export function activityResponse(summary: PersonSummary = SUMMARY): PersonActivityResponse {
  return {
    meta: {
      team_id: "demo-team",
      timezone: "Asia/Karachi",
      data_source: { kind: "demo", label: "Sample data", disclaimer: "Generated sample data." },
      period: "30d",
      available_range: { earliest: "2026-05-28", latest: "2026-12-14", connected_on: "2026-05-28", history_limit_months: 12 },
      applied_range: { start: "2026-11-15", end: "2026-12-14", days: 30, adjusted: false, notes: [] },
      last_successful_sync_at: "2026-12-14T05:00:00+05:00",
      generated_at: "2026-12-14T05:00:00+05:00",
    },
    person: { ref: "demo-qa-1", display_name: "Demo QA 1" },
    summary,
    current_work: { as_of: "2026-12-14T05:00:00+05:00", outstanding_tickets: 0, work_in_progress: 0, open_tickets: [] },
    review_turnaround: {
      waiting_for_review: { median_hours: 26, count: 8 },
      giving_reviews: { median_hours: 5.5, count: 6 },
      still_waiting: { count: 2, oldest_wait_hours: 120 },
    },
    records: { page: 1, page_size: 50, total_records: 0, total_pages: 1, items: [] },
  };
}