import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

const { push } = vi.hoisted(() => ({ push: vi.fn() }));

vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
vi.mock("../lib/api", () => ({
  fetchPeople: vi.fn(),
  fetchPersonActivity: vi.fn(() => new Promise(() => {})), // never answers: these tests are about the page, not the numbers
}));

import { PeopleView, personAddress } from "../components/people/PeopleView";
import { fetchPeople } from "../lib/api";
import type { PeopleResponse } from "../lib/peopleTypes";

const SAMPLE: PeopleResponse = {
  meta: {
    team_id: "demo-team",
    team_name: "Demo team",
    data_source: { kind: "demo", label: "Sample data", disclaimer: "Generated sample data." },
  },
  people: [
    { ref: "demo-dev-1", display_name: "Demo Developer 1" },
    { ref: "demo-qa-1", display_name: "Demo QA 1" },
  ],
};

afterEach(() => {
  cleanup();
  vi.mocked(fetchPeople).mockReset();
  push.mockReset();
});

async function personSelect() {
  return (await screen.findByLabelText("Person")) as HTMLSelectElement;
}

describe("People page", () => {
  it("labels sample data and lists people in the backend's order, with nobody chosen", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView />);

    const select = await personSelect();

    expect(screen.getByRole("note", { name: "Sample data notice" })).toBeTruthy();
    expect(screen.getAllByRole("option").map((option) => option.textContent)).toEqual([
      "Choose a person",
      "Demo Developer 1",
      "Demo QA 1",
    ]);
    expect(select.value).toBe("");
  });

  it("goes to the person's address with the 7-day default when chosen", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView />);

    fireEvent.change(await personSelect(), { target: { value: "demo-qa-1" } });

    expect(push).toHaveBeenCalledWith("/people/demo-qa-1?period=7d");
  });

  it("keeps the chosen period when switching to another person", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView personRef="demo-dev-1" period="30d" />);

    fireEvent.change(await personSelect(), { target: { value: "demo-qa-1" } });

    expect(push).toHaveBeenCalledWith("/people/demo-qa-1?period=30d");
  });

  it("goes back to /people when the placeholder is chosen", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView personRef="demo-qa-1" period="7d" />);

    fireEvent.change(await personSelect(), { target: { value: "" } });

    expect(push).toHaveBeenCalledWith("/people");
  });

  it("shows the person and period from the address", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView personRef="demo-qa-1" period="3m" />);

    expect((await personSelect()).value).toBe("demo-qa-1");
    expect(screen.getByText("Selected: Demo QA 1 · 3 months.")).toBeTruthy();
  });

  it("says plainly when the address names someone who is not in the list", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView personRef="someone-removed" period="7d" />);

    expect((await personSelect()).value).toBe("");
    expect(screen.getByText(/This person can.t be shown/)).toBeTruthy();
  });

  it("changes the address, and keeps the person, when a period button is clicked", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView personRef="demo-qa-1" period="7d" />);

    fireEvent.click(await screen.findByRole("button", { name: "30 days" }));

    expect(push).toHaveBeenCalledWith("/people/demo-qa-1?period=30d", { scroll: false });
  });
  
  it("leaves page 1 out of the address and adds later pages", () => {
    expect(personAddress("demo-qa-1", "30d")).toBe("/people/demo-qa-1?period=30d");
    expect(personAddress("demo-qa-1", "30d", 1)).toBe("/people/demo-qa-1?period=30d");
    expect(personAddress("demo-qa-1", "30d", 3)).toBe("/people/demo-qa-1?period=30d&page=3");
  });

  it("goes back to records page 1 when the period changes", async () => {
    vi.mocked(fetchPeople).mockResolvedValue(SAMPLE);
    render(<PeopleView personRef="demo-qa-1" period="7d" page={3} />);

    fireEvent.click(await screen.findByRole("button", { name: "30 days" }));

    expect(push).toHaveBeenCalledWith("/people/demo-qa-1?period=30d", { scroll: false });
  });
  
  it("explains a failure and offers to try again", async () => {
    vi.mocked(fetchPeople).mockRejectedValue(new Error("The FlowCandor data service is not responding."));
    render(<PeopleView />);

    const alert = await screen.findByRole("alert");

    expect(alert.textContent).toContain("The people list could not be loaded");
    expect(alert.textContent).toContain("not responding");
    expect(screen.getByRole("button", { name: /Try again/ })).toBeTruthy();
  });
});