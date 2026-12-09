# bs"d - lehagdil torah velahadir
"""
Single source of truth for the web app's URL paths and query-parameter names.

Lives in ``system_common`` (importable by both ``frontend`` and ``backend``).
Nothing here touches the file system - for file/dir paths see ``backend/common/Paths.py``.

Streamlit limitation: a page's ``url_path`` cannot contain ``/``, so what would
naturally be ``/entity_search/people`` is the flat path ``/entity_search_people``.
"""

from __future__ import annotations

from urllib.parse import urlencode

from system_common.DeploymentSetup import DEPLOYMENT_URLS, DeploymentSetup, get_deployment_url

from system_common.Constants import (
    PAGE_ABOUT, PAGE_DOWNLOAD_SOURCES_MD, PAGE_ENTITY_SEARCH, PAGE_FAMILY_TREE, PAGE_HOME, PAGE_MCP, PAGE_NATIONS,
    PAGE_NUMBER_SEARCH, PAGE_PEOPLE, PAGE_PLACES, PAGE_SOURCE_SEARCH, PAGE_SYSTEM_MONITOR,
    PAGE_STUDIED_FROM, PAGE_PLACES_VISITED, PAGE_DESCENDANTS, PAGE_SYMBOLS, PAGE_TREES, PAGE_TRIBES,
)

try:
    BASE_URL = get_deployment_url()
except ValueError:
    # Tools that import paths without a deployment (e.g. pipeline scripts) get the Railway URL.
    BASE_URL = DEPLOYMENT_URLS[DeploymentSetup.RAILWAY_PROD]
PARAM_ADMIN = "admin"
PARAM_NAVIGATION_ORIGIN = "via"
PARAM_LANG = "lang"                   # "en" | "he"; carried on every URL

# page key -> url_path ("" = the default/landing page)
URL_PATHS: dict[str, str] = {
    PAGE_HOME: "",
    PAGE_ABOUT: "about",
    PAGE_MCP: "mcp_setup",
    PAGE_SOURCE_SEARCH: "source_search",
    PAGE_NUMBER_SEARCH: "number_search",
    PAGE_ENTITY_SEARCH: "entity_search",
    PAGE_SYSTEM_MONITOR: "system_monitor",
    PAGE_DOWNLOAD_SOURCES_MD: "download_sources_md",
    PAGE_PEOPLE: "entity_search_people",
    PAGE_PLACES: "entity_search_places",
    PAGE_NATIONS: "entity_search_nations",
    PAGE_TRIBES: "entity_search_tribes",
    PAGE_SYMBOLS: "entity_search_symbols",
    PAGE_TREES: "trees",
    PAGE_FAMILY_TREE: "trees_genealogy_tree",
    PAGE_STUDIED_FROM: "trees_studied_from_tree",
    PAGE_PLACES_VISITED: "trees_places_visited",
    PAGE_DESCENDANTS: "trees_descendants",
}

# Legacy About section URLs remain available and scroll to their sections.
ABOUT_SECTION_IDS = (
    "what-is-eitz-habina",
    "how-is-eitz-habina-different",
    "pipeline",
    "about-feyga-menuha",
    "about-the-author",
)
ABOUT_SECTION_PAGES: dict[str, str] = {f"about_{sid}": sid for sid in ABOUT_SECTION_IDS}
URL_PATHS.update({key: f"about_{sid.replace('-', '_')}" for key, sid in ABOUT_SECTION_PAGES.items()})

# ---- Source search params (list values are comma-separated) ----
PARAM_SOURCE_TEXT = "q"               # free-text similarity query
PARAM_SOURCE_PASSAGE_TYPES = "pt"     # PassageType names
PARAM_SOURCE_TYPES = "st"             # SourceType names
PARAM_SOURCE_ENTITIES = "ent"         # entity select-option keys
PARAM_SOURCE_ENTITY_MATCH = "entity_match"  # "all" for AND; omitted for OR
PARAM_SOURCE_RELS = "rel"             # Rel keys (relationship search)
PARAM_SOURCE_REL_LABEL = "rel_label"  # display label of the relationship search

# ---- Number search params ----
PARAM_NUMBER_TYPE = "type"            # NUMBER_SEARCH_TYPE_NUMBER | NUMBER_SEARCH_TYPE_UNIT
PARAM_NUMBER_VALUE = "value"
NUMBER_SEARCH_TYPE_NUMBER = "number"
NUMBER_SEARCH_TYPE_UNIT = "unit"

# ---- Places Visited search params ----
PARAM_PLACES_VISITED_MODE = "pv_mode"       # "person" | "place"
PARAM_PLACES_VISITED_ID = "pv_id"           # selected entity key
PARAM_PLACES_VISITED_REL_TYPES = "pv_rel"   # RelType values, comma-separated; "none" for no filters
PARAM_PLACES_VISITED_MENTIONED = "pv_mentioned"  # "1" | "0"

# ---- Entity search param (on each entity_search_<type> page) ----
PARAM_ENTITY_ID = "id"

LIST_SEPARATOR = ","


def page_url(page_key: str, params: dict | None = None, base_url: str = BASE_URL) -> str:
    """Absolute URL of a page, with optional query params (lists are comma-joined,
    empty values dropped)."""
    flat = {}
    for k, v in (params or {}).items():
        if isinstance(v, (list, tuple, set)):
            v = LIST_SEPARATOR.join(str(x) for x in v)
        if v not in (None, ""):
            flat[k] = v
    url = base_url.rstrip("/") + "/" + URL_PATHS[page_key]
    return f"{url}?{urlencode(flat)}" if flat else url


def split_list(value: str | None) -> list[str]:
    return [x for x in (value or "").split(LIST_SEPARATOR) if x]
