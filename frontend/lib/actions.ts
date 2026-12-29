"use server";

// Server Actions: functions the browser can call that run on the Next.js
// server. Forms post to them, so the login token stays out of page JavaScript.

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";

import { api, ApiError, SESSION_COOKIE } from "./api";
import { formatCents, parseDollars, reference } from "./money";
import { homeFor } from "./session";
import type { AgentTrace, AgentReply, PolicyAnswer } from "./types";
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

export type PinState = { error?: string; email?: string };

/** From the support chat: a customer verifies with email and PIN and gets a short, limited session.
    The PIN goes from this form straight to the bank's check. It is never part of a chat message. */
export async function verifyPin(_previous: PinState, form: FormData): Promise<PinState> {
  const email = String(form.get("email") ?? "").trim();
  const pin = String(form.get("pin") ?? "");
  if (!email || !/^\d{4,6}$/.test(pin)) return { error: "Enter your email and your 4 to 6 digit PIN.", email };

  let result: { access_token: string; user: User };
  try {
    result = await api("/auth/pin", { method: "POST", body: { email, pin }, token: null });
  } catch (error) {
    return { error: error instanceof ApiError ? error.message : "Could not verify. Try again.", email };
  }
  (await cookies()).set(SESSION_COOKIE, result.access_token, {
    httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/",
    maxAge: 60 * 10, // a PIN session is short
  });
  redirect("/accounts");
}

/** One question from the public support chat. No login: general answers only. */
export async function askSupport(question: string): Promise<{ ok: true; text: string; notes: string[]; needsIdentity: boolean } | { ok: false; error: string }> {
  try {
    const result = await api<PolicyAnswer>("/public/chat", { method: "POST", body: { question }, token: null });
    return { ok: true, text: result.answer, needsIdentity: result.needs_identity === true, notes: result.sources.map((s) => `Source: ${s.doc_title}, "${s.section}"`) };
  } catch (error) {
    return { ok: false, error: error instanceof ApiError ? error.message : "The support chat could not be reached. Try again." };
  }
}

export async function logout(): Promise<void> {
  // Cancel the token on the server too, so a copy of it stops working. If that fails, still clear the cookie.
  try {
    await api("/auth/logout", { method: "POST" });
  } catch { /* the cookie is removed either way */ }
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
  const description = String(form.get("description") ?? "").trim().slice(0, 80);

  const fieldErrors: TransferState["fieldErrors"] = {};
  if (!to) fieldErrors.to = "Enter the account number to send to, for example PB10000233.";
  else if (!/^PB[A-Z0-9]{8}$/.test(to)) fieldErrors.to = "Account numbers are PB followed by 8 characters, for example PB10000233.";
  if (cents === null) fieldErrors.amount = "Enter an amount in dollars and cents, for example 250.00.";
  else if (cents === 0) fieldErrors.amount = "The amount must be more than $0.00.";
  if (fieldErrors.to || fieldErrors.amount) return { outcome: "error", fieldErrors };

  let result: TransferResult;
  try {
    result = await api<TransferResult>("/transfers", {
      method: "POST",
      body: { from_account_id: from, to_account_number: to, amount_cents: cents, idempotency_key: key, description },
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

// Ids from a form go into a URL path, so anything that is not a plain id is refused first.
const ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export type DecisionState = { error?: string };

/** An employee approves or rejects a held transfer. */
export async function decideAlert(_previous: DecisionState, form: FormData): Promise<DecisionState> {
  const id = String(form.get("alert_id") ?? "");
  const decision = String(form.get("decision") ?? "");
  if (!ID.test(id)) return { error: "That case could not be found. Nothing was changed." };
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
  if (!ID.test(id)) return { error: "That request could not be found. Nothing was changed." };
  try {
    await api(`/approvals/${id}/decision`, { method: "POST", body: { decision } });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { error: error instanceof ApiError ? error.message : "The decision could not be saved. Nothing was changed." };
  }
  revalidatePath("/staff/approvals");
  return {};
}

export type CardState = { error?: string; done?: string };

/** A customer freezes their own card, or asks for it to be unfrozen. Unfreezing is only ever a request. */
export async function changeCard(_previous: CardState, form: FormData): Promise<CardState> {
  const id = String(form.get("card_id") ?? "");
  const step = form.get("step") === "freeze" ? "freeze" : "unfreeze-request";
  if (!ID.test(id)) return { error: "That card could not be found. Nothing was changed." };
  try {
    await api(`/cards/${id}/${step}`, { method: "POST" });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { error: error instanceof ApiError ? error.message : "That could not be done. Nothing was changed." };
  }
  revalidatePath("/accounts");
  return { done: step === "freeze" ? "The card is frozen." : "Your request was sent to a PuffinBank employee." };
}

export type ModelState = { error?: string; done?: string };

/** The admin trains a fraud model, switches one on, or goes back to the rules. */
export async function manageModel(_previous: ModelState, form: FormData): Promise<ModelState> {
  const step = String(form.get("step") ?? "");
  const version = Number(form.get("version"));
  try {
    if (step === "train") {
      const trained = await api<{ version: number }>("/admin/model/train", { method: "POST" });
      revalidatePath("/staff/model");
      return { done: `Version ${trained.version} is trained. It is not live until you switch it on.` };
    }
    // Each step is named exactly. An unclear request changes nothing, so live scoring cannot be switched by accident.
    if (step === "use" && Number.isInteger(version) && version > 0) await api(`/admin/model/use?version=${version}`, { method: "POST" });
    else if (step === "rules") await api("/admin/model/use", { method: "POST" });
    else return { error: "That could not be done. Nothing was changed." };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { error: error instanceof ApiError ? error.message : "That could not be done. Nothing was changed." };
  }
  revalidatePath("/staff/model");
  return {};
}

export type OrderState = { ok?: boolean; message?: string };

/** A customer buys or sells a fund. The server checks everything again. */
export async function placeOrder(_previous: OrderState, form: FormData): Promise<OrderState> {
  const cents = parseDollars(String(form.get("amount") ?? ""));
  const side = form.get("side") === "sell" ? "sell" : "buy";
  if (cents === null || cents < 100) return { ok: false, message: "Enter an amount of at least $1.00, for example 250.00." };
  try {
    const order = await api<{ units: string; ticker: string }>("/orders", {
      method: "POST",
      body: { account_id: String(form.get("account_id") ?? ""), fund_id: String(form.get("fund_id") ?? ""), side, amount_cents: cents, idempotency_key: String(form.get("idempotency_key") ?? "") },
    });
    revalidatePath("/invest");
    revalidatePath("/accounts");
    return { ok: true, message: `${side === "buy" ? "Bought" : "Sold"} ${Number(order.units).toFixed(4)} units of ${order.ticker} for ${formatCents(cents)}.` };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { ok: false, message: `${error instanceof ApiError ? error.message : "The order could not be placed."} Nothing was changed.` };
  }
}

export type Turn = { role: "user" | "assistant"; content: string };
export type AssistantResult =
  | { ok: true; text: string; notes: string[]; tools: string[]; trace?: AgentTrace }
  | { ok: false; error: string };

const TOOL_NAMES: Record<string, string> = {
  get_balance: "Checked your balances",
  list_transactions: "Looked up your transactions",
  search_policies: "Searched the policy documents",
  freeze_card: "Froze a card",
  open_dispute: "Opened a dispute",
  request_unfreeze: "Sent an unfreeze request to an employee",
  list_held_transfers: "Looked up the held transfers",
  list_unfreeze_requests: "Looked up the unfreeze requests",
  list_audit_log: "Read the audit log",
  list_funds: "Looked up the funds",
  get_portfolio: "Checked your investments",
};

/** One message to the assistant, with the earlier turns as plain text. */
export async function sendToAssistant(message: string, history: Turn[]): Promise<AssistantResult> {
  try {
    const result = await api<AgentReply>("/agent", { method: "POST", body: { message, history: history.slice(-6) } });
    revalidatePath("/accounts");
    return {
      ok: true,
      text: result.reply,
      trace: result.trace,
      tools: result.actions.filter((a) => a.ok).map((a) => a.tool),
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
    return { ok: true, text: result.answer, tools: [], notes: result.sources.map((s) => `Source: ${s.doc_title}, "${s.section}"`) };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) redirect("/login");
    return { ok: false, error: error instanceof ApiError ? error.message : "The question could not be answered right now." };
  }
}
