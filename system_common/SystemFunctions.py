# bs"d - lehagdil torah velahadir
import logging
from datetime import datetime
import os
import streamlit as st
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


def get_ts_str() -> str:
    return datetime.now().isoformat()

def get_ts_datetime() -> datetime:
    return datetime.now().replace(microsecond=0)


def get_ts_readable_str(ts: str) -> str:
    dt = datetime.fromisoformat(ts)
    return dt.strftime("%A, %B %d, %Y at %I:%M %p")

def get_secret(key: str) -> str | None:
    dotenv_available = load_dotenv is not None
    if load_dotenv:
        load_dotenv()

    value = os.getenv(key)
    if value is not None:
        return value

    try:
        if key in st.secrets:
            return st.secrets[key]
    except FileNotFoundError:
        if dotenv_available:
            return None

    if dotenv_available:
        return None
    logging.error(f"Secret key {key} not found.")
    return None


