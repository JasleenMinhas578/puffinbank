import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { AuditEntry } from "@/lib/types";

export const metadata: Metadata = { title: "Audit log" };

const ACTIONS: Record<string, string> = {
  "transfer.completed": "Sent a transfer",
  "transfer.held": "Transfer held by the fraud check",
  "fraud_alert.approved": "Approved a held transfer",
  "fraud_alert.rejected": "Rejected a held transfer",
  "card.frozen": "Froze a card",
  "card.unfrozen": "Unfroze a card",
  "card.unfreeze_requested": "Requested a card unfreeze",
  "approval.approved": "Approved a request",
  "approval.rejected": "Rejected a request",
  "dispute.opened": "Opened a dispute",
  "agent.get_balance": "Read balances",
  "agent.list_transactions": "Read transactions",
  "agent.search_policies": "Searched policies",
  "agent.tool_refused": "Request refused",
};

function describe(entry: AuditEntry): string {
  const detail = entry.detail ?? {};
  if (typeof detail.amount_cents === "number") return formatCents(detail.amount_cents);
  if (typeof detail.last4 === "string") return `Card •••• ${detail.last4}`;
  if (typeof detail.reason === "string") return detail.reason;
  if (typeof detail.query === "string") return `"${detail.query}"`;
  return "";
}

export default async function AuditPage() {
  const user = await requireUser();
  if (user.role !== "admin") redirect(user.role === "customer" ? "/accounts" : "/staff");
  const entries = await api<AuditEntry[]>("/admin/audit?limit=200");
  return (
    <>
      <h1>Audit log</h1>
      <p style={{ margin: "var(--space-3) 0 var(--space-4)" }}>
        Every action that changes something, and everything the assistant does, newest first. Entries can be added but never changed or deleted.
      </p>
      <div className="tablewrap">
        {entries.length === 0 ? (
          <p className="empty"><strong>Nothing has been logged yet.</strong>Send a transfer or use the assistant as a customer, then come back.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th scope="col">When</th><th scope="col">Who</th><th scope="col">Role</th><th scope="col">What</th><th scope="col">Detail</th><th scope="col">Through the assistant</th></tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={entry.id}>
                  <td className="nowrap">{formatDateTime(entry.created_at)}</td>
                  <td className="nowrap">{entry.actor_name ?? "Unknown"}</td>
                  <td>{entry.actor_role}</td>
                  <td>{ACTIONS[entry.action] ?? entry.action}</td>
                  <td>{describe(entry)}</td>
                  <td>{entry.via_agent ? "Yes" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
