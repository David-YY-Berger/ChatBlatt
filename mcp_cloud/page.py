"""Standalone version of the website's MCP information page."""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
for path in (ROOT, FRONTEND):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from components.layout import apply_layout, language_selector
from pages import mcp_setup
from system_common.Constants import DEFAULT_LANG

st.set_page_config(page_title="Eitz Habina MCP", layout="wide")
if "lang" not in st.session_state:
    st.session_state["lang"] = DEFAULT_LANG
lang = language_selector(st.session_state["lang"])
st.session_state["lang"] = lang
apply_layout(lang)
mcp_setup.render(lang)
