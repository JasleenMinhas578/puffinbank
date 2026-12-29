import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { ArrowRight, Clock } from "lucide-react";

import { PageHead } from "@/components/PageHead";
import { Pages, paginate } from "@/components/Pages";
import { StatusLabel } from "@/components/StatusLabel";
import { decideAlert } from "@/lib/actions";
import { api } from "@/lib/api";
import { formatCents, formatDateTime, reference } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { FraudAlert } from "@/lib/types";

import { DecisionButtons } from "./DecisionButtons";

export const metadata: Metadata = { title: "Fraud review" };

const HOLD_AT = 0.5;
const HIGH_RISK = 0.8;

export default async function FraudReviewPage({ searchParams }: { searchParams: Promise<{ risk?: string; decided?: string; page?: string }> }) {
  const user = await requireUser();
  if (user.role !== "employee") redirect(user.role === "customer" ? "/accounts" : "/staff");
  const [open, approved, rejected] = await Promise.all([
    api<FraudAlert[]>("/fraud/alerts?status=open"),
    api<FraudAlert[]>("/fraud/alerts?status=approved"),
    api<FraudAlert[]>("/fraud/alerts?status=rejected"),
  ]);
  const { risk, decided: outcome, page: requestedPage } = await searchParams;
  const highOnly = risk === "high";
  const waiting = highOnly ? open.filter((alert) => alert.score >= HIGH_RISK) : open;
  const past = outcome === "approved" ? approved : outcome === "rejected" ? rejected : [...approved, ...rejected];
  const link = (next: { risk?: string; decided?: string; page?: string }) => {
    const query = new URLSearchParams({ ...(highOnly ? { risk: "high" } : {}), ...(outcome ? { decided: outcome } : {}), ...next });
    for (const [key, value] of [...query]) if (!value) query.delete(key);
    return `/staff/fraud${query.size ? `?${query}` : ""}`;
  };
  const decided = past.sort((a, b) => (b.reviewed_at ?? "").localeCompare(a.reviewed_at ?? ""));
  const { page, pages, shown: decidedPage } = paginate(decided, requestedPage, 10);

  return (
    <>
      <PageHead title="Fraud review">
        {open.length === 0
          ? "Nothing is waiting. Transfers the fraud check holds appear here before any money moves."
          : `${open.length} ${open.length === 1 ? "transfer is" : "transfers are"} held, oldest first. No money has moved on any of them.`}
      </PageHead>

      <nav className="filters" aria-label="Filter the waiting transfers">
        <Link href={link({ risk: "" })} aria-current={!highOnly ? "true" : undefined}>All waiting ({open.length})</Link>
        <Link href={link({ risk: "high" })} aria-current={highOnly ? "true" : undefined}>Highest risk, {HIGH_RISK.toFixed(2)} and up ({open.filter((alert) => alert.score >= HIGH_RISK).length})</Link>
      </nav>

      {waiting.length === 0 ? (
        <div className="tablewrap">
          <p className="empty"><strong>{highOnly && open.length > 0 ? "None of the waiting transfers is in the highest risk band." : "No transfers are waiting for review."}</strong>A transfer appears here when the fraud check scores it {HOLD_AT.toFixed(2)} or higher.</p>
        </div>
      ) : (
        <ol className="cases">
          {waiting.map((alert) => {
            const after = alert.from_balance_cents - alert.amount_cents;
            const times = alert.typical_amount_cents > 0 ? Math.round(alert.amount_cents / alert.typical_amount_cents) : 0;
            return (
              <li key={alert.id} className="case">
                <p className="case__held"><Clock size={14} aria-hidden="true" />Held, waiting for a decision</p>
                <div className="case__main">
                  <p className="case__amount">{formatCents(alert.amount_cents)}</p>
                  <p className="case__route">
                    <span><strong>{alert.from_customer_name}</strong><span className="mono muted">{alert.from_account_number}</span></span>
                    <ArrowRight size={18} aria-label="to" />
                    <span><strong>{alert.to_customer_name}</strong><span className="mono muted">{alert.to_account_number}</span></span>
                  </p>
                  <p className="muted">
                    {alert.description ? <>For: {alert.description} · </> : <>No description given · </>}
                    Held {formatDateTime(alert.created_at)} · <span className="mono">{reference(alert.transaction_id)}</span>
                  </p>
                </div>

                <div className="case__why">
                  <h2>Why it was held</h2>
                  <p className="case__score">
                    Risk score <strong>{alert.score.toFixed(2)}</strong>
                    <span className="meter" role="img" aria-label={`${alert.score.toFixed(2)} out of 0.99. Transfers are held at ${HOLD_AT.toFixed(2)}.`}>
                      <span style={{ width: `${Math.round(alert.score * 100)}%` }} />
                    </span>
                  </p>
                  <ul className="reasons">{alert.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
                </div>

                <dl className="case__facts">
                  <div><dt>Balance now</dt><dd>{formatCents(alert.from_balance_cents)}</dd></div>
                  <div><dt>Left after this</dt><dd>{after >= 0 ? formatCents(after) : "Not enough to send"}</dd></div>
                  <div><dt>Their usual transfer</dt><dd>{alert.typical_amount_cents > 0 ? `${formatCents(alert.typical_amount_cents)}${times >= 2 ? ` · this is ${times}×` : ""}` : "No history yet"}</dd></div>
                  <div><dt>Paid this person before</dt><dd>{alert.sent_to_payee_before === 0 ? "Never" : `${alert.sent_to_payee_before} ${alert.sent_to_payee_before === 1 ? "time" : "times"}`}</dd></div>
                </dl>

                <div className="case__decide">
                  <DecisionButtons
                    action={decideAlert} id={alert.id}
                    approveLabel="Approve and send" rejectLabel="Reject transfer"
                    subject={`${formatCents(alert.amount_cents)} from ${alert.from_customer_name}`}
                  />
                  <p className="hint">Approving sends the money now if the balance still covers it. Rejecting cancels it. Either way your name goes in the audit log.</p>
                </div>
              </li>
            );
          })}
        </ol>
      )}

      <h2 className="caption" id="decided">Recently decided</h2>
      <nav className="filters" aria-label="Filter past decisions">
        <Link href={`${link({ decided: "" })}#decided`} aria-current={!outcome ? "true" : undefined}>All decisions</Link>
        <Link href={`${link({ decided: "approved" })}#decided`} aria-current={outcome === "approved" ? "true" : undefined}>Approved ({approved.length})</Link>
        <Link href={`${link({ decided: "rejected" })}#decided`} aria-current={outcome === "rejected" ? "true" : undefined}>Rejected ({rejected.length})</Link>
      </nav>
      <div className="tablewrap">
        {decided.length === 0 ? (
          <p className="empty"><strong>No decisions yet.</strong>Transfers you approve or reject are listed here.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th scope="col">Decided</th><th scope="col">From</th><th scope="col">To</th><th scope="col" className="num">Amount</th><th scope="col" className="num">Risk score</th><th scope="col">Outcome</th><th scope="col">Decided by</th></tr>
            </thead>
            <tbody>
              {decidedPage.map((alert) => (
                <tr key={alert.id}>
                  <td className="nowrap">{alert.reviewed_at ? formatDateTime(alert.reviewed_at) : ""}</td>
                  <td>{alert.from_customer_name}</td>
                  <td>{alert.to_customer_name}</td>
                  <td className="num strong">{formatCents(alert.amount_cents)}</td>
                  <td className="num">{alert.score.toFixed(2)}</td>
                  <td><StatusLabel status={alert.status === "approved" ? "completed" : "rejected"} /></td>
                  <td>{alert.reviewed_by_name ?? ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <Pages page={page} pages={pages} label="Past decision pages" href={(n) => `${link({ page: String(n) })}#decided`} />
      <p className="hint">
        The score runs from 0.00 to 0.99 and is built from a few facts about the transfer: share of balance, size, speed, a new payee, and how far it is from the customer&rsquo;s usual amount. The fraud model page shows whether the trained model or the fixed rules is scoring.
      </p>
    </>
  );
}
