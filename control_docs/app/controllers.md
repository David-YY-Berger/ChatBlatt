# App controllers and logic

Source of truth: `backend/app/`, `backend/db/`, and `backend/models_dto/`.
The website and MCP share backend logic, but not every entry point is a controller.
The app's default DB factory uses read-only credentials and disables automatic index
creation; injected DB objects allow isolated tests.

## Entity lookup and display

`controllers/entity_search/entity_search_controller.py` provides
`BaseEntitySearchHandler` and the tab-key-to-handler registry. Each concrete handler
supplies its entity type, select options, stored field displays and relationship labels;
some override metadata badges. `get_full_entity(key)` fetches the entity and its
relationships and returns `None` when the entity is missing.

`controllers/entity_populator.py` maps `(RelType, direction)` to transient display fields
for the entity type. It resolves related keys into names and builds `rel_links` and
`rel_keys_by_field` for navigation and source lookups. These display fields are derived
from relationships rather than stored as entity fields. See
[`../data_model/entities_and_relationships.md`](../data_model/entities_and_relationships.md)
and [`../frontend/entity_search.md`](../frontend/entity_search.md).

## Source search

`controllers/source_search_controller.py` is currently a stub: `handle()` does nothing.
Actual source search uses `SourceSearchQuery` and `SourceSearchHandler` directly, including
from `frontend/pages/source_search_logic.py`. The handler filters source metadata first,
optionally reorders the matches using FAISS/BM25 reciprocal rank fusion, then paginates;
`get_full_answer` fetches source content for the selected window. Unranked matches are
retained, but a text search with no ranked matches raises an error. Query fields and
filter semantics are documented in [`../search/source_search.md`](../search/source_search.md).

## Numbers and graphs

- `NumberSearchController` normalizes numeric input, delegates to `NumberSearchLogic`,
  and returns response objects with `success`, `error`, and `result`. Unit lookup is a
  separate method; `list_units()` currently returns an empty list on exception.
- `GenealogyTreeController` and `StudiedFromTreeController` accept a person key, return an
  empty graph for a blank key, clamp depth to 1–2 and delegate to their respective logic
  classes. DTOs carry nodes and edges to the UI. Family traversal uses direct family
  relationships; studied-from traversal uses `studiedFrom`.
- Descendants/ancestors and places-visited behavior lives in `logic/lineage_logic.py` and
  `logic/places_visited_logic.py`; do not assume there is a controller for each page.
  See [`../frontend/trees.md`](../frontend/trees.md) for user-facing behavior.

## Change checklist

Trace request and response types through the caller, controller/logic, and DB mixins;
preserve entity keys and relationship direction. For a shared backend change, also inspect
the MCP tools in [`mcp.md`](mcp.md), UI behavior, and metrics in
[`../frontend/metrics.md`](../frontend/metrics.md). Test with injected or mocked data
where possible; see [`../testing/README.md`](../testing/README.md).
