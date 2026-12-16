import type { WorkStatus } from "../../lib/types";

/** A ticket's status as a coloured pill. The colours come from the status--… styles in globals.css. */
export function StatusPill({ status, label }: { status: WorkStatus; label: string }) {
  return <span className={`status status--${status}`}>{label}</span>;
}