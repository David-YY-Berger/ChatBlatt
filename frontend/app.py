# bs"d - lehagdil torah velahadir

from __future__ import annotations

from html import escape
import sys
from pathlib import Path

# Add frontend directory to path for imports
FRONTEND_DIR = Path(__file__).resolve().parent
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

# Add project root to path so 'backend' package is importable
PROJECT_ROOT = FRONTEND_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

import navigation
import metrics
from components.header import render_header
from components.layout import apply_layout, language_selector
from translations1 import get_text, is_rtl
from pages import about, download_sources_md, entity_search, home, mcp_setup, number_search, source_search, system_monitor, trees
from pages.about_content import SECTIONS
from system_common.Constants import (
    DEFAULT_LANG,
    PAGE_HOME, PAGE_ABOUT, PAGE_MCP, PAGE_NUMBER_SEARCH, PAGE_SOURCE_SEARCH,
    PAGE_ENTITY_SEARCH, PAGE_SYSTEM_MONITOR, PAGE_DOWNLOAD_SOURCES_MD, PAGE_TREES,
    PAGE_PEOPLE, PAGE_PLACES, PAGE_NATIONS, PAGE_TRIBES, PAGE_SYMBOLS,
    PAGE_FAMILY_TREE, PAGE_STUDIED_FROM, PAGE_PLACES_VISITED, PAGE_DESCENDANTS,
)
from system_common.UrlPaths import ABOUT_SECTION_PAGES, PARAM_ADMIN, PARAM_LANG, URL_PATHS

import logging

logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

ENTITY_PAGES = (PAGE_PEOPLE, PAGE_PLACES, PAGE_NATIONS, PAGE_TRIBES, PAGE_SYMBOLS)
ENTITY_NAV_PAGES = tuple(page for page in ENTITY_PAGES if page != PAGE_SYMBOLS)
TREE_PAGES = (PAGE_FAMILY_TREE, PAGE_PLACES_VISITED, PAGE_DESCENDANTS, PAGE_STUDIED_FROM)


def _init_state() -> None:
    if "lang" not in st.session_state:
        from translations1 import available_languages

        requested = st.query_params.get(PARAM_LANG)
        st.session_state["lang"] = requested if requested in available_languages() else DEFAULT_LANG


def _sync_lang_param(lang: str) -> None:
    if st.query_params.get(PARAM_LANG) != lang:
        st.query_params[PARAM_LANG] = lang


def _renderer(page_key: str):
    """The function that renders `page_key`, called with the current language."""
    if page_key == PAGE_SYSTEM_MONITOR:
        return system_monitor.render
    if page_key == PAGE_DOWNLOAD_SOURCES_MD:
        return download_sources_md.render
    if page_key == PAGE_HOME:
        return home.render
    if page_key == PAGE_ABOUT:
        return about.render
    if page_key in ABOUT_SECTION_PAGES:
        return lambda lang: about.render(lang, section_id=ABOUT_SECTION_PAGES[page_key])
    if page_key == PAGE_MCP:
        return mcp_setup.render
    if page_key == PAGE_NUMBER_SEARCH:
        return number_search.render
    if page_key == PAGE_SOURCE_SEARCH:
        return source_search.render
    if page_key == PAGE_ENTITY_SEARCH:
        return entity_search.render
    if page_key in ENTITY_PAGES:
        return lambda lang: entity_search.render(lang, selected=page_key)
    if page_key == PAGE_TREES:
        return trees.render
    return lambda lang: trees.render(lang, selected=page_key)


def _page_title(page_key: str, lang: str) -> str:
    if page_key == PAGE_SYSTEM_MONITOR:
        return "System Monitor"
    if page_key == PAGE_DOWNLOAD_SOURCES_MD:
        return "Mishnah Sources Export"
    if page_key in ABOUT_SECTION_PAGES:
        language = "he" if is_rtl(lang) else "en"
        section_id = ABOUT_SECTION_PAGES[page_key]
        return next(title for sid, title, _ in SECTIONS[language] if sid == section_id)
    if page_key in ENTITY_PAGES:
        return get_text(f"entity_tabs.{page_key}", lang)
    if page_key in TREE_PAGES:
        return get_text(f"tree_tabs.{page_key}", lang)
    return get_text(f"nav.{page_key}", lang)


def _make_page(page_key: str, lang: str) -> st.Page:
    render = _renderer(page_key)

    def _run() -> None:
        render(st.session_state["lang"])

    _run.__name__ = f"page_{page_key}"
    return st.Page(
        _run,
        title=_page_title(page_key, lang),
        url_path=URL_PATHS[page_key],
        default=page_key == PAGE_HOME,
    )


def _navigate(lang: str):
    """Every page has its own URL (see system_common/UrlPaths.py). Returns (current page, menu groups)."""
    pages = {key: _make_page(key, lang) for key in URL_PATHS}
    navigation.register_pages(pages)
    menu_groups = _navigation_menu_groups(pages, lang)
    return st.navigation(list(pages.values()), position="hidden"), menu_groups


def _render_menus(menu_groups: list[tuple[str, list]], lang: str) -> None:
    _render_desktop_menu(menu_groups)
    _render_mobile_menu(menu_groups, lang)


def _navigation_menu_groups(pages: dict, lang: str) -> list[tuple[str, list]]:
    return [
        ("", [pages[PAGE_HOME]]),
        ("", [pages[PAGE_ABOUT]]),
        ("", [pages[PAGE_NUMBER_SEARCH]]),
        ("", [pages[PAGE_SOURCE_SEARCH]]),
        ("", [pages[PAGE_MCP]]),
        (
            get_text("nav.entity_search", lang),
            [pages[PAGE_ENTITY_SEARCH]] + [pages[k] for k in ENTITY_NAV_PAGES],
        ),
        (
            get_text("nav.trees", lang),
            [pages[PAGE_TREES]] + [pages[k] for k in TREE_PAGES],
        ),
    ]


def _render_desktop_menu(menu_groups: list[tuple[str, list]]) -> None:
    with st.container(key="desktop_nav"):
        columns = st.columns([0.7, 1, 1.4, 1.2, 0.6, 1.2, 0.7])
        for column, (title, group_pages) in zip(columns, menu_groups):
            with column:
                if title:
                    with st.popover(title, use_container_width=True):
                        for p in group_pages:
                            st.page_link(p, label=p.title, use_container_width=True)
                else:
                    p = group_pages[0]
                    st.page_link(p, label=p.title, use_container_width=True)


def _render_mobile_menu(menu_groups: list[tuple[str, list]], lang: str) -> None:
    """Streamlit drops the top nav on narrow screens; this menu is shown only there (see styles.css)."""
    with st.container(key="mobile_nav"):
        with st.popover(
            "\u2630 " + get_text("ui.menu", lang),
            use_container_width=True,
            key=f"mobile_menu_{st.session_state.get('mobile_menu_generation', 0)}",
        ):
            for title, group_pages in menu_groups:
                if title:
                    st.caption(title)
                for p in group_pages:
                    if st.button(
                        p.title,
                        key=f"mobile_page_{p.url_path}",
                        type="tertiary",
                        use_container_width=True,
                        on_click=_close_mobile_menu,
                    ):
                        params = metrics.shared_params()
                        if params:
                            st.switch_page(p, query_params=params)
                        else:
                            st.switch_page(p)


def _close_mobile_menu() -> None:
    # A new popover key remounts it closed, including when selecting the current page.
    st.session_state["mobile_menu_generation"] = st.session_state.get("mobile_menu_generation", 0) + 1


def _render_footer(lang: str) -> None:
    copyright = escape(get_text("app.copyright", lang))
    st.markdown(
        f'<footer class="app-footer" dir="auto">{copyright}</footer>',
        unsafe_allow_html=True,
    )


MAIN_IMAGE = FRONTEND_DIR / "icons" / "optimized" / "eitz_habina_main_image.jpg"


def main() -> None:
    st.set_page_config(
        page_title="Eitz Habinah | \u05e2\u05e5 \u05d4\u05d1\u05d9\u05e0\u05d4",
        page_icon=MAIN_IMAGE,
        layout="wide",
    )

    _init_state()
    lang = st.session_state["lang"]
    page, menu_groups = _navigate(lang)
    if page.url_path in (URL_PATHS[PAGE_SYSTEM_MONITOR], URL_PATHS[PAGE_DOWNLOAD_SOURCES_MD]):
        # Standalone hidden pages: no site header, menus, footer or analytics.
        page.run()
        return

    metrics.init_admin()
    apply_layout(st.session_state["lang"])

    # Header row: language selector on far side
    header_cols = st.columns([4, 1])
    with header_cols[1]:
        selected_lang = language_selector(st.session_state["lang"])
        if selected_lang != st.session_state["lang"]:
            st.session_state["lang"] = selected_lang
            st.rerun()
    lang = st.session_state["lang"]
    _sync_lang_param(lang)

    with header_cols[0]:
        render_header(lang, MAIN_IMAGE)

    if metrics.admin_params().get(PARAM_ADMIN) == "true":
        st.warning(get_text("ui.admin_banner", lang))
    if metrics.is_testing_environment():
        st.warning(get_text("ui.testing_banner", lang))

    _render_menus(menu_groups, lang)
    metrics.record_page_view(page.url_path, lang)
    metrics.render(lang)
    if page.url_path not in {URL_PATHS[key] for key in ENTITY_PAGES}:
        st.session_state.pop("_metrics_entity_url", None)
    if page.url_path != URL_PATHS[PAGE_DESCENDANTS]:
        st.session_state.pop("_metrics_lineage_url", None)
    if page.url_path != URL_PATHS[PAGE_STUDIED_FROM]:
        st.session_state.pop("studied_from_warning_shown", None)
    if page.url_path != URL_PATHS[PAGE_SYMBOLS]:
        st.session_state.pop(entity_search.SYMBOLS_WARNING_SHOWN_KEY, None)
    page.run()
    _render_footer(lang)
    if metrics.has_pending_events():
        st.rerun()


if __name__ == "__main__":
    main()