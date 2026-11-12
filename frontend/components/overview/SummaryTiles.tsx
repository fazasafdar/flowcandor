import { formatCount, formatHours, plural } from "../../lib/format";
import type { OverviewResponse } from "../../lib/types";

interface Tile {
  label: string;
  value: string;
  detail: string;
  tone?: "attention";
}

export function SummaryTiles({ data }: { data: OverviewResponse }) {
  const { summary, work, risks } = data;
  const blocked = work.outstanding_by_status.find((s) => s.status === "blocked")?.count ?? 0;
  const highRisks = risks.filter((r) => r.severity === "high").length;

  const tiles: Tile[] = [
    { label: "Commits pushed", value: formatCount(summary.commits), detail: "Across tracked repositories" },
    {
      label: "Pull requests merged",
      value: formatCount(summary.pull_requests_merged),
      detail: `${plural(summary.pull_requests_opened, "pull request")} opened`,
    },
    {
      label: "Median time to first review",
      value: formatHours(summary.median_hours_to_first_review),
      detail: `${plural(summary.first_reviews, "first review")} in period`,
    },
    {
      label: "Work items completed",
      value: formatCount(summary.items_completed),
      detail: `${plural(summary.items_created, "item")} created`,
    },
    {
      label: "Outstanding work",
      value: formatCount(work.outstanding_total),
      detail: `${plural(blocked, "item")} blocked, at end of period`,
    },
    {
      label: "Blockers & risks",
      value: formatCount(risks.length),
      detail: `${formatCount(highRisks)} high severity`,
      tone: highRisks > 0 ? "attention" : undefined,
    },
  ];

  return (
    <section className="tiles" aria-label="Team activity summary">
      {tiles.map((tile) => (
        <div key={tile.label} className={`tile ${tile.tone ? `tile--${tile.tone}` : ""}`}>
          <p className="tile__label">{tile.label}</p>
          <p className="tile__value">{tile.value}</p>
          <p className="tile__detail">{tile.detail}</p>
        </div>
      ))}
    </section>
  );
}
