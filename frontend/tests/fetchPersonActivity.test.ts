import { afterEach, describe, expect, it, vi } from "vitest";

import { TEAM_ID, fetchPersonActivity } from "../lib/api";

function fakeResponse(status: number, body: unknown) {
  return { ok: status >= 200 && status < 300, status, json: async () => body } as Response;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("fetchPersonActivity", () => {
  it("asks for one person, one period, and page 1 by default", async () => {
    const fetchMock = vi.fn().mockResolvedValue(fakeResponse(200, {}));
    vi.stubGlobal("fetch", fetchMock);

    await fetchPersonActivity("demo-qa-1", "30d");

    expect(fetchMock).toHaveBeenCalledWith(
      `/api/v1/teams/${TEAM_ID}/people/demo-qa-1/activity?period=30d&page=1`,
      expect.anything(),
    );
  });

  it("asks for a later page when given one", async () => {
    const fetchMock = vi.fn().mockResolvedValue(fakeResponse(200, {}));
    vi.stubGlobal("fetch", fetchMock);

    await fetchPersonActivity("demo-dev-1", "12m", 3);

    expect(fetchMock).toHaveBeenCalledWith(
      `/api/v1/teams/${TEAM_ID}/people/demo-dev-1/activity?period=12m&page=3`,
      expect.anything(),
    );
  });

  it("makes an odd person ref safe before putting it in the address", async () => {
    const fetchMock = vi.fn().mockResolvedValue(fakeResponse(200, {}));
    vi.stubGlobal("fetch", fetchMock);

    await fetchPersonActivity("../overview", "7d");

    expect(fetchMock).toHaveBeenCalledWith(
      `/api/v1/teams/${TEAM_ID}/people/..%2Foverview/activity?period=7d&page=1`,
      expect.anything(),
    );
  });

  it("passes on the backend's message for a person who cannot be viewed", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(fakeResponse(404, { detail: "Person not found." })));

    await expect(fetchPersonActivity("demo-removed", "30d")).rejects.toThrow("Person not found.");
  });
});