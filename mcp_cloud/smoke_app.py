"""Temporary smoke test: minimal st.App with no MCP and no custom lifespan."""

import sys
from pathlib import Path

from streamlit.starlette import App

print("smoke_app.py loaded", file=sys.stderr, flush=True)
app = App(Path(__file__).with_name("smoke.py"))
