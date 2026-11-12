"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { bucketLabel, bucketTitle } from "../../lib/dates";
import { formatCount } from "../../lib/format";
import type { ActivityBucket, Granularity } from "../../lib/types";

export type BucketMetric = Exclude<keyof ActivityBucket, "start" | "end">;

export interface ChartSeries {
  key: BucketMetric;
  name: string;
  color: string; // a categorical slot token, e.g. "var(--series-1)"
}

interface Row {
  label: string;
  title: string;
  [metric: string]: string | number;
}

interface BucketBarChartProps {
  buckets: ActivityBucket[];
  granularity: Granularity;
  series: ChartSeries[];
  ariaLabel: string;
  height?: number;
  view: "chart" | "table";
}

function toRows(buckets: ActivityBucket[], granularity: Granularity): Row[] {
  return buckets.map((bucket) => ({
    ...bucket,
    label: bucketLabel(bucket.start, granularity),
    title: bucketTitle(bucket.start, bucket.end, granularity),
  }));
}

interface TooltipProps {
  active?: boolean;
  payload?: { dataKey?: unknown; value?: unknown; payload?: Row }[];
  series: ChartSeries[];
}

function ChartTooltip({ active, payload, series }: TooltipProps) {
  if (!active || !payload?.length) return null;
  const row = payload[0]?.payload;
  if (!row) return null;
  return (
    <div className="chart-tooltip">
      <p className="chart-tooltip__title">{row.title}</p>
      {series.map((s) => (
        <p key={s.key} className="chart-tooltip__row">
          <span className="swatch" style={{ background: s.color }} aria-hidden="true" />
          <span>{s.name}</span>
          <strong>{formatCount(Number(row[s.key] ?? 0))}</strong>
        </p>
      ))}
    </div>
  );
}

export function ChartLegend({ series }: { series: ChartSeries[] }) {
  if (series.length < 2) return null;
  return (
    <ul className="legend" aria-label="Legend">
      {series.map((s) => (
        <li key={s.key}>
          <span className="swatch" style={{ background: s.color }} aria-hidden="true" />
          {s.name}
        </li>
      ))}
    </ul>
  );
}

export function BucketBarChart({ buckets, granularity, series, ariaLabel, height = 260, view }: BucketBarChartProps) {
  const rows = toRows(buckets, granularity);
  const periodHeading = granularity === "day" ? "Day" : granularity === "week" ? "Week" : "Month";

  if (view === "table") {
    return (
      <div className="table-scroll" style={{ maxHeight: height + 40 }}>
        <table className="table table--compact">
          <caption className="visually-hidden">{ariaLabel}</caption>
          <thead>
            <tr>
              <th scope="col">{periodHeading}</th>
              {series.map((s) => (
                <th key={s.key} scope="col" className="num">
                  {s.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.title}>
                <th scope="row">{row.title}</th>
                {series.map((s) => (
                  <td key={s.key} className="num">
                    {formatCount(Number(row[s.key] ?? 0))}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <div className="chart" role="img" aria-label={ariaLabel} style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} margin={{ top: 8, right: 4, bottom: 0, left: -16 }} barGap={2} barCategoryGap="18%">
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis
            dataKey="label"
            tickLine={false}
            axisLine={{ stroke: "var(--axis)" }}
            tick={{ fill: "var(--text-muted)", fontSize: 12 }}
            interval="preserveStartEnd"
            minTickGap={14}
          />
          <YAxis
            allowDecimals={false}
            tickLine={false}
            axisLine={false}
            tick={{ fill: "var(--text-muted)", fontSize: 12 }}
            width={44}
          />
          <Tooltip cursor={{ fill: "var(--hover-wash)" }} content={<ChartTooltip series={series} />} />
          {series.map((s) => (
            <Bar
              key={s.key}
              dataKey={s.key}
              name={s.name}
              fill={s.color}
              radius={[4, 4, 0, 0]}
              maxBarSize={30}
              isAnimationActive={false}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
