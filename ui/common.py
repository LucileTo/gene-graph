# Shared code of the pages: Neo4j data loading and the sidebar filters.

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

STYLE_PATH = Path(__file__).resolve().parent / "style.css"
COLORS = {"Mechanism": "#7b4fd6", "Disease": "#1baf7a", "Molecule": "#eb6834"}
MAX_EDGES = 200


@st.cache_resource
def get_driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


@st.cache_data
def load_data() -> pd.DataFrame:
    query = """
    MATCH (s:Entity)-[r]->(o:Entity)
    RETURN s.id AS subject_id, s.name AS subject, s.type AS subject_type,
           type(r) AS relation,
           o.id AS object_id, o.name AS object, o.type AS object_type,
           coalesce(r.source, 'llm') AS source,
           coalesce(r.n_articles, 0) AS n_articles,
           coalesce(r.certainty, 'established') AS certainty,
           r.outcome AS outcome, r.pmids AS pmids, r.evidences AS evidences,
           r.outcomes AS outcomes, r.years AS years,
           r.evidence_level AS evidence_level, r.evidence_levels AS evidence_levels
    """
    with get_driver().session() as session:
        rows = [record.data() for record in session.run(query)]
    columns = ["subject_id", "subject", "subject_type", "relation", "object_id", "object",
               "object_type", "source", "n_articles", "certainty", "outcome", "pmids",
               "evidences", "outcomes", "years", "evidence_level", "evidence_levels"]
    data = pd.DataFrame(rows, columns=columns)
    for column in ("pmids", "evidences", "outcomes", "years", "evidence_levels"):
        data[column] = data[column].apply(lambda v: v if isinstance(v, list) else [])
    return data


# Drawn in the entry point, so the filter stays the same on every page.
# The relations to show are kept in st.session_state for the pages.
def render_sidebar() -> None:
    st.sidebar.title("🧬 Mechanism Knowledge Graph")
    relations = load_data()
    if relations.empty:
        st.info("Neo4j is empty. Run the pipeline, then `python neo4j/query_connection.py`.")
        st.stop()

    st.sidebar.header("Filters")
    years = st.sidebar.slider("Publication years", 2015, 2026, (2020, 2026))
    in_years = relations["years"].apply(lambda ys: any(years[0] <= int(y) <= years[1] for y in ys if y))
    filtered = relations[in_years]
    st.session_state["view"] = filtered.nlargest(MAX_EDGES, "n_articles")
