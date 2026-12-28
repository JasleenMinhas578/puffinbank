"use server";

// Server Actions: functions the browser can call that run on the Next.js
// server. Forms post to them, so the login token stays out of page JavaScript.

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";

import { api, ApiError, SESSION_COOKIE } from "./api";
import { formatCents, parseDollars, reference } from "./money";
import { homeFor } from "./session";
import type { TransferResult, User } from "./types";

export type LoginState = { error?: string; email?: string };

export async function login(_previous: LoginState, form: FormData): Promise<LoginState> {
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  if (!email || !password) return { error: "Enter your email and password.", email };

  let result: { access_token: string; user: User };
  try {
    result = await api("/auth/login", { method: "POST", body: { email, password }, token: null });
  } catch (error) {
    return { error: error instanceof ApiError ? error.message : "Could not log in. Try again.", email };
  }

  (await cookies()).set(SESSION_COOKIE, result.access_token, {
    httpOnly: true, // page JavaScript cannot read it
    secure: process.env.NODE_ENV === "production", // HTTPS only once deployed
    sameSite: "lax", // not sent on cross-site form posts
    path: "/",
    maxAge: 60 * 60 * 8,
  });
  redirect(homeFor(result.user.role));
}

export async function logout(): Promise<void> {
  (await cookies()).delete(SESSION_COOKIE);
  redirect("/login");
}

export type TransferState = {
  outcome?: "completed" | "held" | "error";
  message?: string;
  fieldErrors?: { to?: string; amount?: string };
};

export async function sendMoney(_previous: TransferState, form: FormData): Promise<TransferState> {
  const from = String(form.get("from_account_id") ?? "");
  const to = String(form.get("to_account_number") ?? "").trim().toUpperCase();
  const cents = parseDollars(String(form.get("amount") ?? ""));
  const key = String(form.get("idempotency_key") ?? "");

  const fieldErrors: TransferState["fieldErrors"] = {};
  if (!to) fieldErrors.to = "Enter the account number to send to, for example PB10000233.";
  if (cents === null) fieldErrors.amount = "Enter an amount in dollars and cents, for example 250.00.";
  else if (cents === 0) fieldErrors.amount = "The amount must be more than $0.00.";
  if (fieldErrors.to || fieldErrors.amount) return { outcome: "error", fieldErrors };

  let result: TransferResult;
  try {
    result = await api<TransferResult>("/transfers", {
      method: "POST",
      body: { from_account_id: from, to_account_number: to, amount_cents: cents, idempotency_key: key },
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    const message = error instanceof ApiError ? error.message : "The transfer could not be sent.";
    return { outcome: "error", message: `${message} No money has moved.` };
  }

  revalidatePath("/accounts");
  const amount = formatCents(result.amount_cents);
  if (result.status === "held") {
    return {
      outcome: "held",
      message: `Your ${amount} transfer to ${result.to_account_number} is held for review. No money has moved yet. A PuffinBank employee will approve or reject it. Reference ${reference(result.id)}.`,
    };
  }
  return {
    outcome: "completed",
    message: `Sent ${amount} to ${result.to_account_number}. Reference ${reference(result.id)}.`,
  };
}

export type DecisionState = { error?: string };

/** An employee approves or rejects a held transfer. */
export async function decideAlert(_previous: DecisionState, form: FormData): Promise<DecisionState> {
  const id = String(form.get("alert_id") ?? "");
  const decision = String(form.get("decision") ?? "");
  try {
    await api(`/fraud/alerts/${id}/decision`, { method: "POST", body: { decision } });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { error: error instanceof ApiError ? error.message : "The decision could not be saved. Nothing was changed." };
  }
  revalidatePath("/staff/fraud");
  return {};
}
