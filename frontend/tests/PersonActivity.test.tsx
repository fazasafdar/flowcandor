import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../lib/api", () => ({ fetchPersonActivity: vi.fn() }));

import { PersonActivity } from "../components/people/PersonActivity";
import { fetchPersonActivity } from "../lib/api";
import { activityResponse } from "./fixtures/personActivity";

afterEach(() => {
  cleanup();
  vi.mocked(fetchPersonActivity).mockReset();
});

describe("PersonActivity", () => {
  it("shows every number under its own label, in the two approved groups", async () => {
    vi.mocked(fetchPersonActivity).mockResolvedValue(activityResponse());
    const { container } = render(<PersonActivity personRef="demo-qa-1" period="30d" page={1} onPageChange={vi.fn()} onPeriodChange={vi.fn()} />);

    await screen.findByText("128");

    const tiles = Array.from(container.querySelectorAll('[aria-label="Activity summary"] .tile')).map((tile) => [
      tile.querySelector(".tile__label")?.textContent,
      tile.querySelector(".tile__value")?.textContent,
    ]);
    expect(tiles).toEqual([
      ["Commits", "128"],
      ["Pushes", "38"],
      ["PRs opened", "19"],
      ["Own PRs merged", "16"],
      ["Merged for others", "15"],
      ["Reviews given", "14"],
      ["Tickets created", "8"],
      ["Tickets completed", "17"],
      ["Tickets updated", "22"],
      ["Moves into or out of QA", "6"],
    ]);
    expect(screen.getByRole("heading", { name: "Code · GitHub" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Tickets · Jira" })).toBeTruthy();
  });

  it("marks the current period and reports a new choice", async () => {
    vi.mocked(fetchPersonActivity).mockResolvedValue(activityResponse());
    const onPeriodChange = vi.fn();
    render(<PersonActivity personRef="demo-qa-1" period="30d" page={1} onPageChange={vi.fn()} onPeriodChange={onPeriodChange} />);

    expect(screen.getByRole("button", { name: "30 days" }).getAttribute("aria-pressed")).toBe("true");

    fireEvent.click(screen.getByRole("button", { name: "3 months" }));

    expect(onPeriodChange).toHaveBeenCalledWith("3m");
  });

    it("shows the exact dates and sync time that came with the numbers", async () => {
    vi.mocked(fetchPersonActivity).mockResolvedValue(activityResponse());
    render(<PersonActivity personRef="demo-qa-1" period="30d" page={1} onPageChange={vi.fn()} onPeriodChange={vi.fn()} />);

    expect(await screen.findByText("15 Nov – 14 Dec 2026 · 30 days")).toBeTruthy();

    const sync = screen.getByLabelText("Data freshness").textContent;
    expect(sync).toContain("14 Dec 2026");
    expect(sync).toContain("05:00");
    expect(sync).toContain("Asia/Karachi");
  });

  it("shows the backend's notes about the period", async () => {
    const response = activityResponse();
    response.meta.applied_range = {
      ...response.meta.applied_range,
      adjusted: true,
      notes: ["History starts on 28 May 2026."],
    };
    vi.mocked(fetchPersonActivity).mockResolvedValue(response);
    render(<PersonActivity personRef="demo-qa-1" period="12m" page={1} onPageChange={vi.fn()} onPeriodChange={vi.fn()} />);

    expect(await screen.findByText("History starts on 28 May 2026.")).toBeTruthy();
  });
  
  it("explains when the activity cannot be loaded, and shows no numbers", async () => {
    vi.mocked(fetchPersonActivity).mockRejectedValue(new Error("Person not found."));
    const { container } = render(<PersonActivity personRef="demo-qa-1" period="7d" page={1} onPageChange={vi.fn()} onPeriodChange={vi.fn()} />);

    const alert = await screen.findByRole("alert");

    expect(alert.textContent).toContain("This person's activity could not be loaded");
    expect(alert.textContent).toContain("Person not found.");
    expect(container.querySelectorAll(".tile")).toHaveLength(0);
  });
});