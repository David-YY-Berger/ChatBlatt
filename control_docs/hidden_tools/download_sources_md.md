# Hidden tool: Mishnah sources export (`/download_sources_md`)

This is an internal, unlisted utility. It is **not** part of the product and is documented
here, apart from the app and pipeline docs, on purpose.

## What it does
Builds one Markdown file for a Mishnah tractate: for every Mishnah, the Hebrew text, the
English translation and the Hebrew Kehati commentary, each under a clearly labelled heading
(`### Mishnah Berakhot 2:1`). The file starts with an editable prompt (default `foo`,
defined as `PROMPT` in the script), followed by `---`, and ends with a Sefaria sources line.

## Access
Only by typing the URL `<base-url>/download_sources_md`. There is no menu entry, link or
sitemap. The page is rendered standalone, like `/system_monitor`: no header, menus, footer,
language selector, metrics, Redis or MongoDB. It only calls the public Sefaria API.

## Options
* Seder and tractate (all 63).
* Scope: whole tractate, single chapter, or chapter range.
* Toggles for English translation and Kehati commentary.
* Editable prompt text.
* Output name: `Mishnah_<Tractate>_<all|chN|chN-M>.md`.

## Code
* Logic and CLI: `backend_pipeline/data_pipeline/populator_scripts/export_mishnah_chapters_md.py`
  (edit the `SETTINGS` block and run it as a module to write to `mishnah_md_output/`).
  Standalone: it does not use the populator/DB code or `SefariaVersionedSections`.
* UI: `frontend/pages/download_sources_md.py`; routed in `frontend/app.py` (skips the
  site chrome); path registered in `system_common/UrlPaths.py` (`PAGE_DOWNLOAD_SOURCES_MD`).

## Sources and caveats
* Hebrew: `Mishnah, ed. Romm, Vilna 1913`. English: Sefaria's default English version
  (the Community Translation is incomplete; see `pipeline/plan.md`). Kehati:
  `Kehati Commentary; Jerusalem, 2016` (Sefaria marks it Copyright; personal use).
* Missing text is written as `_(not available)_`, never filled silently.
* A whole tractate makes ~2 API calls per chapter and can take a minute.
