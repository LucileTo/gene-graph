# Tests the ALS candidate rule of src/candidates.py.

import pandas as pd

from src.candidates import candidate_relations, recompute_relation, summarize_candidates

OXIDATIVE_STRESS = "MECH:oxidative_stress"
RILUZOLE = "MESH:D019782"


def make_relation(molecule_id: str, relation: str, mechanism_id: str, pmids: list[str]) -> dict:
    return {"subject_id": molecule_id, "subject": molecule_id, "relation": relation,
            "object_id": mechanism_id, "object": mechanism_id, "pmids": pmids,
            "evidence_levels": ["in_vivo"] * len(pmids)}


def find_candidates(*relations: dict) -> pd.DataFrame:
    return summarize_candidates(candidate_relations(pd.DataFrame(relations))).set_index("molecule_id")


def test_beneficial_direction_is_a_candidate():
    candidates = find_candidates(make_relation("MESH:A", "inhibits", OXIDATIVE_STRESS, ["1"]))
    assert "MESH:A" in candidates.index


def test_harmful_direction_only_is_not_a_candidate():
    candidates = find_candidates(make_relation("MESH:B", "activates", OXIDATIVE_STRESS, ["1"]))
    assert "MESH:B" not in candidates.index


def test_opposite_effect_is_counted_against():
    candidates = find_candidates(make_relation("MESH:A", "inhibits", OXIDATIVE_STRESS, ["1", "2"]),
                                 make_relation("MESH:A", "activates", OXIDATIVE_STRESS, ["3"]))
    assert candidates.loc["MESH:A", "n_articles_against"] == 1


def test_known_als_molecule_is_flagged():
    candidates = find_candidates(make_relation(RILUZOLE, "inhibits", "MECH:excitotoxicity", ["1"]))
    assert candidates.loc[RILUZOLE, "known_in_als"] == "yes"


def test_only_in_vivo_or_human_articles_are_counted():
    relation = make_relation("MESH:A", "inhibits", OXIDATIVE_STRESS, ["1", "2", "3"])
    relation["evidence_levels"] = ["in_vitro", "in_vivo", "human"]
    assert find_candidates(relation).loc["MESH:A", "n_articles_in_vivo_or_human"] == 2


def test_core_als_mechanism_is_flagged():
    candidates = find_candidates(make_relation("MESH:A", "inhibits", "MECH:excitotoxicity", ["1"]),
                                 make_relation("MESH:B", "inhibits", OXIDATIVE_STRESS, ["2"]))
    assert list(candidates["als_core_mechanism"]) == ["yes", "no"]


def test_in_vivo_or_human_articles_rank_first():
    in_vitro = make_relation("MESH:A", "inhibits", OXIDATIVE_STRESS, ["1", "2"])
    in_vitro["evidence_levels"] = ["in_vitro", "in_vitro"]
    candidates = find_candidates(in_vitro, make_relation("MESH:B", "inhibits", OXIDATIVE_STRESS, ["3"]))
    assert list(candidates.index) == ["MESH:B", "MESH:A"]


def make_tested_relation() -> pd.Series:
    return pd.Series({"pmids": ["1", "2", "3", "4"], "evidences": ["a", "b", "c", "d"],
                      "outcomes": ["negative", "positive", "positive", "negative"], "years": [2010, 2019, 2023, None],
                      "evidence_levels": ["human", "in_vivo", "in_vitro", "human"]})


def test_only_articles_of_the_selected_years_are_kept():
    relation = recompute_relation(make_tested_relation(), (2015, 2026))
    assert (relation["pmids"], relation["n_articles"]) == (["2", "3"], 2)
    assert (relation["evidence_level"], relation["outcome"]) == ("in_vivo", "positive")


def test_articles_without_a_year_are_dropped():
    assert "4" not in recompute_relation(make_tested_relation(), (2005, 2026))["pmids"]


def test_range_without_article_gives_no_article():
    assert recompute_relation(make_tested_relation(), (2000, 2005))["n_articles"] == 0
