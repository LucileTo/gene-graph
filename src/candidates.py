# Finds the ALS candidates: molecules that act on a mechanism in the direction that is beneficial in ALS.

import pandas as pd

from src.graph_model import (ALS_BENEFICIAL_EFFECT, ALS_CORE_MECHANISMS, KNOWN_ALS_MOLECULES, best_evidence_level,
                             summarize_outcome)

KNOWN_ALS_IDS = set().union(*KNOWN_ALS_MOLECULES.values())


# Rebuilds a relation from the articles published in the chosen years only
def recompute_relation(relation: pd.Series, years: tuple[int, int]) -> pd.Series:
    kept = [i for i, year in enumerate(relation["years"]) if year and years[0] <= int(year) <= years[1]]
    relation = relation.copy()
    for column in ("pmids", "evidences", "outcomes", "years", "evidence_levels"):
        relation[column] = [relation[column][i] for i in kept]

    relation["n_articles"] = len(set(relation["pmids"]))
    relation["evidence_level"] = best_evidence_level(relation["evidence_levels"])
    relation["outcome"] = summarize_outcome(relation["outcomes"])
    return relation


# The beneficial relations of each molecule, and its opposite ones on the same mechanisms
def candidate_relations(relations: pd.DataFrame) -> pd.DataFrame:
    effects = relations[relations["relation"].isin(["activates", "inhibits"])
                        & relations["object_id"].isin(ALS_BENEFICIAL_EFFECT)]
    effects = effects.assign(beneficial=[ALS_BENEFICIAL_EFFECT[mechanism] == relation
                                         for mechanism, relation in zip(effects["object_id"], effects["relation"])])
    beneficial_pairs = set(zip(effects["subject_id"][effects["beneficial"]], effects["object_id"][effects["beneficial"]]))
    return effects.loc[[pair in beneficial_pairs for pair in zip(effects["subject_id"], effects["object_id"])]]


def count_pmids(relations: pd.DataFrame) -> int:
    return len({pmid for pmids in relations["pmids"] for pmid in pmids})


def count_in_vivo_or_human_pmids(relations: pd.DataFrame) -> int:
    return len({pmid for pmids, levels in zip(relations["pmids"], relations["evidence_levels"])
                for pmid, level in zip(pmids, levels) if level in ("in_vivo", "human")})


def summarize_candidates(relations: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for molecule_id, group in relations.groupby("subject_id"):
        beneficial = group[group["beneficial"]]
        rows.append({
            "molecule_id": molecule_id,
            "molecule": group["subject"].iloc[0],
            "mechanisms": ", ".join(sorted(set(beneficial["object"]))),
            "als_core_mechanism": "yes" if set(beneficial["object_id"]) & ALS_CORE_MECHANISMS else "no",
            "n_articles_in_vivo_or_human": count_in_vivo_or_human_pmids(beneficial),
            "n_articles_for": count_pmids(beneficial),
            "n_articles_against": count_pmids(group[~group["beneficial"]]),
            "evidence_level": best_evidence_level([level for levels in beneficial["evidence_levels"] for level in levels]),
            "known_in_als": "yes" if molecule_id in KNOWN_ALS_IDS else "no",
        })
    candidates = pd.DataFrame(rows, columns=["molecule_id", "molecule", "mechanisms", "als_core_mechanism",
                                             "n_articles_in_vivo_or_human", "n_articles_for",
                                             "n_articles_against", "evidence_level", "known_in_als"])
    return candidates.sort_values(["n_articles_in_vivo_or_human", "n_articles_for", "n_articles_against"],
                                  ascending=[False, False, True])
