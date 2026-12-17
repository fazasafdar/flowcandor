import { describe, expect, it } from "vitest";

import { parsePage } from "../lib/pageNumber";

describe("parsePage", () => {
  it("reads a whole page number from the address", () => {
    expect(parsePage("3")).toBe(3);
  });

  it("uses page 1 when the page is missing or repeated", () => {
    expect(parsePage(undefined)).toBe(1);
    expect(parsePage(["2", "3"])).toBe(1);
  });

  it("uses page 1 for anything that is not a whole number of 1 or more", () => {
    for (const value of ["0", "-2", "2.5", "abc", "", " 3"]) {
      expect(parsePage(value)).toBe(1);
    }
  });
});