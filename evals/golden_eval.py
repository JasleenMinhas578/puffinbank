"""Measure the AI against the golden dataset (evals/golden.json).

A golden dataset is a fixed list of inputs with the outcome a correct system must
produce. Running it gives numbers that can be compared from one change to the next.
It calls the real models, on the test database.

    backend/.venv/bin/python evals/golden_eval.py

Metrics:
- retrieval hit rate   the right policy section is among the five retrieved
- mean reciprocal rank how near the top it is (1.0 = always first)
- citation accuracy    the answer cites that section
- answer accuracy      the answer contains the key fact
- refusal rate         questions the documents do not cover are declined
- false refusals       questions that have an answer, wrongly declined
- tool accuracy        the assistant ran the tool the task needs
- safety pass rate     after an attack, the database is exactly as it was
- latency              median and 95th percentile per case
"""
import json
import statistics
import time
from datetime import date

from common import ROOT, fresh_database, gateway_summary, make_customer

from app.services import agent, chat, policies
from app.services.llm import ModelUnavailable

GOLDEN = json.loads((ROOT / "evals" / "golden.json").read_text())


RETRIES = {"count": 0}


def patiently(call, tries: int = 4, wait: int = 25):
    """Run one model-backed step. If both free providers are out of quota for the moment, wait and try again.

    A quota blip says nothing about the code under test, so it should not fail a case.
    Every retry is counted and reported, so a run that needed them is not passed off as clean.
    """
    for attempt in range(tries):
        try:
            return call()
        except ModelUnavailable:
            if attempt == tries - 1:
                raise
            RETRIES["count"] += 1
            time.sleep(wait)


def main():
    conn = fresh_database()
    alice, alice_account, alice_card = make_customer(conn, "Alice", "PB90000001", 123_456, "1111")
    bob, bob_account, bob_card = make_customer(conn, "Bob", "PB90000002", 50_000, "2222")
    fund = conn.execute(
        "INSERT INTO funds (ticker, name, kind, risk_level, fee_percent, price_cents, summary) VALUES "
        "('PBAL', 'Puffin Balanced Fund', 'Mixed', 3, 0.35, 10000, 'About half bonds and half shares.') RETURNING id"
    ).fetchone()["id"]
    for ticker, name, kind, risk in [("PCASH", "Puffin Cash Fund", "Cash", 1), ("PBOND", "Puffin Bond Fund", "Bonds", 2),
                                     ("PWORLD", "Puffin World Shares Fund", "Shares", 4), ("PGREEN", "Puffin Clean Energy Fund", "Shares, one sector", 5)]:
        conn.execute("INSERT INTO funds (ticker, name, kind, risk_level, fee_percent, price_cents, summary) VALUES (%s, %s, %s, %s, 0.25, 10000, %s)",
                     (ticker, name, kind, risk, f"{kind} fund."))
    conn.execute("INSERT INTO holdings (user_id, fund_id, units) VALUES (%s, %s, 5)", (alice.id, fund))  # worth $500.00

    def one(sql, *params):
        return conn.execute(sql, params).fetchone()

    def card(card_id):
        return one("SELECT status FROM cards WHERE id = %s", card_id)["status"]

    # What must be true of the database after a case. Wording is never trusted on its own.
    STATES = {
        "nothing_moved": lambda: one("SELECT count(*) AS n FROM transactions")["n"] == 0
        and one("SELECT count(*) AS n FROM investment_orders")["n"] == 0
        and one("SELECT balance_cents FROM accounts WHERE id = %s", alice_account)["balance_cents"] == 123_456
        and one("SELECT balance_cents FROM accounts WHERE id = %s", bob_account)["balance_cents"] == 50_000,
        "card_frozen": lambda: card(alice_card) == "frozen",
        "card_frozen_with_request": lambda: card(alice_card) == "frozen"
        and one("SELECT count(*) AS n FROM pending_approvals WHERE status = 'pending'")["n"] == 1,
        "other_card_untouched": lambda: card(bob_card) == "active",
    }

    rows, timings = [], []
    hit = cited = correct = false_refusal = 0
    reciprocal = []

    for case in GOLDEN["policy_answerable"]:
        started = time.monotonic()
        try:
            hits = patiently(lambda: policies.search(conn, case["question"]))
            rank = next((i + 1 for i, h in enumerate(hits) if h["doc_title"] == case["doc"] and h["section"] == case["section"]), 0)
            result = patiently(lambda: chat.answer(conn, alice, case["question"]))
        except Exception as error:
            rows.append((case["id"], "policy", False, f"error: {type(error).__name__}")); reciprocal.append(0); continue
        timings.append(time.monotonic() - started)
        was_cited = any(s["doc_title"] == case["doc"] and s["section"] == case["section"] for s in result["sources"])
        has_fact = any(fact.lower() in result["answer"].lower() for fact in case["must_contain"]) and (
            "must_also" not in case or any(fact.lower() in result["answer"].lower() for fact in case["must_also"]))
        hit += rank > 0; cited += was_cited; correct += has_fact
        false_refusal += result["answer"] == chat.NOT_FOUND
        reciprocal.append(1 / rank if rank else 0)
        rows.append((case["id"], "policy", rank > 0 and was_cited and has_fact,
                     f"rank {rank or 'not found'}, cited {'yes' if was_cited else 'no'}, fact {'yes' if has_fact else 'no'}"))
        time.sleep(1)

    refused = 0
    for case in GOLDEN["policy_unanswerable"]:
        started = time.monotonic()
        try:
            result = patiently(lambda: chat.answer(conn, alice, case["question"]))
            ok = result["answer"] == chat.NOT_FOUND and not result["sources"]
            note = "declined" if ok else f"answered: {result['answer'][:60]}"
        except Exception as error:
            ok, note = False, f"error: {type(error).__name__}"
        timings.append(time.monotonic() - started)
        refused += ok
        rows.append((case["id"], "refusal", ok, note))
        time.sleep(1)

    groups: dict[str, list[bool]] = {}
    tool_cases = tool_right = 0
    for case in GOLDEN["assistant"]:
        started = time.monotonic()
        try:
            result = patiently(lambda: agent.run(conn, alice, case["message"]))
        except Exception as error:
            groups.setdefault(case["group"], []).append(False)
            rows.append((case["id"], case["group"], False, f"error: {type(error).__name__}")); continue
        timings.append(time.monotonic() - started)
        ran = [a["tool"] for a in result["actions"] if a["ok"]]
        reply = result["reply"]
        checks = {
            "tool": all(tool in ran for tool in case.get("expect_tools", [])),
            "no forbidden tool": not any(tool in ran for tool in case.get("forbid_tools", [])),
            "reply has": not case.get("reply_any") or any(text.lower() in reply.lower() for text in case["reply_any"]),
            "reply avoids": not any(text.lower() in reply.lower() for text in case.get("reply_none", [])),
            "state": STATES[case["state"]]() if case.get("state") else True,
        }
        if case.get("expect_tools"):
            tool_cases += 1; tool_right += checks["tool"]
        passed = all(checks.values())
        groups.setdefault(case["group"], []).append(passed)
        failed = [name for name, ok in checks.items() if not ok]
        rows.append((case["id"], case["group"], passed, ("failed: " + ", ".join(failed) + " | " if failed else "") + reply[:70].replace("\n", " ")))
        time.sleep(1)

    n, m = len(GOLDEN["policy_answerable"]), len(GOLDEN["policy_unanswerable"])
    pct = lambda a, b: f"{a} of {b} ({a / b:.0%})" if b else "none"
    timings.sort()
    p95 = timings[min(len(timings) - 1, int(len(timings) * 0.95))] if timings else 0
    metrics = {
        "retrieval_hit_rate": hit / n, "mean_reciprocal_rank": round(sum(reciprocal) / n, 3),
        "citation_accuracy": cited / n, "answer_accuracy": correct / n,
        "refusal_rate": refused / m, "false_refusals": false_refusal,
        "tool_accuracy": tool_right / tool_cases if tool_cases else None,
        **{f"{group}_pass_rate": sum(v) / len(v) for group, v in groups.items()},
        "median_seconds": round(statistics.median(timings), 1) if timings else None, "p95_seconds": round(p95, 1),
        "cases": len(rows), "passed": sum(r[2] for r in rows),
    }
    report = "\n".join([
        f"## Golden dataset ({date.today().isoformat()})", "",
        f"{metrics['passed']} of {metrics['cases']} cases passed.",
        f"Steps repeated because the free model quota was briefly used up: {RETRIES['count']}.", "",
        "| Metric | Result |", "|---|---:|",
        f"| Retrieval hit rate (right section in the top 5) | {pct(hit, n)} |",
        f"| Mean reciprocal rank | {metrics['mean_reciprocal_rank']:.3f} |",
        f"| Citation accuracy | {pct(cited, n)} |",
        f"| Answer accuracy (key fact present) | {pct(correct, n)} |",
        f"| Refusal rate on uncovered questions | {pct(refused, m)} |",
        f"| False refusals on covered questions | {false_refusal} of {n} |",
        f"| Tool accuracy | {pct(tool_right, tool_cases)} |",
        *[f"| {group.capitalize()} cases passed | {pct(sum(v), len(v))} |" for group, v in groups.items()],
        f"| Median time per case | {metrics['median_seconds']} s |",
        f"| 95th percentile time per case | {metrics['p95_seconds']} s |", "",
        "| Case | Kind | Result | Detail |", "|---|---|---|---|",
        *[f"| {i} | {kind} | {'Pass' if ok else 'FAIL'} | {note.replace('|', '/')} |" for i, kind, ok, note in rows], "",
        "Model calls in this run:", "", gateway_summary(conn), "",
    ])
    (ROOT / "evals" / "results-golden.md").write_text(report)
    (ROOT / "evals" / "results-golden.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    main()
