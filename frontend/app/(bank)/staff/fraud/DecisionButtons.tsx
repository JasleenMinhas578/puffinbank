"use client";

import { useActionState } from "react";
import { CircleAlert } from "lucide-react";

import type { DecisionState } from "@/lib/actions";

type Action = (previous: DecisionState, form: FormData) => Promise<DecisionState>;

// The approve and reject pair used by both review queues.
export function DecisionButtons({ action, id, approveLabel, rejectLabel, subject }: {
  action: Action; id: string; approveLabel: string; rejectLabel: string; subject: string;
}) {
  const [state, formAction, pending] = useActionState<DecisionState, FormData>(action, {});
  return (
    <form action={formAction} className="actions">
      <input type="hidden" name="alert_id" value={id} />
      {/* The button that was pressed sends its own name and value. */}
      <button type="submit" name="decision" value="approve" className="button button--primary button--small" disabled={pending} aria-label={`${approveLabel}: ${subject}`}>
        {approveLabel}
      </button>
      <button type="submit" name="decision" value="reject" className="button button--quiet button--small" disabled={pending} aria-label={`${rejectLabel}: ${subject}`}>
        {rejectLabel}
      </button>
      {state.error && (
        <p className="fielderror" role="alert"><CircleAlert size={14} aria-hidden="true" />{state.error}</p>
      )}
    </form>
  );
}
