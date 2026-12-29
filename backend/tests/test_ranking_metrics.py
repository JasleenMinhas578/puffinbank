"""The retrieval measures, checked against numbers worked out by hand."""
import math

import pytest

from app import ranking_metrics as m

# Two relevant sections: "a" holds the answer (2), "b" is related (1).
GRADES = {"a": 2, "b": 1}


def test_precision_counts_relevant_results_in_the_top_k():
    assert m.precision_at_k(["a", "x", "b", "y", "z"], GRADES, 5) == pytest.approx(0.4)
    assert m.precision_at_k(["x", "a"], GRADES, 1) == 0
    assert m.best_precision_at_k(GRADES, 5) == pytest.approx(0.4)


def test_recall_is_the_share_of_relevant_sections_found():
    assert m.recall_at_k(["a", "x", "y"], GRADES, 3) == 0.5
    assert m.recall_at_k(["a", "b"], GRADES, 5) == 1
    assert m.recall_at_k(["x", "y"], GRADES, 5) == 0


def test_reciprocal_rank_is_one_over_the_first_wanted_position():
    assert m.reciprocal_rank(["a", "x"], {"a"}) == 1
    assert m.reciprocal_rank(["x", "y", "a"], {"a"}) == pytest.approx(1 / 3)
    assert m.reciprocal_rank(["x", "y"], {"a"}) == 0


def test_average_precision_rewards_all_relevant_results_near_the_top():
    assert m.average_precision(["a", "b", "x"], GRADES, 5) == 1
    # relevant at positions 1 and 3: (1/1 + 2/3) / 2
    assert m.average_precision(["a", "x", "b"], GRADES, 5) == pytest.approx((1 + 2 / 3) / 2)
    assert m.average_precision(["x", "y"], GRADES, 5) == 0


def test_ndcg_is_one_for_the_perfect_order_and_lower_when_the_answer_sits_below():
    assert m.ndcg_at_k(["a", "b", "x"], GRADES, 5) == pytest.approx(1)
    ideal = 3 / math.log2(2) + 1 / math.log2(3)
    swapped = 1 / math.log2(2) + 3 / math.log2(3)
    assert m.ndcg_at_k(["b", "a", "x"], GRADES, 5) == pytest.approx(swapped / ideal)
    assert m.ndcg_at_k(["b", "a"], GRADES, 5) < 1
    assert m.ndcg_at_k(["x"], GRADES, 5) == 0


def test_no_relevant_sections_gives_zero_not_an_error():
    assert m.recall_at_k(["a"], {}, 5) == 0
    assert m.average_precision(["a"], {}, 5) == 0
    assert m.ndcg_at_k(["a"], {}, 5) == 0
