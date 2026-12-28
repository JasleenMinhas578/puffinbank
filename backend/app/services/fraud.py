"""Fraud scoring: decides whether a transfer is held for an employee.

`score_transfer` is the single entry point the transfer code calls. Today it
uses a few transparent rules, clearly marked as interim. When the model trained
on PaySim is added (ml/), only the body of `score_transfer` changes: the
transfer flow, the alerts and the review queue stay exactly as they are.

Only facts known before the transfer executes are used, so nothing here can
"leak" the outcome.
"""
from dataclasses import dataclass, field

# A transfer scoring at or above this is held for an employee.
HOLD_THRESHOLD = 0.5

SCORER_NAME = "interim-rules-v2"


@dataclass(frozen=True)
class TransferFeatures:
    """What is known about a transfer before it executes."""

    amount_cents: int
    sender_balance_cents: int
    receiver_balance_cents: int
    # The sender's own history. Defaults mean "nothing unusual", so older callers still work.
    new_payee: bool = False                # never sent to this account before
    transfers_last_hour: int = 0           # how many this account sent in the last 60 minutes
    typical_amount_cents: int = 0          # this account's average past transfer; 0 = no history yet


@dataclass(frozen=True)
class FraudResult:
    score: float
    reasons: list[str] = field(default_factory=list)


def score_transfer(features: TransferFeatures) -> FraudResult:
    """Interim rules. Each rule adds to the score and contributes one plain reason."""
    score = 0.0
    reasons: list[str] = []
    share = features.amount_cents / max(features.sender_balance_cents, 1)

    if share >= 0.9:
        score += 0.55
        reasons.append(f"Sends {share:.0%} of the account's balance in one transfer")
    elif share >= 0.5:
        score += 0.25
        reasons.append(f"Sends {share:.0%} of the account's balance")

    if features.amount_cents >= 500_000:
        score += 0.35
        reasons.append("Amount is $5,000.00 or more")
    elif features.amount_cents >= 200_000:
        score += 0.2
        reasons.append("Amount is $2,000.00 or more")

    # Unusual for this customer: far above what they normally send.
    usual = features.typical_amount_cents
    if usual > 0 and features.amount_cents >= 50_000 and features.amount_cents >= 5 * usual:
        score += 0.25
        reasons.append(f"About {features.amount_cents // usual} times this customer's usual transfer")

    # Many transfers in a short time is how a taken-over account is emptied.
    if features.transfers_last_hour >= 3:
        score += 0.3
        reasons.append(f"{features.transfers_last_hour} other transfers from this account in the last hour")

    # A new payee only matters together with size. Paying a new friend $20.00 is normal.
    if features.new_payee and features.amount_cents >= 50_000:
        score += 0.15
        reasons.append("First transfer to this account")

    if features.receiver_balance_cents == 0:
        score += 0.15
        reasons.append("The receiving account is empty")

    return FraudResult(score=round(min(score, 0.99), 2), reasons=reasons[:4])
