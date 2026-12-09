"""Temporary smoke test: a plain Streamlit script with no st.App and no MCP."""

import sys

import streamlit as st

print("smoke.py running", file=sys.stderr, flush=True)
st.write(f"Hello. Python {sys.version.split()[0]}, Streamlit {st.__version__}")
