import "server-only";

import { redirect } from "next/navigation";

import { cookies } from "next/headers";

import { api, ApiError, SESSION_COOKIE } from "./api";
import type { User } from "./types";

/** The logged-in user, or a redirect to the login page. */
export async function requireUser(): Promise<User> {
  // No session cookie means not logged in: go to the login page without asking the backend,
  // so this works even when the backend is unreachable.
  if (!(await cookies()).get(SESSION_COOKIE)?.value) redirect("/login");
  try {
    return await api<User>("/me");
  } catch (error) {
    if (error instanceof ApiError && (error.status === 401 || error.status === 404)) redirect("/login");
    throw error;
  }
}

export function homeFor(role: User["role"]): string {
  return { customer: "/accounts", employee: "/staff/fraud", admin: "/staff/audit" }[role];
}
