import { describe, expect, it } from "vitest";

import { DEFAULT_PERIOD, parsePeriod, periodLabel } from "../lib/periods";

describe("periods", () => {
  it("accepts every approved period code", () => {
    for (const code of ["7d", "14d", "30d", "3m", "6m", "12m"]) {
      expect(parsePeriod(code)).toBe(code);
    }
  });

  it("uses 7 days, the same default as the Overview", () => {
    expect(DEFAULT_PERIOD).toBe("7d");
  });

  it("falls back to the default for a missing, unknown or repeated period", () => {
    expect(parsePeriod(undefined)).toBe("7d");
    expect(parsePeriod("99x")).toBe("7d");
    expect(parsePeriod(["30d", "7d"])).toBe("7d");
  });

  it("gives each period its button label", () => {
    expect(periodLabel("3m")).toBe("3 months");
  });
});