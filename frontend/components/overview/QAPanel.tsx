"use client";

import { useState } from "react";

import { formatAge, formatCount, formatDays } from "../../lib/format";
import type { OverviewResponse } from "../../lib/types";
import { BucketBarChart, ChartLegend, type ChartSeries } from "../charts/BucketBarChart";
import { Panel } from "../ui/Panel";
import { SegmentedControl } from "../ui/SegmentedControl";
import { EmptyMessage } from "../ui/States";

type QAView = "outcomes" | "bugs";

const SERIES: Record<QAView, ChartSeries[]> = {
  outcomes: [
    { key: "qa_passed", name: "Passed QA", color: "var(--series-1)" },
    { key: "qa_returned", name: "Returned from QA", color: "var(--series-2)" },
  ],
  bugs: [
    { key: "bugs_closed", name: "Bugs closed", color: "var(--series-1)" },
    { key: "bugs_raised", name: "Bugs raised", color: "var(--series-2)" },
  ],
};

export function QAPanel({ data, asOfText }: { data: OverviewResponse; asOfText: string }) {
  const [view, setView] = useState<QAView>("outcomes");
  const { qa, series } = data;

  const stats = [
    { label: "Entered QA", value: formatCount(qa.entered_qa) },
    { label: "Passed QA", value: formatCount(qa.passed) },
    { label: "Returned from QA", value: formatCount(qa.returned) },
    { label: "Median time in QA", value: formatDays(qa.median_days_in_qa) },
    { label: "Bugs raised / closed", value: `${formatCount(qa.bugs_raised)} / ${formatCount(qa.bugs_closed)}` },
    { label: "Waiting in QA now", value: formatCount(qa.in_queue) },
  ];

  return (
    <Panel
      id="qa"
      title="QA activity and testing status"
      subtitle="From QA status transitions in the issue tracker"
      actions={
        <SegmentedControl
          label="QA measure"
          size="small"
          value={view}
          onChange={setView}
          options={[
            { value: "outcomes", label: "QA outcomes" },
            { value: "bugs", label: "Bugs" },
          ]}
        />
      }
    >
      <div className="qa">
        <dl className="stats">
          {stats.map((stat) => (
            <div key={stat.label} className="stat">
              <dt>{stat.label}</dt>
              <dd>{stat.value}</dd>
            </div>
          ))}
        </dl>
        <div className="qa__chart">
          <ChartLegend series={SERIES[view]} />
          <BucketBarChart
            buckets={series.buckets}
            granularity={series.granularity}
            series={SERIES[view]}
            view="chart"
            height={200}
            ariaLabel={view === "outcomes" ? "QA passed and returned per period" : "Bugs raised and closed per period"}
          />
        </div>
        <div className="qa__queue">
          <h3 className="subheading">Waiting in QA, {asOfText}</h3>
          {qa.queue.length === 0 ? (
            <EmptyMessage>Nothing is waiting in QA.</EmptyMessage>
          ) : (
            <ul className="items">
              {qa.queue.map((item) => (
                <li key={item.key} className="items__row">
                  <span className="items__key">{item.key}</span>
                  <span className="items__title">
                    {item.title} <span className="muted">· {item.project_name}</span>
                  </span>
                  <span className="items__age">{formatAge(item.days_in_status)}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </Panel>
  );
}
