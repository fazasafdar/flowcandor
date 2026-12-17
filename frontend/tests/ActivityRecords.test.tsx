import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ActivityRecords } from "../components/people/ActivityRecords";
import type { RecordsPage } from "../lib/peopleTypes";
import { RECORD_KIND_LABELS } from "../lib/recordLabels";

const RECORDS: RecordsPage = {
  page: 1,
  page_size: 50,
  total_records: 2,
  total_pages: 1,
  items: [
    {
      occurred_at: "2026-12-11T18:04:00+05:00",
      source: "github",
      kind: "push",
      reference: "9e1a18d",
      title: "Pushed to api/demo-dev-1",
      project_key: "API",
      status: null,
      person_part: "pushed",
    },
    {
      occurred_at: "2026-12-11T10:56:00+05:00",
      source: "jira",
      kind: "ticket_status_changed",
      reference: "DEMO-406",
      title: "Add database backups",
      project_key: "REL",
      status: "Done",
      person_part: "assigned, completed",
    },
  ],
};

afterEach(cleanup);

function bodyRows() {
  return screen.getAllByRole("row").slice(1); // skip the heading row
}

function cellsOf(row: HTMLElement) {
  return Array.from(row.querySelectorAll("td")).map((cell) => cell.textContent);
}

function button(name: string) {
  return screen.getByRole("button", { name }) as HTMLButtonElement;
}

describe("ActivityRecords", () => {
  it("says how many records the period has, and in which order", () => {
    render(<ActivityRecords records={RECORDS} timeZone="Asia/Karachi" onPageChange={vi.fn()} />);

    expect(screen.getByText("2 records in this period · newest first · times in Asia/Karachi")).toBeTruthy();
  });

  it("shows each record's facts in plain words, in the backend's order", () => {
    render(<ActivityRecords records={RECORDS} timeZone="Asia/Karachi" onPageChange={vi.fn()} />);

    const [push, statusChange] = bodyRows().map(cellsOf);

    expect(push.slice(1)).toEqual(["GitHub", "Push", "9e1a18d", "Pushed to api/demo-dev-1", "", "pushed"]);
    expect(statusChange.slice(1)).toEqual([
      "Jira",
      "Status change",
      "DEMO-406",
      "Add database backups",
      "Done",
      "assigned, completed",
    ]);
    expect(push[0]).toContain("11 Dec 2026");
    expect(push[0]).toContain("18:04");
  });

  it("shows which records are on this page", () => {
    render(
      <ActivityRecords
        records={{ ...RECORDS, page: 2, total_records: 52, total_pages: 2 }}
        timeZone="Asia/Karachi"
        onPageChange={vi.fn()}
      />,
    );

    expect(screen.getByText("Showing 51–52 of 52 · page 2 of 2")).toBeTruthy();
  });

  it("says so plainly when the period has no records", () => {
    render(
      <ActivityRecords
        records={{ ...RECORDS, total_records: 0, items: [] }}
        timeZone="Asia/Karachi"
        onPageChange={vi.fn()}
      />,
    );

    expect(screen.getByText("No activity records for this person in this period.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("has a plain-English label for every one of the 9 record kinds", () => {
    expect(Object.keys(RECORD_KIND_LABELS)).toHaveLength(9);
    expect(Object.values(RECORD_KIND_LABELS).every((label) => label.trim() !== "")).toBe(true);
  });

  it("greys out Previous on page 1, and asks for page 2 on Next", () => {
    const onPageChange = vi.fn();
    render(
      <ActivityRecords
        records={{ ...RECORDS, total_records: 120, total_pages: 3 }}
        timeZone="Asia/Karachi"
        onPageChange={onPageChange}
      />,
    );

    expect(button("Previous").disabled).toBe(true);
    fireEvent.click(button("Next"));
    expect(onPageChange).toHaveBeenCalledWith(2);
  });

  it("greys out Next on the last page, and asks for the page before on Previous", () => {
    const onPageChange = vi.fn();
    render(
      <ActivityRecords
        records={{ ...RECORDS, page: 3, total_records: 102, total_pages: 3 }}
        timeZone="Asia/Karachi"
        onPageChange={onPageChange}
      />,
    );

    expect(button("Next").disabled).toBe(true);
    fireEvent.click(button("Previous"));
    expect(onPageChange).toHaveBeenCalledWith(2);
  });

  it("explains a page past the last one, and offers page 1", () => {
    const onPageChange = vi.fn();
    render(
      <ActivityRecords
        records={{ ...RECORDS, page: 9, total_records: 120, total_pages: 3, items: [] }}
        timeZone="Asia/Karachi"
        onPageChange={onPageChange}
      />,
    );

    expect(screen.getByText("There is no page 9. This period has 3 pages of records.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
    fireEvent.click(button("Go to page 1"));
    expect(onPageChange).toHaveBeenCalledWith(1);
  });
});