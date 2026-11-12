"use client";

import { useState } from "react";

import { formatDate, formatTimestamp } from "../../lib/dates";
import type { OverviewResponse } from "../../lib/types";
import { BucketBarChart, ChartLegend, type ChartSeries } from "../charts/BucketBarChart";
import { Panel } from "../ui/Panel";
import { SegmentedControl } from "../ui/SegmentedControl";

type Metric = "work" | "pull_requests" | "commits";

const METRICS: Record<Metric, { label: string; series: ChartSeries[] }> = {
  work: {
    label: "Work items",
    series: [
      { key: "items_completed", name: "Completed", color: "var(--series-1)" },
      { key: "items_created", name: "Created", color: "var(--series-2)" },
    ],
  },
  pull_requests: {
    label: "Pull requests",
    series: [
      { key: "pull_requests_merged", name: "Merged", color: "var(--series-1)" },
      { key: "pull_requests_opened", name: "Opened", color: "var(--series-2)" },
    ],
  },
  commits: {
    label: "Commits",
    series: [{ key: "commits", name: "Commits", color: "var(--series-1)" }],
  },
};

const GRANULARITY_TEXT = { day: "per day", week: "per week (Mon–Sun)", month: "per month" } as const;

export function ActivityTrend({ data }: { data: OverviewResponse }) {
  const [metric, setMetric] = useState<Metric>("work");
  const [view, setView] = useState<"chart" | "table">("chart");
  const { series, meta } = data;
  const selected = METRICS[metric];
  const includesSyncDay = meta.applied_range.end === meta.available_range.latest;

  return (
    <Panel
      id="activity"
      title="Team activity"
      subtitle={`${selected.label} ${GRANULARITY_TEXT[series.granularity]}`}
      actions={
        <>
          <SegmentedControl
            label="Activity measure"
            size="small"
            value={metric}
            onChange={setMetric}
            options={(Object.keys(METRICS) as Metric[]).map((m) => ({ value: m, label: METRICS[m].label }))}
          />
          <SegmentedControl
            label="Display as"
            size="small"
            value={view}
            onChange={setView}
            options={[
              { value: "chart", label: "Chart" },
              { value: "table", label: "Table" },
            ]}
          />
        </>
      }
    >
      <ChartLegend series={selected.series} />
      <BucketBarChart
        buckets={series.buckets}
        granularity={series.granularity}
        series={selected.series}
        view={view}
        ariaLabel={`${selected.label} ${GRANULARITY_TEXT[series.granularity]}, ${formatDate(meta.applied_range.start)} to ${formatDate(meta.applied_range.end)}`}
      />
      {includesSyncDay ? (
        <p className="panel__footnote">
          Figures for {formatDate(meta.available_range.latest)} cover activity up to the last sync (
          {formatTimestamp(meta.last_successful_sync_at, meta.timezone)}).
        </p>
      ) : null}
    </Panel>
  );
}
