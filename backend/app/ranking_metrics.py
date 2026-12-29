"""Standard measures of how good a ranked list of search results is.

Every function takes the same two things:
- ranked: the ids the search returned, best first
- grades: how relevant each id is to the question, judged by a person.
          2 = holds the answer, 1 = related and useful, missing = not relevant.

Precision, recall, MRR and MAP only ask "relevant or not". nDCG also uses the grade.
Pure functions with no database or model, so they are tested exactly (tests/test_ranking_metrics.py).
"""
import math


def precision_at_k(ranked: list, grades: dict, k: int) -> float:
    """Of the top k results, the share that are relevant. Low = the list is padded with noise."""
    return sum(1 for item in ranked[:k] if grades.get(item, 0) > 0) / k


def best_precision_at_k(grades: dict, k: int) -> float:
    """The highest precision@k any search could reach. With 2 relevant sections and k=5 it is 0.4."""
    return min(len(grades), k) / k


def recall_at_k(ranked: list, grades: dict, k: int) -> float:
    """Of all the relevant sections that exist, the share that made the top k. Low = things were missed."""
    return sum(1 for item in ranked[:k] if grades.get(item, 0) > 0) / len(grades) if grades else 0.0


def reciprocal_rank(ranked: list, wanted) -> float:
    """1 / the position of the first wanted result: 1.0 if it is first, 0.5 if second, 0 if absent.

    `wanted` is a set of ids. Averaged over many questions this is MRR, mean reciprocal rank.
    """
    for position, item in enumerate(ranked, start=1):
        if item in wanted:
            return 1 / position
    return 0.0


def average_precision(ranked: list, grades: dict, k: int) -> float:
    """Precision measured at each position where a relevant result appears, then averaged.

    It rewards putting ALL the relevant results near the top, not just the first one.
    Averaged over many questions this is MAP, mean average precision.
    """
    found, total = 0, 0.0
    for position, item in enumerate(ranked[:k], start=1):
        if grades.get(item, 0) > 0:
            found += 1
            total += found / position
    return total / min(len(grades), k) if grades else 0.0


def dcg(gains: list[int]) -> float:
    """Discounted cumulative gain: each result's gain, worth less the lower it sits in the list."""
    return sum((2 ** gain - 1) / math.log2(position + 1) for position, gain in enumerate(gains, start=1))


def ndcg_at_k(ranked: list, grades: dict, k: int) -> float:
    """DCG of this ranking divided by the DCG of the perfect ranking, so 1.0 = perfect order.

    The only measure here that uses the grade: the answer section above a merely related one scores higher.
    """
    ideal = dcg(sorted(grades.values(), reverse=True)[:k])
    return dcg([grades.get(item, 0) for item in ranked[:k]]) / ideal if ideal else 0.0
