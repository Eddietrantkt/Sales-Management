import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, request } from "./api";

describe("API client", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("surfaces the FastAPI validation message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "validation_error",
              message: "Request validation failed",
              details: [{ location: ["body", "email"], message: "value is not a valid email" }],
            },
          }),
          { status: 422, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    await expect(request("/sales")).rejects.toMatchObject({
      message: "Request validation failed. email: value is not a valid email",
      status: 422,
    });
  });

  it("explains when FastAPI cannot be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));

    await expect(request("/dashboard")).rejects.toEqual(
      new ApiError("Cannot reach the CRM API. Start FastAPI and try again.", 0),
    );
  });

  it("explains a development proxy failure without hiding the HTTP status", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("proxy error", { status: 500, headers: { "Content-Type": "text/plain" } }),
      ),
    );

    await expect(request("/dashboard")).rejects.toMatchObject({
      message: "The CRM API is unavailable. Check that FastAPI and PostgreSQL are running.",
      status: 500,
    });
  });
});
