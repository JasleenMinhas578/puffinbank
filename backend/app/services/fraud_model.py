"""A fraud model the admin trains from the bank's own reviewed transfers.

It is a logistic regression written out in plain Python: a weighted sum of six
inputs, squashed to a probability. That choice is deliberate. The whole model is
seven numbers that fit in a JSON column, every score can be explained input by
input, it needs no extra packages on a free host, and it trains in about a second.

Labels come from people: a held transfer an employee rejected is fraud, one they
approved is genuine, and a completed transfer later confirmed as fraud is fraud.
Everything else that completed is treated as genuine.

Evaluation uses a time split: train on the oldest 80%, test on the newest 20%.
A random split would let the model see the future.
"""
import math

import psycopg
from psycopg.types.json import Jsonb

from app.errors import Forbidden, InvalidRequest, NotFound
from app.security import CurrentUser
from app.services.audit import write_audit
from app.services.fraud import HOLD_THRESHOLD, FraudResult, TransferFeatures, score_transfer

# Each input: its name, a plain label, and the sentence shown to a reviewer when it pushed the score up.
INPUTS = [
    ("share_of_balance", "Share of the balance sent", "Sends a large share of the account's balance"),
    ("amount_size", "Size of the amount", "The amount is large"),
    ("new_payee", "First payment to this person", "First transfer to this account"),
    ("transfers_last_hour", "Other transfers in the last hour", "Several transfers from this account in the last hour"),
    ("times_usual", "How far above the usual amount", "Far above this customer's usual transfer"),
    ("receiver_empty", "The receiving account is empty", "The receiving account is empty"),
]
NAMES = [name for name, _, _ in INPUTS]
MIN_ROWS, MIN_FRAUD = 200, 12
MAX_UNREVIEWED_PER_ACCOUNT, MAX_ROWS = 200, 5_000


def vector(f: TransferFeatures) -> list[float]:
    """Turn what is known about a transfer into the model's six numbers."""
    usual = f.typical_amount_cents
    return [
        min(f.amount_cents / max(f.sender_balance_cents, 1), 1.0),
        math.log10(max(f.amount_cents, 100) / 100),
        1.0 if f.new_payee else 0.0,
        float(min(f.transfers_last_hour, 6)),
        min(f.amount_cents / usual, 20.0) if usual > 0 else 1.0,
        1.0 if f.receiver_balance_cents == 0 else 0.0,
    ]


def as_json(f: TransferFeatures) -> dict:
    return {"amount_cents": f.amount_cents, "sender_balance_cents": f.sender_balance_cents,
            "receiver_balance_cents": f.receiver_balance_cents, "new_payee": f.new_payee,
            "transfers_last_hour": f.transfers_last_hour, "typical_amount_cents": f.typical_amount_cents}


def _probability(weights: dict, x: list[float]) -> tuple[float, list[float]]:
    parts = [weights["w"][i] * (x[i] - weights["mean"][i]) / weights["std"][i] for i in range(len(x))]
    z = max(min(weights["bias"] + sum(parts), 30), -30)
    return 1 / (1 + math.exp(-z)), parts


class ModelScorer:
    """Scores a transfer with a trained model. Same shape as the rules, so nothing else changes."""

    def __init__(self, version: int, weights: dict):
        self.version, self.weights = version, weights

    def __call__(self, features: TransferFeatures) -> FraudResult:
        p, parts = _probability(self.weights, vector(features))
        # Reasons: the inputs that pushed this score up the most.
        top = sorted(((part, i) for i, part in enumerate(parts) if part > 0.15), reverse=True)[:3]
        return FraudResult(score=round(min(p, 0.99), 2), reasons=[INPUTS[i][2] for _, i in top])


def active_scorer(conn: psycopg.Connection):
    """The live scorer: the active model if the admin has switched one on, otherwise the rules."""
    row = conn.execute("SELECT version, weights FROM fraud_models WHERE active").fetchone()
    return ModelScorer(row["version"], row["weights"]) if row else score_transfer


def _require_admin(user: CurrentUser) -> None:
    if user.role != "admin":
        raise Forbidden("Only an admin can manage the fraud model.")


def _labelled(conn: psycopg.Connection) -> list[tuple[TransferFeatures, int]]:
    # Every transfer a person reviewed is used. Transfers nobody reviewed count as genuine, but
    # only the newest 200 per sending account, and 5,000 rows in all. Otherwise one customer could
    # flood the bank with tiny transfers and teach the model that their pattern is normal.
    rows = conn.execute(
        """
        SELECT features, fraud FROM (
            SELECT features, coalesce(fraud_label, false) AS fraud, created_at, id, fraud_label,
                   row_number() OVER (PARTITION BY from_account_id, fraud_label IS NULL ORDER BY created_at DESC) AS nth
            FROM transactions WHERE features IS NOT NULL AND status IN ('completed', 'rejected')
        ) t
        WHERE fraud_label IS NOT NULL OR nth <= %s
        ORDER BY created_at DESC, id LIMIT %s
        """, (MAX_UNREVIEWED_PER_ACCOUNT, MAX_ROWS),
    ).fetchall()
    rows.reverse()  # oldest first, for the time split
    return [(TransferFeatures(**row["features"]), int(row["fraud"])) for row in rows]


def _fit(xs: list[list[float]], ys: list[int]) -> dict:
    n, k = len(xs), len(xs[0])
    mean = [sum(x[i] for x in xs) / n for i in range(k)]
    std = [max(math.sqrt(sum((x[i] - mean[i]) ** 2 for x in xs) / n), 1e-6) for i in range(k)]
    scaled = [[(x[i] - mean[i]) / std[i] for i in range(k)] for x in xs]
    # Fraud is rare, so each fraud row counts for more. Otherwise "never fraud" would look accurate.
    positives = sum(ys)
    weight_fraud = (n - positives) / max(positives, 1)
    total = sum(weight_fraud if y else 1.0 for y in ys)
    w, bias, rate, l2 = [0.0] * k, 0.0, 0.3, 0.01
    for _ in range(500):  # plain gradient descent
        grad, grad_bias = [0.0] * k, 0.0
        for x, y in zip(scaled, ys):
            z = max(min(bias + sum(w[i] * x[i] for i in range(k)), 30), -30)
            error = (1 / (1 + math.exp(-z)) - y) * (weight_fraud if y else 1.0)
            grad_bias += error
            for i in range(k):
                grad[i] += error * x[i]
        bias -= rate * grad_bias / total
        w = [w[i] - rate * (grad[i] / total + l2 * w[i]) for i in range(k)]
    return {"w": [round(v, 4) for v in w], "bias": round(bias, 4), "mean": [round(v, 6) for v in mean], "std": [round(v, 6) for v in std]}


def _measure(scores: list[float], ys: list[int]) -> dict:
    """Precision, recall and friends at the hold threshold, plus average precision across all thresholds."""
    flagged = [s >= HOLD_THRESHOLD for s in scores]
    tp = sum(1 for f, y in zip(flagged, ys) if f and y)
    fp = sum(1 for f, y in zip(flagged, ys) if f and not y)
    fn = sum(1 for f, y in zip(flagged, ys) if not f and y)
    tn = len(ys) - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    ranked = sorted(zip(scores, ys), reverse=True)
    hits, area = 0, 0.0
    for position, (_, y) in enumerate(ranked, start=1):
        if y:
            hits += 1
            area += hits / position
    return {"precision": round(precision, 3), "recall": round(recall, 3),
            "f1": round(2 * precision * recall / (precision + recall), 3) if precision + recall else 0.0,
            "false_positive_rate": round(fp / (fp + tn), 4) if fp + tn else 0.0,
            "average_precision": round(area / max(sum(ys), 1), 3),
            "caught": tp, "missed": fn, "false_alarms": fp, "correctly_passed": tn}


def _bins(values: list[float]) -> list[float]:
    """Up to five cut points taken from the training data, used later to measure drift."""
    ordered = sorted(values)
    cuts = sorted({ordered[int(len(ordered) * q)] for q in (0.2, 0.4, 0.6, 0.8)})
    return cuts


def _shares(values: list[float], cuts: list[float]) -> list[float]:
    counts = [0] * (len(cuts) + 1)
    for value in values:
        counts[sum(1 for cut in cuts if value > cut)] += 1
    return [count / max(len(values), 1) for count in counts]


def _psi(expected: list[float], actual: list[float]) -> float:
    """Population stability index: 0 means the same shape. Under 0.1 stable, over 0.25 drifted."""
    return round(sum((a - e) * math.log(max(a, 1e-4) / max(e, 1e-4)) for e, a in zip(expected, actual)), 3)


def train(conn: psycopg.Connection, user: CurrentUser) -> dict:
    _require_admin(user)
    data = _labelled(conn)
    cut = int(len(data) * 0.8)
    train_set, test_set = data[:cut], data[cut:]
    if len(data) < MIN_ROWS or sum(y for _, y in train_set) < MIN_FRAUD or sum(y for _, y in test_set) < 3:
        raise InvalidRequest(
            f"Not enough reviewed history to train. It needs at least {MIN_ROWS} transfers and {MIN_FRAUD} confirmed fraud cases, "
            "with some in the newest fifth to test on.")

    train_x = [vector(f) for f, _ in train_set]
    weights = _fit(train_x, [y for _, y in train_set])
    test_y = [y for _, y in test_set]
    model_scores = [_probability(weights, vector(f))[0] for f, _ in test_set]
    metrics = {"model": _measure(model_scores, test_y),
               # The same test transfers scored by the rules, so the two can be compared fairly.
               "rules": _measure([score_transfer(f).score for f, _ in test_set], test_y),
               "train_rows": len(train_set), "test_rows": len(test_set), "test_fraud": sum(test_y)}
    cuts = [_bins([x[i] for x in train_x]) for i in range(len(NAMES))]
    baseline = {"cuts": cuts, "shares": [_shares([x[i] for x in train_x], cuts[i]) for i in range(len(NAMES))],
                "mean": weights["mean"]}

    with conn.transaction():
        conn.execute("LOCK TABLE fraud_models IN EXCLUSIVE MODE")  # two admins training at once get versions in turn
        version = conn.execute("SELECT coalesce(max(version), 0) + 1 AS v FROM fraud_models").fetchone()["v"]
        row = conn.execute(
            "INSERT INTO fraud_models (version, trained_by, rows_used, fraud_rows, weights, metrics, baseline) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id, version",
            (version, user.id, len(data), sum(y for _, y in data), Jsonb(weights), Jsonb(metrics), Jsonb(baseline)),
        ).fetchone()
        write_audit(conn, user, "model.trained", "fraud_model", f"v{version}", {"rows": len(data), "recall": metrics["model"]["recall"], "precision": metrics["model"]["precision"]})
    return {**row, "metrics": metrics}


def choose(conn: psycopg.Connection, user: CurrentUser, version: int | None) -> dict:
    """Switch live scoring to a trained model, or back to the rules (version None). A person decides, not the training run."""
    _require_admin(user)
    with conn.transaction():
        if version is not None:
            row = conn.execute("SELECT weights FROM fraud_models WHERE version = %s", (version,)).fetchone()
            if row is None:
                raise NotFound("That model version does not exist.")
            w = row["weights"]
            if not all(isinstance(w.get(k), list) and len(w[k]) == len(NAMES) for k in ("w", "mean", "std")) or 0 in w["std"]:
                raise InvalidRequest("That model was trained with different inputs and cannot score transfers. Train a new version.")
        conn.execute("UPDATE fraud_models SET active = false WHERE active")
        if version is not None:
            conn.execute("UPDATE fraud_models SET active = true WHERE version = %s", (version,))
        write_audit(conn, user, "model.activated" if version is not None else "model.rules_restored", "fraud_model", f"v{version}" if version else "rules")
    return {"active_version": version}


def overview(conn: psycopg.Connection, user: CurrentUser) -> dict:
    _require_admin(user)
    models = conn.execute(
        "SELECT m.version, m.trained_at, m.rows_used, m.fraud_rows, m.metrics, m.weights, m.baseline, m.active, u.full_name AS trained_by_name "
        "FROM fraud_models m LEFT JOIN users u ON u.id = m.trained_by ORDER BY m.version DESC LIMIT 20"
    ).fetchall()
    labels = conn.execute(
        "SELECT count(*) FILTER (WHERE features IS NOT NULL AND status IN ('completed', 'rejected')) AS usable, "
        "count(*) FILTER (WHERE fraud_label) AS fraud, count(*) FILTER (WHERE fraud_label = false) AS confirmed_genuine, "
        "count(*) FILTER (WHERE features IS NOT NULL AND status IN ('completed', 'rejected') AND created_at > %s) AS since_training "
        "FROM transactions", (models[0]["trained_at"] if models else "epoch",),
    ).fetchone()
    weekly = conn.execute(
        """
        SELECT date_trunc('week', created_at)::date AS week, count(*) AS transfers,
               count(*) FILTER (WHERE fraud_score >= %s) AS held, count(*) FILTER (WHERE fraud_label) AS fraud
        FROM transactions WHERE created_at > now() - interval '8 weeks' GROUP BY 1 ORDER BY 1
        """, (HOLD_THRESHOLD,),
    ).fetchall()

    # Drift: do recent transfers still look like the ones the model learned from?
    reference = next((m for m in models if m["active"]), models[0] if models else None)
    drift = []
    if reference:
        recent = [vector(TransferFeatures(**row["features"])) for row in conn.execute(
            "SELECT features FROM transactions WHERE features IS NOT NULL AND created_at > now() - interval '14 days'").fetchall()]
        for i, (name, label, _) in enumerate(INPUTS):
            values = [x[i] for x in recent]
            psi = _psi(reference["baseline"]["shares"][i], _shares(values, reference["baseline"]["cuts"][i])) if len(values) >= 30 else None
            drift.append({"input": label, "trained_mean": round(reference["baseline"]["mean"][i], 3),
                          "recent_mean": round(sum(values) / len(values), 3) if values else None, "psi": psi,
                          "status": "not enough data" if psi is None else "stable" if psi < 0.1 else "watch" if psi < 0.25 else "drifted"})
    return {
        "active_version": next((m["version"] for m in models if m["active"]), None),
        "drift_from_version": reference["version"] if reference else None,
        "recent_transfers": len(recent) if reference else 0,
        "labels": labels, "weekly": weekly, "drift": drift,
        "inputs": [label for _, label, _ in INPUTS],
        "models": [{k: m[k] for k in ("version", "trained_at", "rows_used", "fraud_rows", "metrics", "active", "trained_by_name")} | {"weights": m["weights"]["w"]} for m in models],
    }
