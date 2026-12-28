import "server-only";

import { cookies } from "next/headers";

// The browser never talks to the backend. Next.js server code does, adding
// the login token from an httpOnly cookie that page JavaScript cannot read.

export const SESSION_COOKIE = "pb_session";
const BACKEND_URL = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, init: { method?: string; body?: unknown; token?: string | null } = {}): Promise<T> {
  const token = init.token === undefined ? (await cookies()).get(SESSION_COOKIE)?.value : init.token;
  let response: Response;
  try {
    response = await fetch(`${BACKEND_URL}${path}`, {
      method: init.method ?? "GET",
      headers: {
        ...(init.body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
      cache: "no-store", // balances must never be served from a cache
    });
  } catch {
    throw new ApiError(503, "unreachable", "PuffinBank's server did not respond. Try again in a moment.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = data?.error;
    throw new ApiError(
      response.status,
      error?.code ?? "error",
      error?.message ?? "Something went wrong on PuffinBank's server. Nothing was changed.",
    );
  }
  return data as T;
}
