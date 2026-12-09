"""Export Mishnah chapters (Hebrew + Kehati commentary + English) to a labelled Markdown file.

Standalone: talks only to the public Sefaria API, never touches MongoDB.
Edit the SETTINGS block below, then run:
    python -m backend_pipeline.data_pipeline.populator_scripts.export_mishnah_chapters_md
"""

import html
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

# ----------------------------- SETTINGS -----------------------------
TRACTATE = "Berakhot"      # Sefaria name without the "Mishnah " prefix, e.g. "Pirkei Avot", "Bava Metzia"
CHAPTERS = "all"           # "all" | 3 (one chapter) | (2, 5) (inclusive range) | "2-5"
OUTPUT_DIR = Path(__file__).resolve().parent / "mishnah_md_output"

HEBREW_VERSION = "Mishnah, ed. Romm, Vilna 1913"
# "english" = Sefaria's default English translation; or give an exact versionTitle.
ENGLISH_VERSION = "english"
KEHATI_VERSION = "Kehati Commentary; Jerusalem, 2016"

PROMPT = "foo"
# --------------------------------------------------------------------

API = "https://www.sefaria.org/api/"


def _get(session, url, params=None):
    for attempt in range(4):
        try:
            response = session.get(url, params=params, timeout=30)
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict) and data.get("error"):
                raise ValueError(f"Sefaria error for {url}: {data['error']}")
            return data
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Sefaria retries exhausted for {url}")


def _clean(text):
    """Strip HTML tags/entities from Sefaria text."""
    text = re.sub(r"<br\s*/?>", "\n", text or "")
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _flatten(item):
    if isinstance(item, str):
        return [item]
    if isinstance(item, list):
        return [s for sub in item for s in _flatten(sub)]
    return []


def _text_for(data, language):
    versions = [v for v in data.get("versions", []) if v.get("actualLanguage") == language]
    if not versions:
        return [], None
    return versions[0].get("text") or [], versions[0].get("versionTitle")


def chapter_count(tractate, session=None):
    shape = _get(session or requests.Session(),
                 API + "shape/" + quote(f"Mishnah {tractate}".replace(" ", "_"), safe="_"))
    return len(shape[0]["chapters"])


def _fetch_chapter(session, tractate, chapter, include_english=True, include_kehati=True):
    ref = f"Mishnah {tractate} {chapter}"
    params = [("version", f"hebrew|{HEBREW_VERSION}")]
    if include_english:
        params.append(("version", ENGLISH_VERSION if ENGLISH_VERSION == "english" else f"english|{ENGLISH_VERSION}"))
    data = _get(session, API + "v3/texts/" + quote(ref.replace(" ", "_"), safe="_"),
                params + [("fill_in_missing_segments", "0")])
    hebrew, he_title = _text_for(data, "he")
    english, en_title = _text_for(data, "en")

    kehati = []
    kehati_ref = f"Kehati on Mishnah {tractate} {chapter}"
    try:
        if include_kehati:
            kehati_data = _get(session, API + "v3/texts/" + quote(kehati_ref.replace(" ", "_"), safe="_"),
                               [("version", f"hebrew|{KEHATI_VERSION}")])
            kehati, _ = _text_for(kehati_data, "he")
    except (ValueError, requests.HTTPError):
        kehati = []
    return hebrew, english, kehati, he_title, en_title


def _resolve_chapters(session, tractate, chapters):
    count = chapter_count(tractate, session)
    if chapters == "all":
        return list(range(1, count + 1))
    if isinstance(chapters, int):
        first = last = chapters
    elif isinstance(chapters, (tuple, list)) and len(chapters) == 2:
        first, last = chapters
    elif isinstance(chapters, str) and re.fullmatch(r"\d+-\d+", chapters):
        first, last = map(int, chapters.split("-"))
    else:
        raise ValueError(f"Invalid CHAPTERS setting: {chapters!r}")
    if not 1 <= first <= last <= count:
        raise ValueError(f"Chapters {first}-{last} out of range; Mishnah {tractate} has {count} chapters")
    return list(range(first, last + 1))


def _item(lst, index):
    return lst[index] if index < len(lst) else None


def output_filename(tractate, chapters_arg, chapters):
    suffix = "all" if chapters_arg == "all" else f"ch{chapters[0]}" if len(chapters) == 1 else f"ch{chapters[0]}-{chapters[-1]}"
    return f"Mishnah_{tractate.replace(' ', '_')}_{suffix}.md"


def build_markdown(tractate=TRACTATE, chapters_arg=CHAPTERS, prompt=PROMPT, progress=None,
                   include_english=True, include_kehati=True):
    """Returns (markdown, chapter numbers). `progress(done, total)` is called after each chapter."""
    session = requests.Session()
    chapters = _resolve_chapters(session, tractate, chapters_arg)
    lines = [prompt, "", "---", "", f"# Mishnah {tractate}", ""]
    versions = {}
    for done, chapter in enumerate(chapters, 1):
        hebrew, english, kehati, he_title, en_title = _fetch_chapter(
            session, tractate, chapter, include_english, include_kehati)
        versions.update({"Hebrew": he_title, "English": en_title})
        lines += [f"## Mishnah {tractate} - Chapter {chapter}", ""]
        for i in range(max(len(hebrew), len(english), len(kehati))):
            ref = f"Mishnah {tractate} {chapter}:{i + 1}"
            heb, eng, keh = _item(hebrew, i), _item(english, i), _item(kehati, i)
            lines += [f"### {ref}", "", "**Hebrew (Mishnah):**", "",
                      _clean(heb) if heb else "_(not available)_", ""]
            if include_english:
                lines += ["**English (translation):**", "",
                          _clean(eng) if eng else "_(not available)_", ""]
            if include_kehati:
                parts = [p for p in (_clean(s) for s in _flatten(keh)) if p]
                lines += ["**Hebrew Kehati commentary:**", "",
                          "\n\n".join(parts) if parts else "_(not available)_", ""]
        if progress:
            progress(done, len(chapters))
        time.sleep(0.3)
    sources = dict(versions)
    if not include_english:
        sources.pop("English", None)
    if include_kehati:
        sources["Kehati"] = KEHATI_VERSION
    lines += ["---", "", "Sources (Sefaria): " + "; ".join(f"{k}: {v}" for k, v in sources.items() if v), ""]
    return "\n".join(lines), chapters


def main():
    markdown, chapters = build_markdown()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / output_filename(TRACTATE, CHAPTERS, chapters)
    path.write_text(markdown, encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
