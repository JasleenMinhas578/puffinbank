import "server-only";

import { redirect } from "next/navigation";

import { api, ApiError } from "./api";
import type { User } from "./types";

/** The logged-in user, or a redirect to the login page. */
export async function requireUser(): Promise<User> {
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
