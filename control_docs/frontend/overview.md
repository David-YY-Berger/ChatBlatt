# Frontend — UI overview

Source of truth: `frontend/` (Streamlit app). For page-specific controls, results,
and data flows, use the feature guides below.

## Feature guides

- [Number search](number_search.md)
- [Source search](source_search.md)
- [Trees](trees.md)
- [Entity search](entity_search.md)
- [URLs, navigation and shareable searches](urls.md)
- [Metrics and analytics opt-out](metrics.md)

## Shared layout and navigation

- `streamlit_app.py` is the deployment entrypoint. `frontend/app.py` initializes
  the language, renders the header and language
  selector, registers the pages, and runs the page selected by `st.navigation`.
  A localized banner identifies admin mode and the Streamlit testing site; both
  banners appear when applicable.
  The header (`components/header.py`) links the title and icon to Home and the
  Sefaria banner to the external site. A localized copyright notice appears in
  the shared footer after the selected page.
- On desktop, the main navigation orders Home, About, Number Search, Source
  Search and MCP (connection instructions and an in-chat screenshot). About is
  a direct link to the About page, which retains its table of contents. Entity
  Search and Trees have dropdowns. On screens up to 768px, the app displays
  the grouped mobile Menu popover instead. Selecting a mobile menu item closes
  the popover and switches to any page, including the Entity Search and Trees
  landing pages and the currently selected page. The mobile controls are buttons
  rather than links, and the menu's popover key changes on selection so
  Streamlit remounts it closed. Page groups, destinations and query parameters
  are in [URLs, navigation and shareable searches](urls.md).
- `frontend/pages/home.py` presents clickable cards for Number Search, Source
  Search, Entity Search and Trees.   The Trees card summarizes Family Tree, Places Visited, Descendants and Studied
  From and opens the Trees landing page.
  Each keyed card contains an invisible stretched button (`styles.css`) that
  calls `navigation.go(page_key)`. The About page provides a project overview,
  gives the data pipeline its own section, describes project limitations, and
  shares the dedication and author information in English and Hebrew.
- Entity Search has a landing page with visible entity-type cards and separate
  People, Places, Nations and Tribes pages. Symbols remains implemented but is
  hidden from Entity Search navigation and controls. The visible detail pages also
  have a type-picker button row. Trees has a landing page with illustrated,
  descriptive cards for Family Tree, Places Visited, Descendants and Studied From,
  each linking to its existing detail URL.
- `frontend/components/` contains the shared header, layout, filters, person
  selector, graph rendering and source popup. `frontend/assets/styles.css`
  supplies base and responsive styling; `layout.apply_layout` adds theme and
  language-direction styling.
- When Streamlit reports that a script is running (including page navigation),
  a localized loading overlay covers the page and blocks pointer interaction.
  Browsers supporting CSS `interactivity: inert` also prevent keyboard interaction
  with the main content until the run finishes. Streamlit's Stop button remains
  available.
- Entity Search and the Family Tree and Studied From person selectors use
  Streamlit fragments and refresh results on **Go**; Source Search runs on
  **Find Sources**. Their metadata filters immediately narrow the corresponding
  entity dropdown. Descendants updates its dependent selector and result as
  soon as a person is selected.
- `frontend/translations1/` contains YAML translations (`en.yml`, `he.yml`) and
  helpers. Use `get_text("path.to.key", lang)`, which falls back to English.
  Page titles use `page_titles.*`; menu labels use `nav.*`, `entity_tabs.*`,
  and `tree_tabs.*`. Update both languages when adding UI text.

## Implementation boundaries

- `system_common/Constants.py` defines page keys and `system_common/UrlPaths.py`
  maps them to URL paths and query parameters. `app._build_navigation` registers
  all routes, including hidden ones, while its menu groups decide what is visible.
  `navigation.go` switches to a registered page, replacing query parameters
  while preserving shared language/admin parameters. See [URLs](urls.md) before
  changing a route or a shareable search.
- Pages render controls and retain state across Streamlit reruns; fragments such as
  the entity selector limit reruns. `pages/source_search_logic.py` translates
  widget state to `SourceSearchQuery`, restores supported URL parameters, and
  calls `SourceSearchHandler`. Source Search syncs the URL for an executed search,
  not every intermediate widget change.
- Entity Search gets type-specific handlers from the backend registry; the
  selected database key, not its localized label, identifies the entity.
  Shared components render filters, graph data and source popups. Follow the
  [entity search](entity_search.md) and [trees](trees.md) guides for their contracts.
- `metrics.py` queues browser events, with the browser component delivering GA4
  events. A UI or URL change may affect analytics and privacy; check
  [metrics](metrics.md) and [MCP](../app/mcp.md), and test both languages and
  navigation. Mocked and Streamlit AppTest coverage is mapped in
  [testing](../testing/README.md).

## Icons

Put source images in `frontend/icons/orig_icons/`, then run `python frontend/scripts/optimize_icons.py`
(needs Pillow). It writes compressed copies to `frontend/icons/optimized/` (skips up-to-date ones,
removes orphans). The app must only load images from `optimized/` (e.g. the top banner in `app.py`).

## Behavior notes

- **RTL**: selecting Hebrew reorients the page right-to-left and reverses tab order;
  shared Streamlit element and list alignment follows the content direction, while
  virtualized dropdown options read right-to-left without changing list scrolling.
  Explicitly centered or left-to-right content retains its own alignment, including
  English MCP example answers within Hebrew pages.
  Switching back to English reorients left-to-right.
- Source filters, entity metadata, graph names, number results, and source HTML/PDF
  use the selected language. Where Hebrew names, units, contexts, or summaries
  are unavailable in the data, the available English value is displayed instead.
  Search selections retain their underlying identifiers when the language changes.
- **Theme**: respects system `prefers-color-scheme` (dark = deep blues, light = clean
  whites/soft grays).

## Run locally

```bash
cd <repo-root>
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Backend data the frontend reads/searches comes from `backend/app/controllers/`
(`app/controllers.md`) and the search indexes (`search/faiss_bm25.md`).

## Deployment

Use `streamlit_app.py` as the Streamlit Community Cloud **Main file path**.
The Docker image uses the same entrypoint for Railway. Do not start
`frontend/app.py` directly: Streamlit can discover `frontend/pages/` as legacy
standalone pages and run them without the shared app initialization.

Set `DEPLOYMENT_SETUP` separately on each deployment; its public URL is derived from it,
including the scheme, for example `https://eitz-habina.streamlit.app/` on
Community Cloud and `https://eitz-habina-prod.up.railway.app/` on Railway.
This controls generated links and the analytics origin; see [metrics](metrics.md).
The repository, branch, and new entrypoint must be deployed on both hosts.
The Railway Docker deployment also serves the read-only MCP endpoint on the
same domain; see [MCP deployment and access](../app/mcp.md) for its required
database account and verification steps. Streamlit Community Cloud continues
to use the standalone Streamlit entrypoint.

## requirements.txt is the deployment manifest

`requirements.txt` (repo root) is what Streamlit Community Cloud installs — it must only
list packages actually imported by `frontend/`, `backend/`, or the Railway MCP server, and it must pip-resolve cleanly
(no conflicting pins). `backend/models_db` and `backend/models_dto` use `pydantic`, so it
stays in this file; `pydantic-ai` (and the rest of the LLM pipeline stack) is only imported
by `backend_pipeline/` (local data-population scripts), so it does **not** belong here.

`requirements_ignore_old.txt` is a full `pip freeze` record of the local dev environment
(pipeline + app deps together) — kept for reference, never installed by the deployed app.
When bumping a shared pin (e.g. `pydantic`) in `requirements.txt`, re-check it against what
that file shows worked locally (e.g. the `typing_extensions` floor pydantic now requires).
