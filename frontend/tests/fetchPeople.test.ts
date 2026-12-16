import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, TEAM_ID, fetchPeople } from "../lib/api";

/** A stand-in for the browser's Response, with only the parts our code reads. */
function fakeResponse(status: number, body: unknown) {
  return { ok: status >= 200 && status < 300, status, json: async () => body } as Response;
}

const SAMPLE = {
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
  vi.unstubAllGlobals();
});

describe("fetchPeople", () => {
  it("asks the backend for this team's people list and returns it", async () => {
    const fetchMock = vi.fn().mockResolvedValue(fakeResponse(200, SAMPLE));
    vi.stubGlobal("fetch", fetchMock);

    const result = await fetchPeople();

    expect(fetchMock).toHaveBeenCalledWith(`/api/v1/teams/${TEAM_ID}/people`, expect.anything());
    expect(result.people.map((person) => person.display_name)).toEqual(["Demo Developer 1", "Demo QA 1"]);
  });

  it("passes on the backend's own message, such as an unknown team", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(fakeResponse(404, { detail: "Team not found." })));

    await expect(fetchPeople()).rejects.toThrow("Team not found.");
  });

  it("explains plainly when the backend is not running", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

    const error = await fetchPeople().catch((failure: unknown) => failure);

    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(0);
  });
});