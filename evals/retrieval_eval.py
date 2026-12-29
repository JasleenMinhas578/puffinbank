"""Measure the policy search on its own, with the standard ranking measures.

The golden dataset says, for each question, which section holds the answer (grade 2)
and which other sections are related and useful (grade 1). This script runs the search
three ways and scores each ranking:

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


def main():
    conn = fresh_database()
    cases = GOLDEN["policy_answerable"]
    vectors = llm.embed([c["question"] for c in cases], for_query=True)
    results, per_case = {}, []
    for name, (by_meaning, by_words) in METHODS.items():
        scores = {key: [] for key in MEASURES}
        for case, vector in zip(cases, vectors):
            answer = (case["doc"], case["section"])
            grades = {answer: 2, **{tuple(pair): 1 for pair in case["also_relevant"]}}
            hits = policies.search_with(conn, case["question"], vector, K, by_meaning, by_words)
            ranked = [(h["doc_title"], h["section"]) for h in hits]
            row = {
                "hit_rate": float(answer in ranked),
                "mrr": m.reciprocal_rank(ranked, {answer}),
                "precision_at_1": m.precision_at_k(ranked, grades, 1),
                "precision_at_5": m.precision_at_k(ranked, grades, K),
                "recall_at_5": m.recall_at_k(ranked, grades, K),
                "map": m.average_precision(ranked, grades, K),
                "ndcg_at_5": m.ndcg_at_k(ranked, grades, K),
            }
            for key, value in row.items():
                scores[key].append(value)
            if by_meaning and by_words:
                per_case.append((case["id"], case["question"], len(grades), ranked.index(answer) + 1 if answer in ranked else 0, row))
        results[name] = {key: mean(values) for key, values in scores.items()}

    sections = conn.execute("SELECT count(*) AS n FROM policy_chunks").fetchone()["n"]
    labelled = sum(1 + len(c["also_relevant"]) for c in cases)
    ceiling = mean([m.best_precision_at_k({i: 1 for i in range(1 + len(c["also_relevant"]))}, K) for c in cases])
    report = "\n".join([
        f"## Policy search, ranking measures ({date.today().isoformat()})", "",
        f"{len(cases)} questions over {sections} policy sections. {labelled} relevant sections were labelled by hand: "
        f"one that holds the answer per question, plus {labelled - len(cases)} related ones. Top {K} results scored.", "",
        "| Search | Hit rate | MRR | Precision@1 | Precision@5 | Recall@5 | MAP | nDCG@5 |", "|---|---:|---:|---:|---:|---:|---:|---:|",
        *[f"| {name} | " + " | ".join(f"{r[key]:.3f}" for key in MEASURES) + " |" for name, r in results.items()], "",
        f"Precision@5 cannot reach 1.0 here: a question has one to three relevant sections, so the best possible average is {ceiling:.3f}.", "",
        "What each measure asks:", "",
        "- **Hit rate**: is the section that holds the answer in the top 5 at all?",
        "- **MRR** (mean reciprocal rank): how near the top is it? 1.0 means always first.",
        "- **Precision@1**: is the very first result relevant?",
        "- **Precision@5**: what share of the five results are relevant? The rest is noise the model must ignore.",
        "- **Recall@5**: what share of all the relevant sections made the top 5?",
        "- **MAP** (mean average precision): are all the relevant sections near the top, not only the first?",
        "- **nDCG@5**: is the order right, with the answer above the merely related? 1.0 is the perfect order.", "",
        "Hybrid search, question by question:", "",
        "| Case | Question | Relevant sections | Answer at rank | Recall@5 | nDCG@5 |", "|---|---|---:|---:|---:|---:|",
        *[f"| {i} | {q} | {n} | {rank or 'not found'} | {row['recall_at_5']:.2f} | {row['ndcg_at_5']:.2f} |" for i, q, n, rank, row in per_case], "",
    ])
    (ROOT / "evals" / "results-retrieval.md").write_text(report)
    (ROOT / "evals" / "results-retrieval.json").write_text(json.dumps(
        {"date": date.today().isoformat(), "questions": len(cases), "sections": sections, "k": K,
         "best_possible_precision_at_5": ceiling, "methods": results}, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    main()
