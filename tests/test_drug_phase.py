# Tests the matching of a molecule name with the ChEMBL hits (src/drug_phase.py).

from src.drug_phase import best_phase


def make_hit(chembl_id: str, pref_name: str | None, max_phase: str | None, synonyms: list[str] = ()) -> dict:
    return {"molecule_chembl_id": chembl_id, "pref_name": pref_name, "max_phase": max_phase,
            "molecule_synonyms": [{"molecule_synonym": synonym} for synonym in synonyms]}


def test_synonym_match_is_case_insensitive():
    assert best_phase("Rapamycin", [make_hit("CHEMBL413", "SIROLIMUS", "4.0", ["RAPAMYCIN"])]) == \
        {"chembl_id": "CHEMBL413", "max_phase": 4.0, "pref_name": "SIROLIMUS"}


def test_no_exact_match_gives_null_phase():
    assert best_phase("riluzol", [make_hit("CHEMBL744", "RILUZOLE", "4.0")]) == \
        {"chembl_id": None, "max_phase": None, "pref_name": None}


def test_highest_phase_wins():
    hits = [make_hit("CHEMBL1", "X", None), make_hit("CHEMBL2", "X", "2.0"), make_hit("CHEMBL3", "X", "3.0")]
    assert best_phase("x", hits) == {"chembl_id": "CHEMBL3", "max_phase": 3.0, "pref_name": "X"}
