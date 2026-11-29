# Table page: the relations shown in the graph, with the evidence of the selected one.

import pandas as pd
import streamlit as st


def show_evidence(table: pd.DataFrame, key: str) -> None:
    columns = ["subject", "relation", "object", "source", "n_articles", "certainty", "outcome"]
    selection = st.dataframe(table[columns], hide_index=True, width="stretch", key=key,
                             on_select="rerun", selection_mode="single-row")
    if selection.selection.rows:
        row = table.iloc[selection.selection.rows[0]]
        st.markdown(f"#### {row['subject']} → **{row['relation']}** → {row['object']}")
        for pmid, evidence, year, outcome in zip(row["pmids"], row["evidences"], row["years"], row["outcomes"]):
            extra = f" — outcome: **{outcome}**" if outcome else ""
            st.markdown(f"- [PMID {pmid}](https://pubmed.ncbi.nlm.nih.gov/{pmid}/) ({year}){extra}\n\n  > {evidence}")


view = st.session_state["view"]
st.title("Table")
st.subheader(f"{len(view)} relations — select a row to see the evidence")
show_evidence(view.sort_values("n_articles", ascending=False), key="relations_table")
