"use server";

// Server Actions: functions the browser can call that run on the Next.js
// server. Forms post to them, so the login token stays out of page JavaScript.

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";

import { api, ApiError, SESSION_COOKIE } from "./api";
import { formatCents, parseDollars, reference } from "./money";
import { homeFor } from "./session";
import type { AgentReply, PolicyAnswer } from "./types";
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

/** An employee approves or rejects a request the assistant (or a customer) made. */
export async function decideApproval(_previous: DecisionState, form: FormData): Promise<DecisionState> {
  const id = String(form.get("alert_id") ?? "");
  const decision = String(form.get("decision") ?? "");
  try {
    await api(`/approvals/${id}/decision`, { method: "POST", body: { decision } });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { error: error instanceof ApiError ? error.message : "The decision could not be saved. Nothing was changed." };
  }
  revalidatePath("/staff/approvals");
  return {};
}

export type Turn = { role: "user" | "assistant"; content: string };
export type AssistantResult =
  | { ok: true; text: string; notes: string[] }
  | { ok: false; error: string };

const TOOL_NAMES: Record<string, string> = {
  get_balance: "Checked your balances",
  list_transactions: "Looked up your transactions",
  search_policies: "Searched the policy documents",
  freeze_card: "Froze a card",
  open_dispute: "Opened a dispute",
  request_unfreeze: "Sent an unfreeze request to an employee",
};

/** One message to the assistant, with the earlier turns as plain text. */
export async function sendToAssistant(message: string, history: Turn[]): Promise<AssistantResult> {
  try {
    const result = await api<AgentReply>("/agent", { method: "POST", body: { message, history: history.slice(-6) } });
    revalidatePath("/accounts");
    return {
      ok: true,
      text: result.reply,
      notes: result.actions.map((a) => (a.ok ? TOOL_NAMES[a.tool] ?? a.tool : `Refused: ${TOOL_NAMES[a.tool]?.toLowerCase() ?? a.tool}`)),
    };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { ok: false, error: error instanceof ApiError ? error.message : "The assistant could not be reached. Nothing was changed." };
  }
}

/** One policy question, answered only from the policy documents. */
export async function askPolicy(question: string): Promise<AssistantResult> {
  try {
    const result = await api<PolicyAnswer>("/chat", { method: "POST", body: { question } });
    return { ok: true, text: result.answer, notes: result.sources.map((s) => `Source: ${s.doc_title}, "${s.section}"`) };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { ok: false, error: error instanceof ApiError ? error.message : "The question could not be answered right now." };
  }
}
