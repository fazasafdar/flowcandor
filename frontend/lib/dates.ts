// Plain calendar dates ("YYYY-MM-DD") in the organization's reporting timezone.
// They are handled as UTC-midnight Date values so local browser timezones never shift them.

import type { DateRange, Granularity } from "./types";

const DAY_MS = 86_400_000;

function toDate(iso: string): Date {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}

function toIso(date: Date): string {
  return date.toISOString().slice(0, 10);
}

export function addDays(iso: string, days: number): string {
  return toIso(new Date(toDate(iso).getTime() + days * DAY_MS));
}

export function addMonths(iso: string, months: number): string {
  const date = toDate(iso);
  const day = date.getUTCDate();
  const target = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth() + months, 1));
  const lastDay = new Date(Date.UTC(target.getUTCFullYear(), target.getUTCMonth() + 1, 0)).getUTCDate();
  target.setUTCDate(Math.min(day, lastDay));
  return toIso(target);
}

export function daysBetweenInclusive(start: string, end: string): number {
  return Math.round((toDate(end).getTime() - toDate(start).getTime()) / DAY_MS) + 1;
}

export function maxIso(a: string, b: string): string {
  return a > b ? a : b;
}

export type PresetId = "7d" | "14d" | "1m" | "6m" | "12m";

export const PRESETS: { id: PresetId; label: string; description: string }[] = [
  { id: "7d", label: "7 days", description: "Last 7 days" },
  { id: "14d", label: "14 days", description: "Last 14 days" },
  { id: "1m", label: "1 month", description: "Last month" },
  { id: "6m", label: "6 months", description: "Last 6 months" },
  { id: "12m", label: "12 months", description: "Last 12 months" },
];

/** Range for a preset, ending on the latest available date and never before the earliest. */
export function presetRange(id: PresetId, latest: string, earliest: string): DateRange {
  const start = {
    "7d": () => addDays(latest, -6),
    "14d": () => addDays(latest, -13),
    "1m": () => addDays(addMonths(latest, -1), 1),
    "6m": () => addDays(addMonths(latest, -6), 1),
    "12m": () => addDays(addMonths(latest, -12), 1),
  }[id]();
  return { start: maxIso(start, earliest), end: latest };
}

/** Which preset (if any) produced this range. */
export function matchPreset(range: DateRange, latest: string, earliest: string): PresetId | null {
  return PRESETS.find((p) => {
    const candidate = presetRange(p.id, latest, earliest);
    return candidate.start === range.start && candidate.end === range.end;
  })?.id ?? null;
}

const dayFormat = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
const fullFormat = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const monthFormat = new Intl.DateTimeFormat("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });

export function formatDay(iso: string): string {
  return dayFormat.format(toDate(iso));
}

export function formatDate(iso: string): string {
  return fullFormat.format(toDate(iso));
}

export function formatRange(range: DateRange): string {
  if (range.start === range.end) return formatDate(range.start);
  const sameYear = range.start.slice(0, 4) === range.end.slice(0, 4);
  return `${sameYear ? formatDay(range.start) : formatDate(range.start)} – ${formatDate(range.end)}`;
}

/** Short axis label for a chart bucket. */
export function bucketLabel(start: string, granularity: Granularity): string {
  if (granularity === "month") return monthFormat.format(toDate(start)).replace(/ \d{4}$/, "");
  return formatDay(start);
}

/** Full label for a chart bucket, used in tooltips and the table view. */
export function bucketTitle(start: string, end: string, granularity: Granularity): string {
  if (granularity === "day") return formatDate(start);
  if (granularity === "month" && start.slice(8) === "01") {
    const lastOfMonth = addDays(addMonths(start, 1), -1);
    if (end === lastOfMonth) return monthFormat.format(toDate(start));
  }
  return formatRange({ start, end });
}

/** A UTC timestamp shown in the organization's reporting timezone, e.g. "Tue 10 Nov 2026, 05:00". */
export function formatTimestamp(isoTimestamp: string, timeZone: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZone,
  }).format(new Date(isoTimestamp));
}
