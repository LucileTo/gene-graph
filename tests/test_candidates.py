# Tests the ALS candidate rule of src/candidates.py.

import pandas as pd

from src.candidates import candidate_relations, summarize_candidates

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
