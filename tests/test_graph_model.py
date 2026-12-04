# Tests the evidence level and outcome summaries of src/graph_model.py.

from src.graph_model import best_evidence_level, summarize_outcome


def test_best_evidence_level_keeps_the_strongest():
    assert best_evidence_level(["in_vitro", "human", "in_vivo"]) == "human"


def test_best_evidence_level_of_no_level_is_none():
    assert best_evidence_level([]) is None


def test_best_evidence_level_ignores_empty_strings():
    assert best_evidence_level(["", "in_silico"]) == "in_silico"


def test_summarize_outcome_keeps_the_majority():
    assert summarize_outcome(["positive", "negative", "positive"]) == "positive"


def test_summarize_outcome_tie_is_inconclusive():
    assert summarize_outcome(["positive", "negative"]) == "inconclusive"


def test_summarize_outcome_without_outcome_is_none():
    assert summarize_outcome([None, None]) is None
