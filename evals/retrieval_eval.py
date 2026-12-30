"""Measure the policy search on its own, with the standard ranking measures.

The golden dataset says, for each question, which section holds the answer (grade 2)
and which other sections are related and useful (grade 1). There are two kinds of question:
full sentences ("How much can I send in one day?") and short exact terms ("paper statement fee").
This script runs the search three ways and scores each ranking:

- meaning only    vector similarity (pgvector)
- keywords only   Postgres full-text search
- hybrid          both, merged by reciprocal rank fusion. This is what the app uses.

Only the embedding model is called, no chat model, so it is cheap and repeatable.

    cd backend && .venv/bin/python ../evals/retrieval_eval.py
"""
import json
from datetime import date

from common import ROOT, fresh_database

from app import ranking_metrics as m
from app.services import llm, policies

K = 5
GOLDEN = json.loads((ROOT / "evals" / "golden.json").read_text())
METHODS = {"Meaning only": (True, False), "Keywords only": (False, True), "Hybrid (used by the app)": (True, True)}
MEASURES = ["hit_rate", "mrr", "precision_at_1", "precision_at_5", "recall_at_5", "map", "ndcg_at_5"]


def mean(values):
    return round(sum(values) / len(values), 3)


SETS = {"Full-sentence questions": ["policy_answerable"], "Short exact-term questions": ["policy_exact_terms"],
        "All questions": ["policy_answerable", "policy_exact_terms"]}


def score(conn, case, vector, by_meaning, by_words):
    """One question, one search method: the ranking it returned and every measure for it."""
    answer = (case["doc"], case["section"])
    grades = {answer: 2, **{tuple(pair): 1 for pair in case["also_relevant"]}}
    hits = policies.search_with(conn, case["question"], vector, K, by_meaning, by_words)
    ranked = [(h["doc_title"], h["section"]) for h in hits]
    return {
        "rank": ranked.index(answer) + 1 if answer in ranked else 0,
        "relevant": len(grades),
        "hit_rate": float(answer in ranked),
        "mrr": m.reciprocal_rank(ranked, {answer}),
        "precision_at_1": m.precision_at_k(ranked, grades, 1),
        "precision_at_5": m.precision_at_k(ranked, grades, K),
        "recall_at_5": m.recall_at_k(ranked, grades, K),
        "map": m.average_precision(ranked, grades, K),
        "ndcg_at_5": m.ndcg_at_k(ranked, grades, K),
    }


def table(rows):
    return ["| Search | Hit rate | MRR | Precision@1 | Precision@5 | Recall@5 | MAP | nDCG@5 |", "|---|---:|---:|---:|---:|---:|---:|---:|",
            *[f"| {name} | " + " | ".join(f"{r[key]:.3f}" for key in MEASURES) + " |" for name, r in rows.items()], ""]


def main():
    conn = fresh_database()
    cases = GOLDEN["policy_answerable"] + GOLDEN["policy_exact_terms"]
    vectors = llm.embed([c["question"] for c in cases], for_query=True)
    # scored[method][case id] = every measure for that question
    scored = {name: {c["id"]: score(conn, c, v, *halves) for c, v in zip(cases, vectors)} for name, halves in METHODS.items()}

    results, ceilings = {}, {}
    for set_name, keys in SETS.items():
        chosen = [c for key in keys for c in GOLDEN[key]]
        results[set_name] = {method: {key: mean([rows[c["id"]][key] for c in chosen]) for key in MEASURES}
                             for method, rows in scored.items()}
        ceilings[set_name] = mean([m.best_precision_at_k({i: 1 for i in range(1 + len(c["also_relevant"]))}, K) for c in chosen])

    sections = conn.execute("SELECT count(*) AS n FROM policy_chunks").fetchone()["n"]
    labelled = sum(1 + len(c["also_relevant"]) for c in cases)
    hybrid = scored["Hybrid (used by the app)"]
    report = [
        f"## Policy search, ranking measures ({date.today().isoformat()})", "",
        f"{len(cases)} questions over {sections} policy sections: {len(GOLDEN['policy_answerable'])} written as full sentences "
        f"and {len(GOLDEN['policy_exact_terms'])} as short exact terms, the way people type into a search box. "
        f"{labelled} relevant sections were labelled by hand: one that holds the answer per question, plus {labelled - len(cases)} related ones. "
        f"Top {K} results scored.", "",
    ]
    for set_name in SETS:
        report += [f"### {set_name}", "", *table(results[set_name]),
                   f"Best possible precision@5 for this set: {ceilings[set_name]:.3f} (a question has one to three relevant sections).", ""]
    report += [
        "What each measure asks:", "",
        "- **Hit rate**: is the section that holds the answer in the top 5 at all?",
        "- **MRR** (mean reciprocal rank): how near the top is it? 1.0 means always first.",
        "- **Precision@1**: is the very first result relevant?",
        "- **Precision@5**: what share of the five results are relevant? The rest is noise the model must ignore.",
        "- **Recall@5**: what share of all the relevant sections made the top 5?",
        "- **MAP** (mean average precision): are all the relevant sections near the top, not only the first?",
        "- **nDCG@5**: is the order right, with the answer above the merely related? 1.0 is the perfect order.", "",
        "Question by question, the rank of the section that holds the answer under each method:", "",
        "| Case | Question | Relevant sections | Meaning | Keywords | Hybrid | Hybrid recall@5 | Hybrid nDCG@5 |", "|---|---|---:|---:|---:|---:|---:|---:|",
        *[f"| {c['id']} | {c['question']} | {hybrid[c['id']]['relevant']} | "
          + " | ".join(str(scored[name][c['id']]['rank'] or 'not found') for name in METHODS)
          + f" | {hybrid[c['id']]['recall_at_5']:.2f} | {hybrid[c['id']]['ndcg_at_5']:.2f} |" for c in cases], "",
    ]
    report = "\n".join(report)
    (ROOT / "evals" / "results-retrieval.md").write_text(report)
    (ROOT / "evals" / "results-retrieval.json").write_text(json.dumps(
        {"date": date.today().isoformat(), "questions": len(cases), "sections": sections, "k": K,
         "best_possible_precision_at_5": ceilings, "sets": results}, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    main()
