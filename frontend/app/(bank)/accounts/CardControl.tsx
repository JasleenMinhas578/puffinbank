"use client";

import { useActionState } from "react";
import { CircleAlert, Clock, MessageCircle, Snowflake } from "lucide-react";

import { changeCard, type CardState } from "@/lib/actions";
import type { Card } from "@/lib/types";

// The card on the selected account: freeze it, or ask for it to be unfrozen.
// A customer can freeze at once. Unfreezing is a request an employee decides.
export function CardControl({ card }: { card: Card }) {
  const [state, action, pending] = useActionState<CardState, FormData>(changeCard, {});
  const frozen = card.status === "frozen";
  const waiting = frozen && card.unfreeze_request === "pending";
  return (
    <form action={action} className="cardcontrol">
      <input type="hidden" name="card_id" value={card.id} />
      <p className="cardcontrol__what">
        <strong>Card <span className="mono">•••• {card.last4}</span></strong>
        {frozen ? <span className="status status--frozen"><Snowflake size={14} aria-hidden="true" />Frozen</span> : <span className="muted">Working normally</span>}
      </p>
      {!frozen && (
        <>
          <button type="submit" name="step" value="freeze" className="button button--quiet button--small" disabled={pending}>
            <Snowflake size={16} aria-hidden="true" />{pending ? "Freezing…" : "Freeze this card"}
          </button>
          <p className="hint">Lost it? Freezing is instant. Unfreezing needs an employee&rsquo;s approval.</p>
        </>
      )}
      {waiting && (
        <p className="status status--pending"><Clock size={14} aria-hidden="true" />Unfreeze request sent. Waiting for an employee.</p>
      )}
      {frozen && !waiting && (
        <>
          <button type="submit" name="step" value="unfreeze" className="button button--quiet button--small" disabled={pending}>
            {pending ? "Sending…" : "Ask to unfreeze this card"}
          </button>
          <p className="hint">
            {card.unfreeze_request === "rejected"
              ? "Your last request was rejected by an employee. You can ask again."
              : "A PuffinBank employee reviews the request before the card works again."}
          </p>
        </>
      )}
      {state.error && <p className="fielderror" role="alert"><CircleAlert size={14} aria-hidden="true" />{state.error}</p>}
    </form>
  );
}

/** Opens the assistant from anywhere on the page. */
export function AskPuffinButton({ label = "Ask Puffin" }: { label?: string }) {
  return (
    <button type="button" className="button button--quiet" onClick={() => window.dispatchEvent(new CustomEvent("puffin:open"))}>
      <MessageCircle size={16} aria-hidden="true" />{label}
    </button>
  );
}
