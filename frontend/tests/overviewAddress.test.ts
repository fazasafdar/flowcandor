import { describe, expect, it } from "vitest";

import { overviewAddress, parseOverviewRequest } from "../lib/overviewAddress";

describe("Overview web address", () => {
  it("reads a period, and uses 7 days when it is missing or unknown", () => {
    expect(parseOverviewRequest({ period: "30d" })).toEqual({ period: "30d" });
    expect(parseOverviewRequest({})).toEqual({ period: "7d" });
    expect(parseOverviewRequest({ period: "1m" })).toEqual({ period: "7d" });
  });

  it("reads Custom dates only when both are given in YYYY-MM-DD form", () => {
    expect(parseOverviewRequest({ start: "2026-11-01", end: "2026-11-09" })).toEqual({
      start: "2026-11-01",
      end: "2026-11-09",
    });
    expect(parseOverviewRequest({ start: "2026-11-01" })).toEqual({ period: "7d" });
    expect(parseOverviewRequest({ start: "1 Nov", end: "9 Nov" })).toEqual({ period: "7d" });
  });

  it("writes a period address", () => {
    expect(overviewAddress({ period: "3m" })).toBe("/?period=3m");
  });

  it("writes a Custom address", () => {
    expect(overviewAddress({ start: "2026-11-01", end: "2026-11-09" })).toBe("/?start=2026-11-01&end=2026-11-09");
  });
});