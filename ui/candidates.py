# Candidates page: molecules that act on a mechanism in the direction that is beneficial in ALS.

import json

import pandas as pd
import streamlit as st

from src.candidates import candidate_relations, summarize_candidates
from src.drug_phase import DRUG_PHASE_FILE
from ui.common import show_articles


def show_candidate(relations: pd.DataFrame) -> None:
    for _, relation in relations.sort_values("beneficial", ascending=False).iterrows():
        opposite = "" if relation["beneficial"] else " — ⚠️ *opposite effect*"
        st.markdown(f"#### {relation['subject']} → **{relation['relation']}** → {relation['object']}{opposite}")
        show_articles(relation)


st.title("Candidates")
st.caption("Candidates are hypotheses to prioritize, not recommendations.")
relations = candidate_relations(st.session_state["relations"])
candidates = summarize_candidates(relations)

# Without data/drug_phase.json (python -m src.drug_phase not run), no phase column and no approved filter
if DRUG_PHASE_FILE.exists():
    phases = json.loads(DRUG_PHASE_FILE.read_text("utf-8"))
    candidates.insert(2, "max_phase", [phases.get(i, {}).get("max_phase") for i in candidates["molecule_id"]])
    if st.checkbox("Approved drugs only (max_phase 4)"):
        candidates = candidates[candidates["max_phase"] == 4]
if st.checkbox("Core ALS mechanisms only"):
    candidates = candidates[candidates["als_core_mechanism"] == "yes"]

st.subheader(f"{len(candidates)} candidates — select a row to see the evidence")
selection = st.dataframe(candidates.drop(columns="molecule_id"), hide_index=True, width="stretch",
                         on_select="rerun", selection_mode="single-row")
if selection.selection.rows:
    molecule_id = candidates.iloc[selection.selection.rows[0]]["molecule_id"]
    show_candidate(relations[relations["subject_id"] == molecule_id])
