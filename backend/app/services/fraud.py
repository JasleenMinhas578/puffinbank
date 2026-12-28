"""Fraud scoring.

Slice 1 ships a stand-in that scores every transfer 0.0, so nothing is held.
Slice 2 replaces the body of `score_transfer` with the trained model. The
transfer code already calls it in the right place and already handles a
score above the threshold, so nothing else has to change.
"""
from dataclasses import dataclass, field

# A transfer scoring at or above this is held for an employee.
# Placeholder until slice 2 chooses the real value on validation data.
HOLD_THRESHOLD = 0.5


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
    return FraudResult(score=0.0)
