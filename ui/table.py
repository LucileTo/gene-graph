# Table page: all the relations of the selected years, with the evidence of the selected one.

import pandas as pd
import streamlit as st

from ui.common import show_articles


def show_evidence(table: pd.DataFrame) -> None:
    columns = ["subject", "relation", "object", "n_articles", "evidence_level", "certainty", "outcome"]
    selection = st.dataframe(table[columns], hide_index=True, width="stretch",
                             on_select="rerun", selection_mode="single-row")
    if selection.selection.rows:
        row = table.iloc[selection.selection.rows[0]]
        st.markdown(f"#### {row['subject']} → **{row['relation']}** → {row['object']}")
        show_articles(row)


relations = st.session_state["relations"]
st.title("Table")
st.subheader(f"{len(relations)} relations — select a row to see the evidence")
show_evidence(relations.sort_values("n_articles", ascending=False))
