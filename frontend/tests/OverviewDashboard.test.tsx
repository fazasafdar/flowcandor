import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { OverviewDashboard } from "../components/overview/OverviewDashboard";
import type { OverviewResponse } from "../lib/types";
import fixture from "./fixtures/overview-7d.json";

const sample = fixture as unknown as OverviewResponse;
const { push } = vi.hoisted(() => ({ push: vi.fn() }));

vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

afterEach(() => {
  push.mockReset();
});

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function mockFetch(...responses: (Response | Error)[]) {
  const fn = vi.fn();
  for (const response of responses) {
    if (response instanceof Error) fn.mockRejectedValueOnce(response);
    else fn.mockResolvedValueOnce(response);
  }
  fn.mockImplementation(async () => jsonResponse(sample));
  vi.stubGlobal("fetch", fn);
  return fn;
}

describe("CEO Overview dashboard", () => {
  it("shows a loading state, then the overview with a sample-data notice", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);
    expect(screen.getByText("Loading the overview…")).toBeTruthy();

    expect(await screen.findByRole("heading", { name: "CEO Overview" })).toBeTruthy();
    const notice = screen.getByRole("note", { name: "Sample data notice" });
    expect(notice.textContent).toContain("do not represent real GitHub, Jira or employee activity");
    expect(screen.getByText("Commits pushed")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Team-level blockers and risks" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "QA activity and testing status" })).toBeTruthy();
  });

  it("puts a chosen period in the web address", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);

    fireEvent.click(await screen.findByRole("button", { name: "14 days" }));

    expect(push).toHaveBeenLastCalledWith("/?period=14d", { scroll: false });
  });

  it("requests the period from the web address, and lets the backend work out its dates", async () => {
    const fetchMock = mockFetch(jsonResponse(sample));
    render(<OverviewDashboard request={{ period: "14d" }} />);

    await screen.findByRole("heading", { name: "CEO Overview" });

    const url = String(fetchMock.mock.calls[0][0]);
    expect(url).toContain("period=14d");
    expect(url).not.toContain("start=");
  });

  it("validates a custom range before requesting it", async () => {
    const fetchMock = mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);
    fireEvent.click(await screen.findByRole("button", { name: "Custom" }));
    fireEvent.change(screen.getByLabelText("From"), { target: { value: "2026-11-09" } });
    fireEvent.change(screen.getByLabelText("To"), { target: { value: "2026-11-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply" }));
    expect(screen.getByRole("alert").textContent).toContain("start date must be on or before");
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(push).not.toHaveBeenCalled();
  });

  it("offers the same six periods as every page, plus Custom", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);

    const group = await screen.findByRole("group", { name: "Date range" });

    expect(within(group).getAllByRole("button").map((button) => button.textContent)).toEqual([
      "7 days",
      "14 days",
      "30 days",
      "3 months",
      "6 months",
      "12 months",
      "Custom",
    ]);
  });

  it("puts Custom dates in the web address, not a period", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);

    fireEvent.click(await screen.findByRole("button", { name: "Custom" }));
    fireEvent.change(screen.getByLabelText("From"), { target: { value: "2026-11-01" } });
    fireEvent.change(screen.getByLabelText("To"), { target: { value: "2026-11-09" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply" }));

    expect(push).toHaveBeenLastCalledWith("/?start=2026-11-01&end=2026-11-09", { scroll: false });
  });

  it("requests Custom dates from the web address as exact start and end", async () => {
    const fetchMock = mockFetch(jsonResponse(sample));
    render(<OverviewDashboard request={{ start: "2026-11-01", end: "2026-11-09" }} />);

    await screen.findByRole("heading", { name: "CEO Overview" });

    const url = String(fetchMock.mock.calls[0][0]);
    expect(url).toContain("start=2026-11-01&end=2026-11-09");
    expect(url).not.toContain("period=");
  });

  it("filters risks by type", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);
    const group = await screen.findByRole("group", { name: "Filter risks by type" });
    const total = sample.risks.length;
    const blocked = sample.risks.filter((r) => r.category === "blocked_item").length;
    const list = () => document.querySelectorAll(".risk");
    expect(list()).toHaveLength(total);
    fireEvent.click(within(group).getByRole("button", { name: new RegExp(`^Blocked work ${blocked}$`) }));
    expect(list()).toHaveLength(blocked);
  });

  it("expands a project to show its open work items", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);
    const project = sample.projects[0];
    const toggle = await screen.findByRole("button", { name: project.name });
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    const detail = document.getElementById(toggle.getAttribute("aria-controls") ?? "");
    expect(detail).not.toBeNull();
    expect(within(detail as HTMLElement).getAllByRole("listitem")).toHaveLength(project.open_items.length);
    expect(within(detail as HTMLElement).getByText(project.open_items[0].title)).toBeTruthy();
  });

  it("switches the activity chart to an accessible table", async () => {
    mockFetch(jsonResponse(sample));
    render(<OverviewDashboard />);
    fireEvent.click(await screen.findByRole("button", { name: "Table" }));
    const table = screen.getByRole("table", { name: /Work items per day/ });
    expect(within(table).getAllByRole("row")).toHaveLength(sample.series.buckets.length + 1);
  });

  it("shows an error state with retry when the service is unavailable", async () => {
    const fetchMock = mockFetch(new TypeError("Failed to fetch"), jsonResponse(sample));
    render(<OverviewDashboard />);
    expect((await screen.findByRole("alert")).textContent).toContain("not responding");
    fireEvent.click(screen.getByRole("button", { name: /Try again/ }));
    expect(await screen.findByRole("heading", { name: "CEO Overview" })).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("reports a quiet period honestly", async () => {
    const quiet: OverviewResponse = {
      ...sample,
      is_quiet_period: true,
      risks: [],
      projects: [],
      qa: { ...sample.qa, queue: [] },
    };
    mockFetch(jsonResponse(quiet));
    render(<OverviewDashboard />);
    expect(await screen.findByText(/No GitHub or Jira activity was recorded in this period/)).toBeTruthy();
    expect(screen.getByText("No blockers or risks were flagged for this period.")).toBeTruthy();
    expect(screen.getByText("No projects had open work at the end of this period.")).toBeTruthy();
  });

  it("never shows individual identifiers", async () => {
    mockFetch(jsonResponse(sample));
    const { container } = render(<OverviewDashboard />);
    await screen.findByRole("heading", { name: "CEO Overview" });
    expect(container.textContent).not.toMatch(
      /sample-developer|demo-dev|demo-qa|demo developer|demo qa|assignee|author/i,
    );
  });
});
