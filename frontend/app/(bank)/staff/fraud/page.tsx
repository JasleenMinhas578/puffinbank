import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { decideAlert } from "@/lib/actions";
import { api } from "@/lib/api";
import { formatCents, formatDateTime, reference } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { FraudAlert } from "@/lib/types";

import { DecisionButtons } from "./DecisionButtons";

export const metadata: Metadata = { title: "Fraud review" };

export default async function FraudReviewPage() {
  const user = await requireUser();
  if (user.role !== "employee") redirect(user.role === "customer" ? "/accounts" : "/staff");
  const alerts = await api<FraudAlert[]>("/fraud/alerts?status=open");

  return (
    <>
      <h1>Fraud review</h1>
      <p style={{ margin: "var(--space-3) 0 var(--space-4)" }}>
        These transfers were held before any money moved. Approving sends the money now, if the account still has enough. Rejecting cancels the transfer.
      </p>
      <div className="tablewrap">
        {alerts.length === 0 ? (
          <p className="empty"><strong>No transfers are waiting for review.</strong>A transfer appears here when the fraud check scores it 0.50 or higher.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Held at</th><th scope="col" className="hide-narrow">Reference</th><th scope="col">From</th>
                <th scope="col">To</th><th scope="col" className="num">Amount</th><th scope="col" className="num">Risk score</th>
                <th scope="col">Why it was held</th><th scope="col">Decision</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((alert) => (
                <tr key={alert.id}>
                  <td className="nowrap">{formatDateTime(alert.created_at)}</td>
                  <td className="mono hide-narrow">{reference(alert.transaction_id)}</td>
                  <td>
                    {alert.from_customer_name}
                    <div className="mono muted">{alert.from_account_number}</div>
                    <div className="hint">Balance now {formatCents(alert.from_balance_cents)}</div>
                  </td>
                  <td className="mono">{alert.to_account_number}</td>
                  <td className="num strong">{formatCents(alert.amount_cents)}</td>
                  <td className="num">{alert.score.toFixed(2)}</td>
                  <td>
                    <ul className="reasons">
                      {alert.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                    </ul>
                  </td>
                  <td><DecisionButtons
                      action={decideAlert} id={alert.id}
                      approveLabel="Approve transfer" rejectLabel="Reject transfer"
                      subject={formatCents(alert.amount_cents)}
                    /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <p className="hint" style={{ marginTop: "var(--space-3)" }}>
        Risk score runs from 0.00 to 0.99. It currently comes from a small set of interim rules; a model trained on the PaySim dataset replaces them once the dataset is added.
      </p>
    </>
  );
}
