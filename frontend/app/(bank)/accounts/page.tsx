import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { randomUUID } from "node:crypto";

import { StatusLabel } from "@/components/StatusLabel";
import { api } from "@/lib/api";
import { ACCOUNT_TYPE_NAMES, formatCents, formatDateTime, formatSigned, reference } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { Account, History } from "@/lib/types";

import { SendMoneyForm } from "./SendMoneyForm";

export const metadata: Metadata = { title: "Accounts and transfers" };

export default async function AccountsPage({ searchParams }: { searchParams: Promise<{ account?: string }> }) {
  const user = await requireUser();
  if (user.role !== "customer") redirect("/staff");

  const accounts = await api<Account[]>("/accounts");
  if (accounts.length === 0) {
    return (
      <>
        <h1>Your accounts</h1>
        <div className="tablewrap" style={{ marginTop: "var(--space-4)" }}>
          <p className="empty"><strong>You have no accounts yet.</strong>Accounts in this demo are created by the seed script, not in the app.</p>
        </div>
      </>
    );
  }

  const { account: requested } = await searchParams;
  const selected = accounts.find((account) => account.id === requested) ?? accounts[0];
  const history = await api<History>(`/accounts/${selected.id}/transactions?limit=50`);

  return (
    <div className="split">
      <div>
        <h1>Your accounts</h1>
        <div className="tablewrap" style={{ marginTop: "var(--space-4)" }}>
          <table className="table">
            <thead>
              <tr><th scope="col">Type</th><th scope="col">Account number</th><th scope="col" className="hide-narrow">Card</th><th scope="col">Status</th><th scope="col" className="num">Balance</th></tr>
            </thead>
            <tbody>
              {accounts.map((account) => (
                <tr key={account.id} aria-current={account.id === selected.id ? "true" : undefined}>
                  <td>{ACCOUNT_TYPE_NAMES[account.account_type]}</td>
                  <td className="mono">
                    {accounts.length > 1 && account.id !== selected.id
                      ? <Link href={`/accounts?account=${account.id}`} aria-label={`Show history for ${account.account_number}`}>{account.account_number}</Link>
                      : account.account_number}
                  </td>
                  <td className="mono hide-narrow">
                    {account.cards.map((card) => `•••• ${card.last4}${card.status === "frozen" ? " (frozen)" : ""}`).join(", ") || "No card"}
                  </td>
                  <td><StatusLabel status={account.status} /></td>
                  <td className="num strong">{formatCents(account.balance_cents)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {accounts.length > 1 && <p className="hint">Select an account number to see its history.</p>}

        <h2 className="caption">
          {ACCOUNT_TYPE_NAMES[selected.account_type]} account <span className="mono">{selected.account_number}</span> · newest first
        </h2>
        <div className="tablewrap">
          {history.transactions.length === 0 ? (
            <p className="empty"><strong>No transactions on this account yet.</strong>Money you send or receive will appear here.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Date</th><th scope="col" className="hide-narrow">Reference</th>
                  <th scope="col">To or from</th><th scope="col">Status</th><th scope="col" className="num">Amount</th>
                </tr>
              </thead>
              <tbody>
                {history.transactions.map((t) => (
                  <tr key={t.id} data-status={t.status}>
                    <td className="nowrap">{formatDateTime(t.created_at)}</td>
                    <td className="mono hide-narrow">{reference(t.id)}</td>
                    <td className="nowrap">{t.direction === "out" ? "To " : "From "}<span className="mono">{t.counterparty_account_number}</span></td>
                    <td><StatusLabel status={t.status} /></td>
                    <td className={`num ${t.direction === "in" ? "money--in" : ""}`}>{formatSigned(t.amount_cents, t.direction)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* A new request key per page render: a double-click reuses it, a new transfer gets a new one. */}
      <SendMoneyForm accounts={accounts} defaultFrom={selected.status === "active" ? selected.id : (accounts.find((a) => a.status === "active") ?? selected).id} requestKey={randomUUID()} />
    </div>
  );
}
