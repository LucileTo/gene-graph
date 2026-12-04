# Tests the checks of the LLM relations and their merge into graph edges (src/associations_llm.py).

from src.associations_llm import EVIDENCE_MIN_SCORE, ExtractedRelation, check_relation, merge_triplets
from src.graph_model import DISEASE, MECHANISM, MOLECULE

RAPAMYCIN, AUTOPHAGY, PARKINSON, ALS = "MESH:D020123", "MECH:autophagy", "MESH:D010300", "MESH:D000690"
PLANT_EXTRACT = "TEXT:ginkgo_extract"
ENTITIES = {RAPAMYCIN: {"type": MOLECULE}, AUTOPHAGY: {"type": MECHANISM},
            PARKINSON: {"type": DISEASE}, ALS: {"type": DISEASE}, PLANT_EXTRACT: {"type": MOLECULE}}
EVIDENCE = "Rapamycin induced autophagy in dopaminergic neurons."
TEXT = "Rapamycin in Parkinson disease\nWe treated mice. " + EVIDENCE + " It also reduced cell death."


def make_relation(subject_id: str, relation: str, object_id: str, evidence: str = EVIDENCE) -> ExtractedRelation:
    return ExtractedRelation(subject={"text": "subject", "id": subject_id}, relation=relation,
                             object={"text": "object", "id": object_id}, evidence=evidence,
                             certainty="established", negated=False, evidence_level="in_vivo")


def rejection_reason(relation: ExtractedRelation) -> str | None:
    return check_relation(relation, ENTITIES, TEXT, EVIDENCE_MIN_SCORE)[1]


def test_valid_relation_is_accepted():
    assert rejection_reason(make_relation(RAPAMYCIN, "activates", AUTOPHAGY)) is None


def test_unknown_entity_is_rejected():
    assert rejection_reason(make_relation("MESH:D999999", "activates", AUTOPHAGY)) == "unknown_entity"


def test_unnormalized_molecule_is_rejected():
    assert rejection_reason(make_relation(PLANT_EXTRACT, "activates", AUTOPHAGY)) == "unnormalized_entity"


def test_als_entity_is_rejected():
    assert rejection_reason(make_relation(AUTOPHAGY, "involved_in", ALS)) == "als_excluded"


def test_evidence_not_in_abstract_is_rejected():
    relation = make_relation(RAPAMYCIN, "activates", AUTOPHAGY, evidence="Metformin restored axonal transport in rats.")
    assert rejection_reason(relation) == "evidence_not_found"


def test_wrong_entity_types_are_rejected():
    assert rejection_reason(make_relation(RAPAMYCIN, "involved_in", PARKINSON)) == "wrong_entity_types"


def test_self_relation_is_rejected():
    assert rejection_reason(make_relation(RAPAMYCIN, "activates", RAPAMYCIN)) == "self_relation"


def make_triplet(pmid: str) -> dict:
    return {"subject": {"id": RAPAMYCIN}, "subject_type": MOLECULE, "relation": "activates",
            "object": {"id": AUTOPHAGY}, "object_type": MECHANISM, "negated": False, "pmid": pmid,
            "evidence": EVIDENCE, "outcome": None, "evidence_level": "in_vivo", "certainty": "established",
            "model": "test-model", "prompt_version": "test"}


def test_same_relation_from_two_articles_is_one_edge():
    edges = merge_triplets([make_triplet("1"), make_triplet("2")], names={}, years={})
    assert len(edges) == 1
    assert edges[0]["pmids"] == ["1", "2"]
