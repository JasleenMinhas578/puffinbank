"use client";

import { useActionState, useState } from "react";
import { Check, CircleAlert, PauseCircle } from "lucide-react";

import { sendMoney, type TransferState } from "@/lib/actions";
import { ACCOUNT_TYPE_NAMES, amountInWords, formatCents, parseDollars } from "@/lib/money";
import type { Account } from "@/lib/types";

const ICONS = { completed: Check, held: PauseCircle, error: CircleAlert } as const;

export function SendMoneyForm({ accounts, defaultFrom, requestKey }: { accounts: Account[]; defaultFrom: string; requestKey: string }) {
  const [state, action, pending] = useActionState<TransferState, FormData>(sendMoney, {});
  const [from, setFrom] = useState(defaultFrom);
  const [to, setTo] = useState("");
  const [amount, setAmount] = useState("");

  // After a transfer goes through, clear the form for the next one. Comparing
  // with the last result we handled lets this happen during render, without an effect.
  const [handled, setHandled] = useState(state);
  if (state !== handled) {
    setHandled(state);
    if (state.outcome === "completed" || state.outcome === "held") {
      setTo("");
      setAmount("");
    }
  }

  const sender = accounts.find((account) => account.id === from) ?? accounts[0];
  const cents = parseDollars(amount);
  const valid = cents !== null && cents > 0;
  const overBalance = valid && cents > sender.balance_cents;
  const amountError = state.fieldErrors?.amount;
  const toError = state.fieldErrors?.to;
  const Icon = state.outcome ? ICONS[state.outcome] : null;

  return (
    <form action={action} className="panel" id="send" noValidate>
      <h2>Send money</h2>
      {/* The same key is sent if this form is submitted twice, so the bank pays once. */}
      <input type="hidden" name="idempotency_key" value={requestKey} />

      <div className="field" style={{ marginTop: 0 }}>
        <label htmlFor="from">From</label>
        <select id="from" name="from_account_id" className="input" value={from} onChange={(event) => setFrom(event.target.value)}>
          {accounts.map((account) => (
            <option key={account.id} value={account.id} disabled={account.status !== "active"}>
              {ACCOUNT_TYPE_NAMES[account.account_type]} · {account.account_number} · {formatCents(account.balance_cents)}{account.status !== "active" ? " · frozen" : ""}
            </option>
          ))}
        </select>
      </div>

      <div className="field">
        <label htmlFor="to">To account number</label>
        <input
          id="to" name="to_account_number" className="input input--mono" value={to}
          onChange={(event) => setTo(event.target.value)} autoComplete="off" spellCheck={false}
          aria-invalid={toError ? true : undefined} aria-describedby={toError ? "to-error" : "to-hint"}
        />
        {toError
          ? <p className="fielderror" id="to-error" role="alert"><CircleAlert size={14} aria-hidden="true" />{toError}</p>
          : <p className="hint" id="to-hint">Starts with PB, for example PB10000233.</p>}
      </div>

      <div className="field">
        <label htmlFor="amount">Amount in dollars</label>
        <input
          id="amount" name="amount" className="input input--amount" inputMode="decimal" placeholder="0.00"
          value={amount} onChange={(event) => setAmount(event.target.value)} autoComplete="off"
          aria-invalid={amountError ? true : undefined} aria-describedby="amount-words amount-note"
        />
        {/* The cheque's second line: the same sum in words, so a slipped digit is obvious. */}
        <p className="words" id="amount-words" aria-live="polite">{valid ? amountInWords(cents) : "\u00a0"}</p>
        {amountError
          ? <p className="fielderror" id="amount-note" role="alert"><CircleAlert size={14} aria-hidden="true" />{amountError}</p>
          : overBalance
            ? <p className="fielderror" id="amount-note" role="alert"><CircleAlert size={14} aria-hidden="true" />This is more than the {formatCents(sender.balance_cents)} in the account.</p>
            : <p className="hint" id="amount-note">{valid ? `Balance after this transfer: ${formatCents(sender.balance_cents - cents)}` : `Available: ${formatCents(sender.balance_cents)}`}</p>}
      </div>

      <div className="field">
        <label htmlFor="description">What it is for <span className="muted">(optional)</span></label>
        <input id="description" name="description" className="input" maxLength={80} autoComplete="off" placeholder="Rent, dinner, a gift" />
        <p className="hint">The person you pay sees this too.</p>
      </div>

      <button type="submit" className="button button--primary button--full" disabled={pending}>
        {pending ? "Sending…" : valid ? `Send ${formatCents(cents)}` : "Send money"}
      </button>
      <p className="hint">Up to $10,000.00 a day per account. Large or unusual transfers are held for a quick review before any money moves.</p>

      {state.message && Icon && (
        <p className={`message message--${state.outcome}`} role={state.outcome === "error" ? "alert" : "status"}>
          <Icon size={16} aria-hidden="true" />
          <span>{state.message}</span>
        </p>
      )}
    </form>
  );
}
