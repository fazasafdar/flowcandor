import type { ActivityRecordItem, RecordKind } from "./peopleTypes";

/** One plain-English label for every record kind. TypeScript refuses this list if any kind is missing. */
export const RECORD_KIND_LABELS: Record<RecordKind, string> = {
  commit: "Commit",
  push: "Push",
  pr_opened: "PR opened",
  pr_merged: "PR merged",
  pr_review: "Review",
  ticket_created: "Ticket created",
  ticket_status_changed: "Status change",
  ticket_reassigned: "Reassigned",
  ticket_field_updated: "Field updated",
};

export const SOURCE_LABELS: Record<ActivityRecordItem["source"], string> = {
  github: "GitHub",
  jira: "Jira",
};