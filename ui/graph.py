# Graph page: an Obsidian-like force graph (force-graph + d3-force) of the filtered relations.

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from ui.common import COLORS, STYLE_PATH

GRAPH_JS_PATH = Path(__file__).resolve().parent / "graph.js"


def graph_data(edges: pd.DataFrame) -> dict:
    nodes = {}
    for side in ("subject", "object"):
        for node_id, name, label in zip(edges[f"{side}_id"], edges[side], edges[f"{side}_type"]):
            nodes[node_id] = {"id": node_id, "name": name, "color": COLORS.get(label, "#a3a29c")}
    links = [{"source": s, "target": o} for s, o in zip(edges["subject_id"], edges["object_id"])]
    return {"nodes": list(nodes.values()), "links": links}


def draw_graph(edges: pd.DataFrame) -> str:
    # "</" is escaped so that a name can not close the <script> tag
    data = json.dumps(graph_data(edges)).replace("</", "<\\/")
    script = GRAPH_JS_PATH.read_text().replace("__DATA__", data)
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>{STYLE_PATH.read_text()}</style>
<script src="https://unpkg.com/force-graph@1.52.1"></script></head>
<body class="graph-frame"><div id="graph"></div><script>{script}</script></body></html>"""


view = st.session_state["view"]
if view.empty:
    st.warning("No relation to draw with the current filters.")
else:
    legend = " &nbsp; ".join(f"<span class='legend-dot-{label.lower()}'>●</span> {label}" for label in COLORS)
    st.markdown(f"{legend} &nbsp;|&nbsp; **Click** a node to highlight it and its links, "
                "click the background to go back.", unsafe_allow_html=True)
    st.iframe(draw_graph(view))
