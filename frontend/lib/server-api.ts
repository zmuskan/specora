import "server-only";

import { headers } from "next/headers";

import { ApiError, readResponse, type ServerData } from "./api";

export const backendUrl = () => (process.env.BACKEND_URL ?? "http://localhost:8000").replace(/\/$/, "");

/** Read from the API while rendering on the server. */
export async function load<K extends keyof ServerData>(
  route: K,
  options: { path?: string; query?: URLSearchParams; body?: unknown } = {},
): Promise<ServerData[K]> {
  const query = options.query?.size ? `?${options.query}` : "";
  // Passed on so the API's rate limit applies to the visitor, not to this server.
  const forwarded = (await headers()).get("x-forwarded-for");
  let response: Response;
  try {
    response = await fetch(`${backendUrl()}/api${options.path ?? route}${query}`, {
      method: options.body === undefined ? "GET" : "POST",
      headers: {
        ...(options.body === undefined ? {} : { "content-type": "application/json" }),
        ...(forwarded ? { "x-forwarded-for": forwarded } : {}),
      },
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      cache: "no-store",
      signal: AbortSignal.timeout(15_000),
    });
  } catch {
    throw new ApiError(503, "unavailable", "The shop is temporarily unavailable. Please try again in a moment.");
  }
  return readResponse<ServerData[K]>(response);
}
