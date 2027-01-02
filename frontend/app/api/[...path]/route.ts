import type { NextRequest } from "next/server";

import { failure } from "@/lib/api";
import { backendUrl } from "@/lib/server-api";

/** Forward /api calls to the backend, so cookies stay first-party and its address is set at run time. */
async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const target = `${backendUrl()}/api/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`;
  const headers = new Headers();
  for (const name of ["content-type", "cookie", "x-forwarded-for", "x-request-id"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  try {
    const response = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === "GET" ? undefined : await request.arrayBuffer(),
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(path[0] === "chat" ? 30_000 : 18_000),
    });
    const passed = new Headers();
    for (const name of ["content-type", "set-cookie", "retry-after", "x-request-id", "cache-control"]) {
      const value = response.headers.get(name);
      if (value) passed.set(name, value);
    }
    return new Response(response.body, { status: response.status, headers: passed });
  } catch (error) {
    const { code, message, status } = failure(error, "The shop is temporarily unavailable. Please try again in a moment.");
    return Response.json({ error: code, message }, { status });
  }
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE };
