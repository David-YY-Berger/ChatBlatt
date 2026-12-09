# bs"d - lehagdil torah velahadir
"""Instructions for connecting an AI chat to Eitz Habina."""

import json
import os
import re
from html import escape

import streamlit as st

from translations1 import get_text, is_rtl
from system_common.DeploymentSetup import get_mcp_url

MCP_TOOL_GROUPS = {
    "discover": ("find_entities", "get_entity"),
    "sources": ("search_sources", "get_source_text"),
    "numbers": ("search_number", "list_units", "search_unit"),
    "connections": ("places_visited", "family_tree", "lineage_candidates", "lineage"),
}

SEFARIA_EXAMPLE_SOURCES = {
    "tiberias": (
        "Sukkah.27a-27b",
        "Berakhot.30b",
        "Berakhot.62a",
        "Chullin.48a-48b",
        "Eruvin.29a",
        "Sanhedrin.93a",
        "Eruvin.101b",
        "Shabbat.115a-115b",
        "Berakhot.53a",
        "Moed_Katan.25a-25b",
        "Zevachim.118b",
        "Pesachim.46a",
    ),
    "number_40": (
        "Sotah.2a",
        "Sanhedrin.22a",
        "Bekhorot.21b",
        "Berakhot.32b",
        "Shabbat.89a",
        "Taanit.7b",
        "Makkot.22b",
        "Taanit.29a",
        "Pirkei_Avot.5.21",
    ),
    "almonds": (
        "Shabbat.152a",
        "Yoma.52b",
        "Horayot.12a",
        "Keritot.5b",
        "Yoma.52a",
        "Chullin.25b",
        "Berakhot.39a",
        "Pesachim.42b",
    ),
    "genealogy": (
        "Genesis.21.1-8",
        "Genesis.25.23-26",
        "Genesis.35.16-26",
        "Genesis.46.8-28",
        "Exodus.6.14-25",
        "Exodus.6.23",
        "Numbers.20.23-29",
        "Exodus.6.25",
        "Numbers.25.7-13",
        "I_Chronicles.5.29-36",
        "Ezra.7.1-5",
        "I_Chronicles.5.30",
        "I_Chronicles.5.31",
        "I_Chronicles.5.38",
        "I_Chronicles.5.39",
        "I_Chronicles.5.40",
        "I_Chronicles.5.27-41",
    ),
    "shabbat_disputes": (
        "Shabbat.31b",
        "Zevachim.91b-92a",
        "Shabbat.42a",
        "Shabbat.19b",
        "Shabbat.45b",
        "Shabbat.45a",
        "Shabbat.29a",
        "Shabbat.124b",
        "Beitzah.31b",
        "Shabbat.39b",
        "Shabbat.92b-93a",
        "Shabbat.136a",
        "Eruvin.95a-95b",
        "Shabbat.128a-128b",
        "Keritot.19b-20a",
    ),
    "moab": (
        "Numbers.24.14-25",
        "Isaiah.15.1-16.14",
        "Jeremiah.48.1-47",
        "Ezekiel.25.8-11",
        "Amos.2.1-3",
        "Zephaniah.2.8-11",
    ),
    "king_david": (
        "I_Samuel.18.27",
        "II_Samuel.3.13-14",
        "Sanhedrin.21a",
        "I_Samuel.25.43",
        "II_Samuel.3.2",
        "I_Chronicles.3.1",
        "I_Samuel.25.42",
        "II_Samuel.3.3",
        "I_Chronicles.3.2",
        "II_Samuel.3.4",
        "I_Chronicles.3.3",
        "II_Samuel.3.5",
        "II_Samuel.11.3",
        "II_Samuel.11.27",
        "I_Chronicles.3.5",
        "II_Samuel.5.13",
        "I_Chronicles.3.9",
        "I_Chronicles.14.3",
        "II_Samuel.3.2-5",
        "I_Chronicles.3.1-3",
        "II_Samuel.12.15-24",
        "II_Samuel.12.15-18",
        "II_Samuel.5.14-16",
        "I_Chronicles.3.6-8",
        "I_Chronicles.14.5-7",
        "I_Chronicles.3.6",
        "I_Chronicles.3.8",
        "I_Chronicles.3.7",
        "I_Chronicles.14.6",
        "II_Samuel.13.1",
        "II_Chronicles.11.18",
    ),
}


def _format_sefaria_ref(ref: str) -> str:
    book, section = ref.split(".", 1)
    if re.match(r"\d+\.\d", section):
        section = section.replace(".", ":")
    return f"{book.replace('_', ' ')} {section.replace('-', '–')}"


def _sefaria_links(example: str, lang: str) -> str:
    label = get_text("mcp_ui.view_in_sefaria", lang)
    title = get_text("mcp_ui.sefaria_links_title", lang)
    links = "\n".join(
        f"- {_format_sefaria_ref(ref)} ([{label}](https://www.sefaria.org/{ref}))"
        for ref in SEFARIA_EXAMPLE_SOURCES[example]
    )
    return f"**{title}:**\n\n{links}"


def _render_tool_map(lang: str) -> None:
    t = lambda key: get_text(f"mcp_map.{key}", lang)
    st.subheader(t("title"), anchor="mcp-tool-map")
    st.caption(t("intro"))
    stages = ("question", "chat", "tools", "answer")
    st.markdown(
        '<div class="mcp-flow">' + "".join(
            f'<div class="mcp-flow-step mcp-flow-{stage}">'
            f'<strong>{escape(t(f"flow_{stage}"))}</strong>'
            f'<span>{escape(t(f"flow_{stage}_detail"))}</span></div>'
            for stage in stages
        ) + "</div>",
        unsafe_allow_html=True,
    )
    st.caption(t("scope"))
    for group, tools in MCP_TOOL_GROUPS.items():
        with st.container(key=f"mcp_map_{group}"):
            with st.expander(f"{t(f'group_{group}')} · {len(tools)}"):
                st.markdown(t(f"group_{group}_description"))
                rows = [
                    f"| `{name}` | {t(f'{name}_use')} | {t(f'{name}_input')} | {t(f'{name}_output')} |"
                    for name in tools
                ]
                st.markdown(
                    f"| {t('column_tool')} | {t('column_use')} | {t('column_input')} | {t('column_output')} |\n"
                    "| --- | --- | --- | --- |\n" + "\n".join(rows)
                )
    st.caption(t("notes"))


def render(lang: str) -> None:
    direction = "rtl" if is_rtl(lang) else "ltr"
    alignment = "right" if is_rtl(lang) else "left"
    mobile_labels = [
        json.dumps(get_text(f"mcp_map.column_{field}", lang) + ": ", ensure_ascii=False)
        for field in ("tool", "use", "input", "output")
    ]
    st.markdown(
        f"""
        <style>
        .st-key-mcp_page {{ direction: {direction}; text-align: {alignment}; }}
        .st-key-mcp_page [data-testid="stCodeBlock"] {{ direction: ltr; text-align: left; }}
        .st-key-mcp_page [data-testid="stCode"] {{ direction: ltr; text-align: left; }}
        .st-key-mcp_page [class*="st-key-mcp_example_answer_"] {{ direction: ltr; text-align: left; }}
        .st-key-mcp_page .mcp-flow {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .5rem; }}
        .st-key-mcp_page .mcp-flow-step {{ border-radius: .65rem; padding: .65rem .8rem; color: #17243b; }}
        .st-key-mcp_page .mcp-flow-step strong, .st-key-mcp_page .mcp-flow-step span {{ display: block; color: #17243b; }}
        .st-key-mcp_page .mcp-flow-step strong {{ color: #17243b !important; }}
        .st-key-mcp_page .mcp-flow-step span {{ font-size: .82rem; line-height: 1.3; margin-top: .2rem; }}
        .st-key-mcp_page .mcp-flow-question {{ background: #e4e6ff; }}
        .st-key-mcp_page .mcp-flow-chat {{ background: #d7edff; }}
        .st-key-mcp_page .mcp-flow-tools {{ background: #d2f3e7; }}
        .st-key-mcp_page .mcp-flow-answer {{ background: #fff0cf; }}
        .st-key-mcp_page [class*="st-key-mcp_map_"] table code {{ direction: ltr; unicode-bidi: isolate; white-space: nowrap; }}
        .st-key-mcp_page [class*="st-key-mcp_map_"] [data-testid="stExpander"] {{ border-radius: .65rem; }}
        .st-key-mcp_page .st-key-mcp_map_discover [data-testid="stExpander"] {{ border-inline-start: 3px solid #9a8cf3; }}
        .st-key-mcp_page .st-key-mcp_map_sources [data-testid="stExpander"] {{ border-inline-start: 3px solid #64b6ed; }}
        .st-key-mcp_page .st-key-mcp_map_numbers [data-testid="stExpander"] {{ border-inline-start: 3px solid #55c99e; }}
        .st-key-mcp_page .st-key-mcp_map_connections [data-testid="stExpander"] {{ border-inline-start: 3px solid #e8b65c; }}
        @media (max-width: 600px) {{
            .st-key-mcp_page [class*="st-key-mcp_map_"] table,
            .st-key-mcp_page [class*="st-key-mcp_map_"] tbody,
            .st-key-mcp_page [class*="st-key-mcp_map_"] tr,
            .st-key-mcp_page [class*="st-key-mcp_map_"] td {{ display: block; width: 100%; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] thead {{ display: none; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] tr {{ margin-bottom: .7rem; border: 1px solid #536274; border-radius: .5rem; overflow: hidden; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] td {{ border: 0; padding: .3rem .6rem; overflow-wrap: anywhere; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] details[open] td::before {{ font-weight: 600; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] details[open] td:nth-child(1)::before {{ content: {mobile_labels[0]}; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] details[open] td:nth-child(2)::before {{ content: {mobile_labels[1]}; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] details[open] td:nth-child(3)::before {{ content: {mobile_labels[2]}; }}
            .st-key-mcp_page [class*="st-key-mcp_map_"] details[open] td:nth-child(4)::before {{ content: {mobile_labels[3]}; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key="mcp_page"):
        title = get_text("page_titles.mcp", lang)
        st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
        if os.environ.get("MCP_ENABLED") == "false":
            st.warning(get_text("mcp_ui.disabled", lang))
            return
        st.markdown(
            f"**{get_text('mcp_ui.toc_title', lang)}:** "
            f"[{get_text('mcp_ui.what_is_mcp_title', lang)}](#what-is-mcp) · "
            f"[{get_text('mcp_map.title', lang)}](#mcp-tool-map) · "
            f"[{get_text('mcp_ui.examples_section_title', lang)}](#real-examples) · "
            f"[{get_text('mcp_ui.setup_title', lang)}](#set-up-your-own-free-mcp)"
        )
        st.subheader(get_text("mcp_ui.what_is_mcp_title", lang), anchor="what-is-mcp")
        st.markdown(get_text("mcp_ui.introduction", lang))
        st.markdown(get_text("mcp_ui.capabilities", lang))
        _render_tool_map(lang)
        st.subheader(get_text("mcp_ui.examples_section_title", lang), anchor="real-examples")
        st.caption(get_text("mcp_ui.examples_title", lang))
        st.caption(get_text("mcp_ui.examples_note", lang))
        for example in (
            "tiberias",
            "number_40",
            "almonds",
            "genealogy",
            "shabbat_disputes",
            "moab",
            "king_david",
        ):
            with st.expander(get_text(f"mcp_ui.example_{example}_prompt", lang)):
                result = get_text(f"mcp_ui.example_{example}_result", lang)
                with st.container(key=f"mcp_example_answer_{example}"):
                    st.markdown(result)
                st.markdown(_sefaria_links(example, lang))
        st.caption(get_text("mcp_ui.availability", lang))
        st.caption(get_text("mcp_ui.privacy", lang))
        st.subheader(get_text("mcp_ui.setup_title", lang), anchor="set-up-your-own-free-mcp")
        st.markdown(get_text("mcp_ui.step_one", lang))
        st.markdown(get_text("mcp_ui.step_two", lang))
        st.code(get_mcp_url(), language=None)
        st.markdown(get_text("mcp_ui.step_three", lang))
        st.markdown(get_text("mcp_ui.step_four", lang))
