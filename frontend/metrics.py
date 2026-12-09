# bs"d - lehagdil torah velahadir
"""GA4 event production and the session-scoped administrative opt-out."""

from __future__ import annotations

import os
import logging
from pathlib import Path
from uuid import uuid4

import streamlit as st
import streamlit.components.v1 as components

from system_common.DeploymentSetup import is_testing_setup
from system_common.UrlPaths import BASE_URL, PARAM_ADMIN, PARAM_LANG, PARAM_NAVIGATION_ORIGIN, URL_PATHS

MEASUREMENT_ID = os.environ.get("GA4_MEASUREMENT_ID", "G-9ZHLKD65GM")
_ADMIN_STATE = "_metrics_admin"
_EVENTS = "_metrics_events"
_AUDIT_SESSION = "_audit_session"
_AUDIT_PAGE = "_audit_page"
_ORIGIN_HINTS = {"entity_relationship_sources", "descendants_entity_search", "descendants_source_search"}
_component = components.declare_component(
    "eitz_metrics", path=str(Path(__file__).parent / "components" / "metrics_client")
)


def init_admin() -> None:
    """Keep the explicit admin setting when Streamlit changes pages or clears a query."""
    values = st.query_params.get_all(PARAM_ADMIN)
    if values:
        # Invalid values fail closed rather than accidentally enabling analytics.
        value = "false" if all(raw.lower() == "false" for raw in values) else "true"
        st.session_state[_ADMIN_STATE] = value
        if values != [value]:
            st.query_params[PARAM_ADMIN] = value
    elif _ADMIN_STATE in st.session_state:
        st.query_params[PARAM_ADMIN] = st.session_state[_ADMIN_STATE]
    if st.session_state.get(_ADMIN_STATE) == "true":
        st.session_state.pop(_EVENTS, None)


def admin_params() -> dict[str, str]:
    value = st.session_state.get(_ADMIN_STATE)
    if value in ("true", "false"):
        return {PARAM_ADMIN: value}
    # Also works in page/fragment tests and before the shared app initializes.
    values = st.query_params.get_all(PARAM_ADMIN)
    if values:
        return {PARAM_ADMIN: "false" if all(raw.lower() == "false" for raw in values) else "true"}
    return {}


def is_testing_environment() -> bool:
    return is_testing_setup()


def shared_params() -> dict[str, str]:
    """Query params that must survive every navigation: admin flag and language."""
    params = admin_params()
    lang = st.session_state.get("lang")
    if lang:
        params[PARAM_LANG] = lang
    else:
        values = st.query_params.get_all(PARAM_LANG)
        if values:
            params[PARAM_LANG] = values[0]
    return params


def _audit(name: str, lang: str, params: dict) -> None:
    """Save the action in Redis (every setup, admin sessions tagged); never raises into the UI."""
    try:
        from backend.monitoring.audit import get_action_log
        from backend.monitoring.models import ActionEvent, clip_params

        session = st.session_state.setdefault(_AUDIT_SESSION, uuid4().hex[:8])
        get_action_log().record(ActionEvent(
            name=name, session=session, lang=lang,
            page=st.session_state.get(_AUDIT_PAGE, ""),
            admin=admin_params().get(PARAM_ADMIN) == "true",
            params=clip_params(params),
        ))
    except Exception as exc:
        logging.getLogger(__name__).warning("Action audit failed (%s).", type(exc).__name__)


def record_page_view(page_path: str, lang: str) -> None:
    """Audit-only event (Google Analytics tracks page views itself in the browser component)."""
    if st.session_state.get(_AUDIT_PAGE) == page_path:
        return
    st.session_state[_AUDIT_PAGE] = page_path
    _audit("page_view", lang, {"path": page_path or "/"})


def record(name: str, lang: str, **params: str | int) -> None:
    _audit(name, lang, params)
    if is_testing_environment() or admin_params().get(PARAM_ADMIN) == "true":
        return
    events = st.session_state.setdefault(_EVENTS, [])
    events.append({"id": uuid4().hex, "name": name, "app_language": lang, **params})


def record_entity_search(entity_type: str, entity_id: str, entity_name: str, lang: str) -> None:
    record("app_search", lang, search_type="entity", entity_types=entity_type,
           entity_ids=entity_id, entity_names=entity_name)


def has_pending_events() -> bool:
    return bool(st.session_state.get(_EVENTS))


def render(lang: str) -> None:
    if is_testing_environment():
        st.session_state.pop(_EVENTS, None)
        return
    events = st.session_state.pop(_EVENTS, [])
    origin = st.query_params.get(PARAM_NAVIGATION_ORIGIN)
    _component(
        key="metrics_client",
        measurement_id=MEASUREMENT_ID,
        base_url=BASE_URL,
        paths=list(URL_PATHS.values()),
        language=lang,
        origin_hint=origin if origin in _ORIGIN_HINTS else "",
        events=events,
        default=None,
    )
