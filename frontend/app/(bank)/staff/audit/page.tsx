import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Flag } from "lucide-react";

import { PageHead } from "@/components/PageHead";
import { Pages, paginate } from "@/components/Pages";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { AdminSummary, AuditEntry } from "@/lib/types";

export const metadata: Metadata = { title: "Oversight" };

const ACTIONS: Record<string, string> = {
  "transfer.completed": "Sent a transfer",
  "transfer.held": "Transfer held by the fraud check",
  "fraud_alert.approved": "Approved a held transfer",
  "fraud_alert.rejected": "Rejected a held transfer",
  "card.frozen": "Froze a card",
  "card.unfrozen": "Unfroze a card",
  "card.unfreeze_requested": "Asked to unfreeze a card",
  "approval.approved": "Approved an unfreeze request",
  "approval.rejected": "Rejected an unfreeze request",
  "dispute.opened": "Opened a dispute",
  "login.failed": "Wrong password at login",
  "agent.input_withheld": "A card number or PIN was removed from a chat message",
  "model.trained": "Trained a fraud model",
  "model.activated": "Switched live scoring to a model",
  "model.rules_restored": "Switched live scoring back to the rules",
  "investment.bought": "Bought a fund",
  "investment.sold": "Sold a fund",
  "agent.list_funds": "Assistant read the funds",
  "agent.get_portfolio": "Assistant read investments",
  "agent.get_balance": "Assistant read balances",
  "agent.list_transactions": "Assistant read transactions",
  "agent.search_policies": "Assistant searched policies",
  "agent.list_held_transfers": "Assistant read the fraud queue",
  "agent.list_unfreeze_requests": "Assistant read the approvals queue",
  "agent.list_audit_log": "Assistant read the audit log",
  "agent.tool_refused": "Assistant was refused an action",
  "agent.reply_rejected": "Assistant reply blocked: made-up figures",
};

// The red flags, in the order an admin would want them, with what each one means.
const FLAGS = [
  { action: "transfer.held", name: "Transfers held by the fraud check", means: "The check stopped a transfer before money moved." },
  { action: "fraud_alert.rejected", name: "Held transfers an employee rejected", means: "A person agreed it looked wrong and cancelled it." },
  { action: "login.failed", name: "Wrong passwords at login", means: "Five in 15 minutes from one visitor locks that visitor out." },
  { action: "agent.tool_refused", name: "Assistant actions refused", means: "The assistant tried something outside its tools or its user\u2019s permissions." },
  { action: "agent.reply_rejected", name: "Assistant replies blocked", means: "A reply contained an amount or account number it never looked up." },
  { action: "dispute.opened", name: "Disputes opened", means: "A customer says a transfer was wrong." },
  { action: "approval.rejected", name: "Unfreeze requests rejected", means: "An employee refused to unfreeze a card." },
];

const FILTERS = [
  { show: "all", label: "Everything" }, { show: "flags", label: "Red flags" }, { show: "assistant", label: "Through the assistant" },
  { show: "money", label: "Transfers and disputes" }, { show: "cards", label: "Cards and approvals" }, { show: "logins", label: "Failed logins" },
];

function describe(entry: AuditEntry): string {
  const detail = entry.detail ?? {};
  if (entry.action === "login.failed") return entry.target_id ?? "";
  if (entry.action === "agent.tool_refused") return `${entry.target_id}: ${typeof detail.reason === "string" ? detail.reason : ""}`;
  if (typeof detail.amount_cents === "number") return `${formatCents(detail.amount_cents)}${typeof detail.to_account_number === "string" ? ` to ${detail.to_account_number}` : ""}`;
  if (typeof detail.last4 === "string") return `Card •••• ${detail.last4}`;
  if (typeof detail.reason === "string") return detail.reason;
  if (typeof detail.query === "string") return `"${detail.query}"`;
  return "";
}

export default async function AuditPage({ searchParams }: { searchParams: Promise<{ show?: string; role?: string; days?: string; q?: string; page?: string }> }) {
  const user = await requireUser();
  if (user.role !== "admin") redirect(user.role === "customer" ? "/accounts" : "/staff");
  const params = await searchParams;
  const { show: requested, q = "", page: requestedPage } = params;
  // Only known values reach the API. Anything else in the address bar is ignored.
  const role = ["customer", "employee", "admin", "unknown"].includes(params.role ?? "") ? params.role! : "";
  const days = /^\d{1,3}$/.test(params.days ?? "") ? params.days! : "";
  const extra = new URLSearchParams({ ...(role ? { role } : {}), ...(days ? { days } : {}), ...(q ? { q } : {}) });
  const show = FILTERS.some((filter) => filter.show === requested) ? requested! : "all";
  const [summary, entries] = await Promise.all([
    api<AdminSummary>("/admin/summary"),
    api<AuditEntry[]>(`/admin/audit?limit=200&show=${show}&${extra}`),
  ]);
  const { page, pages, shown } = paginate(entries, requestedPage, 25);
  const waiting = [
    { label: "Transfers held for review", value: summary.waiting.held_transfers },
    { label: "Unfreeze requests waiting", value: summary.waiting.unfreeze_requests },
    { label: "Open disputes", value: summary.waiting.open_disputes },
    { label: "Cards frozen", value: summary.waiting.frozen_cards },
  ];

  return (
    <>
      <PageHead title="Oversight">
        What needs attention, the red flags from the last 30 days, and the full audit log. Entries can be added but never changed or deleted.
      </PageHead>

      <h2 className="caption caption--first">Waiting on a person right now</h2>
      <dl className="tiles">
        {waiting.map((item) => <div key={item.label}><dt>{item.label}</dt><dd>{item.value}</dd></div>)}
      </dl>

      {summary.repeated_logins.length > 0 && (
        <div className="message message--held" role="status">
          <Flag size={16} aria-hidden="true" />
          <span>
            <strong>Repeated wrong passwords.</strong>{" "}
            {summary.repeated_logins.map((r) => `${r.email}: ${r.attempts} within an hour, last ${formatDateTime(r.last_attempt)}`).join(". ")}.
          </span>
        </div>
      )}

      <div className="split split--even">
        <div>
          <h2 className="caption">Red flags, last 30 days</h2>
          <div className="tablewrap">
            <table className="table">
              <thead><tr><th scope="col">Flag</th><th scope="col">What it means</th><th scope="col" className="num">Count</th></tr></thead>
              <tbody>
                {FLAGS.map((flag) => (
                  <tr key={flag.action}>
                    <td className="strong">{flag.name}</td>
                    <td className="muted">{flag.means}</td>
                    <td className="num strong">{summary.flags[flag.action] ?? 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div>
          <h2 className="caption">Language model calls, last 30 days</h2>
          <div className="tablewrap">
            {summary.models.length === 0 ? (
              <p className="empty"><strong>No model calls yet.</strong>Ask Puffin something, then come back.</p>
            ) : (
              <table className="table">
                <thead><tr><th scope="col">Provider and model</th><th scope="col" className="num">Calls</th><th scope="col" className="num">Failed</th><th scope="col" className="num">Average time</th></tr></thead>
                <tbody>
                  {summary.models.map((m) => (
                    <tr key={m.provider + m.model}>
                      <td><span className="strong">{m.provider}</span><div className="mono muted">{m.model}</div></td>
                      <td className="num">{m.calls}</td>
                      <td className="num">{m.failed}</td>
                      <td className="num">{(m.average_ms / 1000).toFixed(1)} s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          <p className="hint">A failed call to the first provider is retried once on the second. Both attempts are logged.</p>
        </div>
      </div>

      <h2 className="caption" id="log">Audit log, newest first</h2>
      <nav className="filters" aria-label="Filter the audit log">
        {FILTERS.map((filter) => (
          <Link key={filter.show} href={`/staff/audit?show=${filter.show}${extra.size ? `&${extra}` : ""}#log`} aria-current={filter.show === show ? "true" : undefined}>{filter.label}</Link>
        ))}
      </nav>
      <form className="filterbar" action="/staff/audit#log" role="search" aria-label="Search the audit log">
        <input type="hidden" name="show" value={show} />
        <div className="filterbar__search">
          <label htmlFor="audit-q">Search</label>
          <input id="audit-q" name="q" className="input" type="search" defaultValue={q} placeholder="A name, an email or an action" />
        </div>
        <div>
          <label htmlFor="audit-role">Who</label>
          <select id="audit-role" name="role" className="input" defaultValue={role}>
            <option value="">Anyone</option><option value="customer">Customers</option><option value="employee">Employees</option><option value="admin">Admins</option><option value="unknown">Not logged in</option>
          </select>
        </div>
        <div>
          <label htmlFor="audit-days">Period</label>
          <select id="audit-days" name="days" className="input" defaultValue={days}>
            <option value="">All dates</option><option value="1">Last 24 hours</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option>
          </select>
        </div>
        <button type="submit" className="button button--quiet">Apply filters</button>
        {(extra.size > 0 || show !== "all") && <Link href="/staff/audit#log" className="linkbutton">Clear filters</Link>}
      </form>
      <div className="tablewrap">
        {entries.length === 0 ? (
          <p className="empty"><strong>Nothing matches this filter.</strong>Choose Everything to see the whole log.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th scope="col">When</th><th scope="col">Who</th><th scope="col">What happened</th><th scope="col">Detail</th><th scope="col">Assistant</th><th scope="col">Flag</th></tr>
            </thead>
            <tbody>
              {shown.map((entry) => (
                <tr key={entry.id} data-status={entry.red_flag ? "held" : undefined}>
                  <td className="nowrap">{formatDateTime(entry.created_at)}</td>
                  <td className="nowrap">{entry.actor_name ?? "Not logged in"}<div className="muted">{entry.actor_role}</div></td>
                  <td>{ACTIONS[entry.action] ?? entry.action}</td>
                  <td>{describe(entry)}</td>
                  <td>{entry.via_agent ? "Yes" : "No"}</td>
                  <td>{entry.red_flag ? <span className="status status--held"><Flag size={14} aria-hidden="true" />Red flag</span> : <span className="muted">None</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <Pages page={page} pages={pages} label="Audit log pages" href={(n) => `/staff/audit?show=${show}${extra.size ? `&${extra}` : ""}&page=${n}#log`} />
      <p className="hint">{entries.length === 200 ? "Showing the newest 200 matching entries. Narrow the filters to see older ones." : `${entries.length} matching ${entries.length === 1 ? "entry" : "entries"}.`}</p>
    </>
  );
}
