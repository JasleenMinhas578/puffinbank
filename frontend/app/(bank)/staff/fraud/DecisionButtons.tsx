"use client";

import { useActionState } from "react";
import { CircleAlert } from "lucide-react";

import { decideAlert, type DecisionState } from "@/lib/actions";

export function DecisionButtons({ alertId, amount }: { alertId: string; amount: string }) {
  const [state, action, pending] = useActionState<DecisionState, FormData>(decideAlert, {});
  return (
    <form action={action} className="actions">
      <input type="hidden" name="alert_id" value={alertId} />
      {/* The button that was pressed sends its own name and value. */}
      <button type="submit" name="decision" value="approve" className="button button--primary button--small" disabled={pending} aria-label={`Approve transfer of ${amount}`}>
        Approve transfer
      </button>
      <button type="submit" name="decision" value="reject" className="button button--quiet" disabled={pending} aria-label={`Reject transfer of ${amount}`}>
        Reject transfer
      </button>
      {state.error && (
        <p className="fielderror" role="alert"><CircleAlert size={14} aria-hidden="true" />{state.error}</p>
      )}
    </form>
  );
}
