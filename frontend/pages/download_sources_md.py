# bs"d - lehagdil torah velahadir
"""/download_sources_md: hidden, standalone page that builds a Mishnah Markdown file for download.

Not linked from any menu. No site header, metrics, Redis or database access; it only calls Sefaria
through backend_pipeline's export_mishnah_chapters_md.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from backend_pipeline.data_pipeline.populator_scripts import export_mishnah_chapters_md as exporter

DEFAULT_PROMPT = exporter.PROMPT

SEDARIM: dict[str, list[str]] = {
    "Zeraim": ["Berakhot", "Peah", "Demai", "Kilayim", "Sheviit", "Terumot", "Maasrot", "Maaser Sheni",
               "Challah", "Orlah", "Bikkurim"],
    "Moed": ["Shabbat", "Eruvin", "Pesachim", "Shekalim", "Yoma", "Sukkah", "Beitzah", "Rosh Hashanah",
             "Taanit", "Megillah", "Moed Katan", "Chagigah"],
    "Nashim": ["Yevamot", "Ketubot", "Nedarim", "Nazir", "Sotah", "Gittin", "Kiddushin"],
    "Nezikin": ["Bava Kamma", "Bava Metzia", "Bava Batra", "Sanhedrin", "Makkot", "Shevuot", "Eduyot",
                "Avodah Zarah", "Pirkei Avot", "Horayot"],
    "Kodashim": ["Zevachim", "Menachot", "Chullin", "Bekhorot", "Arakhin", "Temurah", "Keritot", "Meilah",
                 "Tamid", "Middot", "Kinnim"],
    "Tahorot": ["Kelim", "Oholot", "Negaim", "Parah", "Tahorot", "Mikvaot", "Niddah", "Makhshirin",
                "Zavim", "Tevul Yom", "Yadayim", "Oktzin"],
}
SCOPE_WHOLE, SCOPE_ONE, SCOPE_RANGE = "Whole tractate", "Single chapter", "Chapter range"

CSS = """
<style>
#MainMenu, header, footer, [data-testid="stToolbar"], [data-testid="stSidebar"] {display: none !important;}
.stApp {background: radial-gradient(1200px 600px at 10% -10%, #26304f 0%, #12141c 55%) fixed;}
.block-container {max-width: 760px; padding: 2.2rem 1rem 3rem;}
.dl-hero {text-align: center; margin-bottom: 1.4rem;}
.dl-hero h1 {font-size: clamp(1.6rem, 6vw, 2.4rem); margin: 0; letter-spacing: .3px;
  background: linear-gradient(90deg, #f6d98a, #e9a15a); -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;}
.dl-hero p {color: #9aa3b8; margin: .4rem 0 0; font-size: .98rem;}
.dl-summary {border: 1px solid #3a4468; background: rgba(255,255,255,.04); border-radius: 14px;
  padding: .8rem 1rem; margin: .4rem 0 1rem; color: #d7dcea; text-align: center;}
.dl-summary b {color: #f6d98a;}
div[data-testid="stDownloadButton"] button, div.stButton > button[kind="primary"] {
  width: 100%; border-radius: 12px; font-weight: 600; padding: .7rem 1rem;}
@media (max-width: 640px) {.block-container {padding: 1.2rem .7rem 2rem;} .dl-hero p {font-size: .9rem;}}
</style>
"""


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def _chapter_count(tractate: str) -> int:
    return exporter.chapter_count(tractate)


def _scope_selection(count: int) -> tuple[object, str]:
    scope = st.radio("What to include", [SCOPE_WHOLE, SCOPE_ONE, SCOPE_RANGE], horizontal=True)
    if scope == SCOPE_WHOLE:
        return "all", f"all {count} chapters"
    if scope == SCOPE_ONE:
        chapter = st.number_input("Chapter", min_value=1, max_value=count, value=1, step=1)
        return int(chapter), f"chapter {int(chapter)}"
    first, last = st.slider("Chapters", 1, count, (1, min(count, 3)))
    return (first, last), (f"chapter {first}" if first == last else f"chapters {first}\u2013{last}")


def render(_lang: str) -> None:
    st.html(CSS)
    st.html('<div class="dl-hero"><h1>Mishnah Sources Export</h1>'
            "<p>Hebrew Mishnah, English translation and Kehati commentary, as one Markdown file.</p></div>")

    seder = st.selectbox("Seder", list(SEDARIM))
    tractate = st.selectbox("Tractate", SEDARIM[seder])
    try:
        count = _chapter_count(tractate)
    except Exception as exc:
        st.error(f"Could not load chapter info from Sefaria: {exc}")
        return

    chapters_arg, scope_text = _scope_selection(count)
    col_en, col_keh = st.columns(2)
    include_english = col_en.toggle("English translation", value=True)
    include_kehati = col_keh.toggle("Kehati commentary", value=True)
    prompt = st.text_area("Prompt (appears at the top of the file)", value=DEFAULT_PROMPT, height=140)

    st.html(f'<div class="dl-summary">Mishnah <b>{escape(tractate)}</b> \u00b7 {escape(scope_text)}</div>')

    key = (tractate, str(chapters_arg), prompt, include_english, include_kehati)
    if st.button("Build file", type="primary", use_container_width=True):
        bar = st.progress(0.0, text="Fetching from Sefaria\u2026")
        try:
            markdown, chapters = exporter.build_markdown(
                tractate, chapters_arg, prompt,
                progress=lambda done, total: bar.progress(done / total, text=f"Chapter {done} of {total}"),
                include_english=include_english, include_kehati=include_kehati)
        except Exception as exc:
            bar.empty()
            st.error(f"Export failed: {exc}")
            return
        bar.empty()
        st.session_state["dl_md"] = {
            "key": key, "markdown": markdown,
            "name": exporter.output_filename(tractate, chapters_arg, chapters)}

    result = st.session_state.get("dl_md")
    if result and result["key"] == key:
        st.success(f"Ready: {result['name']} ({len(result['markdown']) // 1024} KB)")
        st.download_button("\u2b07 Download .md", result["markdown"], file_name=result["name"],
                           mime="text/markdown", type="primary", use_container_width=True)
        with st.expander("Preview"):
            st.code(result["markdown"][:4000], language="markdown")
    elif result:
        st.caption("Settings changed \u2013 press Build file again.")
