import { formatDate, formatTimestamp } from "../../lib/dates";
import type { AvailableRange } from "../../lib/types";
import { ClockIcon } from "./Icons";

/** What the sync line needs. The Overview's and the People page's responses both have these fields. */
export interface SyncInfo {
  timezone: string;
  last_successful_sync_at: string;
  available_range: AvailableRange;
}

export function SyncStatus({ meta }: { meta: SyncInfo }) {
  const { available_range: available } = meta;
  return (
    <div className="sync" aria-label="Data freshness">
      <span className="sync__item">
        <span className="sync__dot" aria-hidden="true" />
        Last successful sync{" "}
        <strong>{formatTimestamp(meta.last_successful_sync_at, meta.timezone)}</strong>
      </span>
      <span className="sync__item">
        <ClockIcon />
        Daily sync 05:00 · dashboard ready by 06:00 ({meta.timezone})
      </span>
      <span className="sync__item">
        History available {formatDate(available.earliest)} – {formatDate(available.latest)} (from the connection
        date, up to {available.history_limit_months} months)
      </span>
    </div>
  );
}