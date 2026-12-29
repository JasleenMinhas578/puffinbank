import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { randomUUID } from "node:crypto";

import { PageHead } from "@/components/PageHead";
import { StatusLabel } from "@/components/StatusLabel";
import { api } from "@/lib/api";
import { ACCOUNT_TYPE_NAMES, formatCents } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { Account, History, Transaction } from "@/lib/types";

import { AskPuffinButton, CardControl } from "./CardControl";
import { Statement } from "./Statement";
import { SendMoneyForm } from "./SendMoneyForm";

export const metadata: Metadata = { title: "Accounts and transfers" };

/** Totals the last 30 days of completed money in and out. */
function summarise(transactions: Transaction[]) {
  const asOf = Date.now();
  let moneyIn = 0;
  let moneyOut = 0;
  for (const t of transactions) {
    if (t.status === "completed" && new Date(t.created_at).getTime() >= asOf - 30 * 24 * 60 * 60 * 1000) {
      if (t.direction === "in") moneyIn += t.amount_cents;
      else moneyOut += t.amount_cents;
    }
  }
  return { asOf, moneyIn, moneyOut };
}

export default async function AccountsPage({ searchParams }: { searchParams: Promise<{ account?: string }> }) {
  const user = await requireUser();
  if (user.role !== "customer") redirect("/staff");

  const accounts = await api<Account[]>("/accounts");
  if (accounts.length === 0) {
    return (
      <>
        <PageHead title="Your accounts" />
        <div className="tablewrap">
          <p className="empty"><strong>You have no accounts yet.</strong>Accounts in this demo are created by the seed script, not in the app.</p>
        </div>
      </>
    );
  }

  const { account: requested } = await searchParams;
  const selected = accounts.find((account) => account.id === requested) ?? accounts[0];
  const history = await api<History>(`/accounts/${selected.id}/transactions?limit=200`);

  const { asOf, moneyIn, moneyOut } = summarise(history.transactions);


  return (
    <>
    <PageHead title={`Hello, ${user.full_name.split(" ")[0]}.`}>Pick an account to see its history, or send money from the form.</PageHead>
    <div className="split">
      <div>
        <h2 className="visually-hidden">Your accounts</h2>
        <ul className="accts">
          {accounts.map((account) => {
            const current = account.id === selected.id;
            const card = account.cards[0];
            return (
              <li key={account.id}>
                <Link href={`/accounts?account=${account.id}`} className="acct" aria-current={current ? "true" : undefined}>
                  <span className="acct__type">{ACCOUNT_TYPE_NAMES[account.account_type]}</span>
                  <span className="acct__number mono">{account.account_number}</span>
                  <span className="acct__balance">{formatCents(account.balance_cents)}</span>
                  <span className="acct__foot">
                    <StatusLabel status={account.status} />
                    <span>{card ? <>Card <span className="mono">•••• {card.last4}</span>{card.status === "frozen" ? " · frozen" : ""}</> : "No card"}</span>
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
        <div className="quick">
          <a href="#send" className="button button--primary">Send money</a>
          <AskPuffinButton />
          <Link href="/ask" className="button button--quiet">Policy questions</Link>
        </div>

        {selected.cards.map((card) => <CardControl key={card.id} card={card} />)}

        <div className="statement__head">
          <h2>
            {ACCOUNT_TYPE_NAMES[selected.account_type]} account <span className="mono">{selected.account_number}</span>
          </h2>
          <dl className="inout">
            <div><dt>Money in, last 30 days</dt><dd className="money--in">{formatCents(moneyIn)}</dd></div>
            <div><dt>Money out, last 30 days</dt><dd>{formatCents(moneyOut)}</dd></div>
          </dl>
        </div>
        <Statement key={selected.id} transactions={history.transactions} asOf={asOf} />
      </div>

      {/* A new request key per page render: a double-click reuses it, a new transfer gets a new one. */}
      <SendMoneyForm key={selected.id} accounts={accounts} defaultFrom={selected.status === "active" ? selected.id : (accounts.find((a) => a.status === "active") ?? selected).id} requestKey={randomUUID()} />
    </div>
    </>
  );
}
