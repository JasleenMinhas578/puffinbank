"use client";

import { useActionState, useState } from "react";
import { Check, CircleAlert } from "lucide-react";

import { placeOrder, type OrderState } from "@/lib/actions";
import { ACCOUNT_TYPE_NAMES, formatCents, parseDollars } from "@/lib/money";
import type { Account, Fund } from "@/lib/types";

// Buying or selling a fund. Only the customer places an order: the assistant has no tool for it.
export function OrderForm({ funds, accounts, requestKey }: { funds: Fund[]; accounts: Account[]; requestKey: string }) {
  const [state, action, pending] = useActionState<OrderState, FormData>(placeOrder, {});
  const [fundId, setFundId] = useState(funds[0]?.id ?? "");
  const [side, setSide] = useState("buy");
  const [amount, setAmount] = useState("");
  const fund = funds.find((item) => item.id === fundId) ?? funds[0];
  const cents = parseDollars(amount);
  const valid = cents !== null && cents >= 100;
  const units = valid && fund ? Math.floor((cents / fund.price_cents) * 10000) / 10000 : 0;

  return (
    <form action={action} className="panel" id="order" noValidate>
      <h2>Place an order</h2>
      <input type="hidden" name="idempotency_key" value={requestKey} />

      <fieldset className="choice">
        <legend>I want to</legend>
        <label><input type="radio" name="side" value="buy" checked={side === "buy"} onChange={() => setSide("buy")} />Buy</label>
        <label><input type="radio" name="side" value="sell" checked={side === "sell"} onChange={() => setSide("sell")} />Sell</label>
      </fieldset>

      <div className="field">
        <label htmlFor="fund">Fund</label>
        <select id="fund" name="fund_id" className="input" value={fundId} onChange={(event) => setFundId(event.target.value)}>
          {funds.map((item) => <option key={item.id} value={item.id}>{item.name} · risk {item.risk_level} of 5</option>)}
        </select>
      </div>

      <div className="field">
        <label htmlFor="order-account">{side === "buy" ? "Pay from" : "Pay into"}</label>
        <select id="order-account" name="account_id" className="input">
          {accounts.map((account) => (
            <option key={account.id} value={account.id} disabled={account.status !== "active"}>
              {ACCOUNT_TYPE_NAMES[account.account_type]} · {account.account_number} · {formatCents(account.balance_cents)}
            </option>
          ))}
        </select>
      </div>

      <div className="field">
        <label htmlFor="order-amount">Amount in dollars</label>
        <input id="order-amount" name="amount" className="input input--amount" inputMode="decimal" placeholder="0.00" autoComplete="off"
          value={amount} onChange={(event) => setAmount(event.target.value)} aria-describedby="order-note" />
        <p className="hint" id="order-note">
          {valid && fund ? `About ${units.toFixed(4)} units at ${formatCents(fund.price_cents)} each.` : "From $1.00 to $5,000.00 an order."}
        </p>
      </div>

      <button type="submit" className="button button--primary button--full" disabled={pending}>
        {pending ? "Placing the order…" : valid ? `${side === "buy" ? "Buy" : "Sell"} ${formatCents(cents)} of ${fund?.ticker ?? "the fund"}` : "Place the order"}
      </button>
      <p className="hint">Orders complete at once and cannot be cancelled. Prices can fall, and you can get back less than you put in.</p>

      {state.message && (
        <p className={`message message--${state.ok ? "completed" : "error"}`} role={state.ok ? "status" : "alert"}>
          {state.ok ? <Check size={16} aria-hidden="true" /> : <CircleAlert size={16} aria-hidden="true" />}
          <span>{state.message}</span>
        </p>
      )}
    </form>
  );
}
