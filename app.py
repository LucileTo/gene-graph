# Entry point of the Streamlit app (streamlit run app.py): shared sidebar and CSS, then the selected page.

import streamlit as st

from ui.common import STYLE_PATH, render_sidebar

st.set_page_config(page_title="Mechanism Knowledge Graph", page_icon="🧬", layout="wide")
st.html(STYLE_PATH)
page = st.navigation([st.Page("ui/graph.py", title="Graph", icon="🕸️"),
                      st.Page("ui/table.py", title="Table", icon="📋"),
                      st.Page("ui/candidates.py", title="Candidates", icon="💊")])
render_sidebar()
page.run()
