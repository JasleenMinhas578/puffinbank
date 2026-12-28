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

SCORER_NAME = "interim-rules-v1"


@dataclass(frozen=True)
class TransferFeatures:
    """What is known about a transfer before it executes."""

    amount_cents: int
    sender_balance_cents: int
    receiver_balance_cents: int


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

    if features.receiver_balance_cents == 0:
        score += 0.15
        reasons.append("The receiving account is empty")

    return FraudResult(score=round(min(score, 0.99), 2), reasons=reasons[:3])
