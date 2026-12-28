import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { PageHead } from "@/components/PageHead";

import { api } from "@/lib/api";
import { decideApproval } from "@/lib/actions";
import { formatDateTime } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { Approval } from "@/lib/types";

import { DecisionButtons } from "../fraud/DecisionButtons";

export const metadata: Metadata = { title: "Approvals" };

export default async function ApprovalsPage() {
  const user = await requireUser();
  if (user.role !== "employee") redirect(user.role === "customer" ? "/accounts" : "/staff");
  const approvals = await api<Approval[]>("/approvals?status=pending");
  return (
    <>
      <PageHead title="Approvals">
        Risky actions requested for a customer wait here. Nothing changes until you decide. Approving does exactly what the request says.
      </PageHead>
      <div className="tablewrap">
        {approvals.length === 0 ? (
          <p className="empty"><strong>No requests are waiting.</strong>A request appears here when a customer asks the assistant to unfreeze a card.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th scope="col">Requested at</th><th scope="col">Customer</th><th scope="col">Request</th><th scope="col">Asked through</th><th scope="col">Decision</th></tr>
            </thead>
            <tbody>
              {approvals.map((approval) => (
                <tr key={approval.id}>
                  <td className="nowrap">{formatDateTime(approval.created_at)}</td>
                  <td>{approval.requested_for_name}</td>
                  <td>
                    Unfreeze card <span className="mono">•••• {approval.payload.last4}</span>
                    <div className="hint">Account <span className="mono">{approval.payload.account_number}</span></div>
                  </td>
                  <td>{approval.via_agent ? "The assistant" : "The app"}</td>
                  <td>
                    <DecisionButtons
                      action={decideApproval} id={approval.id}
                      approveLabel="Unfreeze card" rejectLabel="Keep card frozen"
                      subject={`card ending ${approval.payload.last4}`}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
