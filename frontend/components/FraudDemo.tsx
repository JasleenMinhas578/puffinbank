"use client";

import { useState } from "react";

import { StatusLabel } from "@/components/StatusLabel";
import { amountInWords, formatCents } from "@/lib/money";

// A working copy of the bank's interim fraud rules, run in the browser on a
// sample account so a visitor can feel the check before logging in. The real
// check runs on the server, inside the transfer itself.
const SAMPLE_BALANCE = 500_000; // $5,000.00, a made-up account
const HOLD_AT = 0.5;

function score(amountCents: number) {
  const share = amountCents / SAMPLE_BALANCE;
  const reasons: string[] = [];
  let total = 0;
  if (share >= 0.9) { total += 0.55; reasons.push(`Sends ${Math.round(share * 100)}% of the account's balance in one transfer`); }
  else if (share >= 0.5) { total += 0.25; reasons.push(`Sends ${Math.round(share * 100)}% of the account's balance in one transfer`); }
  if (amountCents >= 500_000) { total += 0.35; reasons.push("Amount is $5,000.00 or more"); }
  else if (amountCents >= 200_000) { total += 0.2; reasons.push("Amount is $2,000.00 or more"); }
  return { score: Math.min(total, 0.99), reasons };
}

export function FraudDemo() {
  const [dollars, setDollars] = useState(250);
  const cents = dollars * 100;
  const result = score(cents);
  const held = result.score >= HOLD_AT;
  return (
    <div className="demo">
      <label htmlFor="demo-amount" className="demo__label">Drag to change the amount</label>
      <p className="demo__amount">{formatCents(cents)}</p>
      <p className="demo__words">{amountInWords(cents)}</p>
      <input
        id="demo-amount" className="demo__slider" type="range" min={50} max={5000} step={50}
        value={dollars} onChange={(event) => setDollars(Number(event.target.value))}
        aria-valuetext={`${formatCents(cents)}, ${held ? "held for review" : "completed"}`}
      />
      <div className="demo__result" data-held={held} aria-live="polite">
        <div className="demo__row">
          <StatusLabel status={held ? "held" : "completed"} />
          <span>Risk score <strong>{result.score.toFixed(2)}</strong> · held at {HOLD_AT.toFixed(2)} or more</span>
        </div>
        <p>{held ? "No money moves. An employee sees it with these reasons:" : "The money moves straight away."}</p>
        {result.reasons.length > 0 && <ul className="reasons">{result.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>}
      </div>
      <p className="hint">Sample account with a made-up balance of {formatCents(SAMPLE_BALANCE)}. This runs the bank&rsquo;s fallback rules in your browser. Live transfers are scored by the trained model.</p>
    </div>
  );
}
