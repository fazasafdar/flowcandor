import { formatDate } from "../../lib/dates";
import { formatCount } from "../../lib/format";
import type { OverviewResponse } from "../../lib/types";
import { Panel } from "../ui/Panel";

interface BarRow {
  key: string;
  label: string;
  count: number;
  tone?: "critical";
}

function BarList({ rows, label }: { rows: BarRow[]; label: string }) {
  const max = Math.max(1, ...rows.map((r) => r.count));
  return (
    <ul className="hbars" aria-label={label}>
      {rows.map((row) => (
        <li key={row.key} className={`hbar ${row.tone ? `hbar--${row.tone}` : ""}`}>
          <span className="hbar__label">{row.label}</span>
          <span className="hbar__track" aria-hidden="true">
            <span className="hbar__fill" style={{ width: `${(row.count / max) * 100}%` }} />
          </span>
          <span className="hbar__value">{formatCount(row.count)}</span>
        </li>
      ))}
    </ul>
  );
}

export function WorkStatusPanel({ data }: { data: OverviewResponse }) {
  const { work, meta } = data;
  const atLatest = meta.applied_range.end === meta.available_range.latest;
  const asOf = atLatest ? "as of the last sync" : `as of the end of ${formatDate(meta.applied_range.end)}`;

  return (
    <Panel id="work" title="Completed and outstanding work" subtitle="Work items from the issue tracker">
      <div className="work">
        <div className="work__group">
          <p className="work__figure">
            <strong>{formatCount(work.completed_total)}</strong> completed in this period
          </p>
          <BarList
            label="Completed by type"
            rows={work.completed_by_type.map((t) => ({ key: t.item_type, label: t.label, count: t.count }))}
          />
        </div>
        <div className="work__group">
          <p className="work__figure">
            <strong>{formatCount(work.outstanding_total)}</strong> outstanding {asOf}
          </p>
          <BarList
            label="Outstanding by status"
            rows={work.outstanding_by_status.map((s) => ({
              key: s.status,
              label: s.label,
              count: s.count,
              tone: s.status === "blocked" && s.count > 0 ? "critical" : undefined,
            }))}
          />
        </div>
      </div>
    </Panel>
  );
}
