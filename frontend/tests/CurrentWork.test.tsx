import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { CurrentWork } from "../components/people/CurrentWork";
import type { CurrentWorkSummary } from "../lib/peopleTypes";

const WORK: CurrentWorkSummary = {
  as_of: "2026-12-14T05:00:00+05:00",
  outstanding_tickets: 2,
  work_in_progress: 1,
  open_tickets: [
    {
      key: "DEMO-422",
      title: "Add database backups",
      project_key: "REL",
      status: "in_qa",
      status_label: "In QA",
      in_status_since: "2026-12-11T09:59:00+05:00",
    },
    {
      key: "DEMO-436",
      title: "Implement partner authentication",
      project_key: "API",
      status: "to_do",
      status_label: "To do",
      in_status_since: null,
    },
  ],
};

afterEach(cleanup);

function bodyRows() {
  return screen.getAllByRole("row").slice(1); // skip the heading row
}

describe("CurrentWork", () => {
  it("labels the table as a snapshot from the last sync, with its counts", () => {
    render(<CurrentWork work={WORK} timeZone="Asia/Karachi" />);

    const subtitle = screen.getByText(/As of the last sync/).textContent;
    expect(subtitle).toContain("14 Dec 2026");
    expect(subtitle).toContain("2 open tickets");
    expect(subtitle).toContain("1 in progress");
  });

  it("lists the tickets in the backend's order, each with its status pill", () => {
    render(<CurrentWork work={WORK} timeZone="Asia/Karachi" />);

    const rows = bodyRows();
    expect(rows.map((row) => row.querySelector("td")?.textContent)).toEqual(["DEMO-422", "DEMO-436"]);

    const pill = rows[0].querySelector(".status");
    expect(pill?.textContent).toBe("In QA");
    expect(pill?.classList.contains("status--in_qa")).toBe(true);
  });

  it("shows the time a ticket entered its status, or a dash when it is unknown", () => {
    render(<CurrentWork work={WORK} timeZone="Asia/Karachi" />);

    const [first, second] = bodyRows();
    expect(first.lastElementChild?.textContent).toContain("11 Dec 2026");
    expect(first.lastElementChild?.textContent).toContain("09:59");
    expect(second.lastElementChild?.textContent).toBe("—");
  });

  it("says so plainly when the person has no open tickets", () => {
    render(<CurrentWork work={{ ...WORK, outstanding_tickets: 0, work_in_progress: 0, open_tickets: [] }} timeZone="Asia/Karachi" />);

    expect(screen.getByText("No open tickets were assigned to this person at the last sync.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
  });
});