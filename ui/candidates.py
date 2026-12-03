# Candidates page: molecules that act on a mechanism in the direction that is beneficial in ALS.

import pandas as pd
import streamlit as st

from src.graph_model import ALS_BENEFICIAL_EFFECT, KNOWN_ALS_MOLECULES
from ui.common import EVIDENCE_LEVEL_ORDER, show_articles

KNOWN_ALS_IDS = set().union(*KNOWN_ALS_MOLECULES.values())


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


def summarize_candidates(relations: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for molecule_id, group in relations.groupby("subject_id"):
        beneficial = group[group["beneficial"]]
        levels = beneficial["evidence_level"].dropna()
        rows.append({
            "molecule_id": molecule_id,
            "molecule": group["subject"].iloc[0],
            "mechanisms": ", ".join(sorted(set(beneficial["object"]))),
            "n_articles_for": count_pmids(beneficial),
            "n_articles_against": count_pmids(group[~group["beneficial"]]),
            "evidence_level": min(levels, key=EVIDENCE_LEVEL_ORDER.index) if len(levels) else None,
            "known_in_als": "yes" if molecule_id in KNOWN_ALS_IDS else "no",
        })
    candidates = pd.DataFrame(rows, columns=["molecule_id", "molecule", "mechanisms", "n_articles_for",
                                             "n_articles_against", "evidence_level", "known_in_als"])
    return candidates.sort_values(["n_articles_for", "n_articles_against"], ascending=[False, True])


def show_candidate(relations: pd.DataFrame) -> None:
    for _, relation in relations.sort_values("beneficial", ascending=False).iterrows():
        opposite = "" if relation["beneficial"] else " — ⚠️ *opposite effect*"
        st.markdown(f"#### {relation['subject']} → **{relation['relation']}** → {relation['object']}{opposite}")
        show_articles(relation)


st.title("Candidates")
st.caption("Candidates are hypotheses to prioritize, not recommendations.")
relations = candidate_relations(st.session_state["relations"])
candidates = summarize_candidates(relations)
st.subheader(f"{len(candidates)} candidates — select a row to see the evidence")
selection = st.dataframe(candidates.drop(columns="molecule_id"), hide_index=True, width="stretch",
                         on_select="rerun", selection_mode="single-row")
if selection.selection.rows:
    molecule_id = candidates.iloc[selection.selection.rows[0]]["molecule_id"]
    show_candidate(relations[relations["subject_id"] == molecule_id])
