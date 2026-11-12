import { describe, expect, it } from "vitest";

import {
  addMonths,
  bucketTitle,
  daysBetweenInclusive,
  formatRange,
  formatTimestamp,
  matchPreset,
  presetRange,
} from "../lib/dates";

const LATEST = "2026-11-10";
const EARLIEST = "2026-04-24"; // sample connection date

describe("date range presets", () => {
  it("end on the latest available date", () => {
    expect(presetRange("7d", LATEST, EARLIEST)).toEqual({ start: "2026-11-04", end: LATEST });
    expect(presetRange("14d", LATEST, EARLIEST)).toEqual({ start: "2026-10-28", end: LATEST });
    expect(presetRange("1m", LATEST, EARLIEST)).toEqual({ start: "2026-10-11", end: LATEST });
    expect(presetRange("6m", LATEST, EARLIEST)).toEqual({ start: "2026-05-11", end: LATEST });
  });

  it("never start before the connection date", () => {
    expect(presetRange("12m", LATEST, EARLIEST)).toEqual({ start: EARLIEST, end: LATEST });
  });

  it("are recognised from a range", () => {
    expect(matchPreset({ start: "2026-10-28", end: LATEST }, LATEST, EARLIEST)).toBe("14d");
    expect(matchPreset({ start: "2026-10-29", end: LATEST }, LATEST, EARLIEST)).toBeNull();
  });
});

describe("calendar arithmetic", () => {
  it("clamps month ends", () => {
    expect(addMonths("2026-03-31", -1)).toBe("2026-02-28");
    expect(addMonths("2024-02-29", -12)).toBe("2023-02-28");
  });

  it("counts days inclusively", () => {
    expect(daysBetweenInclusive("2026-11-04", "2026-11-10")).toBe(7);
  });
});

describe("formatting", () => {
  it("formats ranges and buckets", () => {
    expect(formatRange({ start: "2026-11-04", end: "2026-11-10" })).toBe("4 Nov – 10 Nov 2026");
    expect(formatRange({ start: "2025-12-30", end: "2026-01-02" })).toBe("30 Dec 2025 – 2 Jan 2026");
    expect(bucketTitle("2026-10-01", "2026-10-31", "month")).toBe("Oct 2026");
    expect(bucketTitle("2026-11-02", "2026-11-08", "week")).toBe("2 Nov – 8 Nov 2026");
  });

  it("shows UTC timestamps in the organization's reporting timezone", () => {
    expect(formatTimestamp("2026-11-10T00:00:00Z", "Asia/Karachi")).toContain("05:00");
    expect(formatTimestamp("2026-11-10T00:00:00Z", "America/New_York")).toContain("19:00");
  });
});
