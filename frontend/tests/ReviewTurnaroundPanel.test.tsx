import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { ReviewTurnaroundPanel } from "../components/people/ReviewTurnaroundPanel";
import type { ReviewTurnaround } from "../lib/peopleTypes";

const FIGURES: ReviewTurnaround = {
  waiting_for_review: { median_hours: 10.44, count: 20 },
  giving_reviews: { median_hours: 8.46, count: 12 },
  still_waiting: { count: 1, oldest_wait_hours: 72 },
};

afterEach(cleanup);

describe("ReviewTurnaroundPanel", () => {
  it("shows each median with the count it is based on", () => {
    render(<ReviewTurnaroundPanel figures={FIGURES} />);

    expect(screen.getByText("10.4 h")).toBeTruthy();
    expect(screen.getByText("Median, from 20 PRs")).toBeTruthy();
    expect(screen.getByText("8.5 h")).toBeTruthy();
    expect(screen.getByText("Median, from 12 requests")).toBeTruthy();
  });

  it("shows the still-waiting snapshot with the oldest wait, labelled as of the last sync", () => {
    render(<ReviewTurnaroundPanel figures={FIGURES} />);

    expect(screen.getByText("Oldest: 3.0 days · as of the last sync")).toBeTruthy();
  });

  it("says No data for this period, never 0, when nothing qualified", () => {
    render(
      <ReviewTurnaroundPanel
        figures={{
          waiting_for_review: { median_hours: null, count: 0 },
          giving_reviews: { median_hours: null, count: 0 },
          still_waiting: { count: 0, oldest_wait_hours: null },
        }}
      />,
    );

    expect(screen.getAllByText("No data for this period")).toHaveLength(2);
    expect(screen.queryByText(/Median, from/)).toBeNull();
    expect(screen.getByText("As of the last sync")).toBeTruthy();
  });

  it("uses the singular for a count of one", () => {
    render(<ReviewTurnaroundPanel figures={{ ...FIGURES, waiting_for_review: { median_hours: 3, count: 1 } }} />);

    expect(screen.getByText("Median, from 1 PR")).toBeTruthy();
  });
});