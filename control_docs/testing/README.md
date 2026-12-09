# Testing map and safety

Run the reviewed, isolated suites from the repository root with
`python run_tests.py`. It runs the frontend and backend-pipeline `unittest` suites,
the merge-candidate suite, and the browser metrics JavaScript tests. The GitHub Actions
workflow runs the same allowlist on pushes and pull requests. The runner forces the
testing deployment, read-only mode, and no GA secret, and removes environment variables
prefixed with `DB_` or `TEST_DB_`. Tests that start servers use loopback only; they do
not connect to production.

The live database health checks, destructive graph population test, and CSV report test
remain skipped. They are not part of the automatic allowlist; do not enable them in CI.
See [`../conventions/safety_and_testing.md`](../conventions/safety_and_testing.md) before
running live database or population operations.

## Choosing a test

| Area | Where to start | Isolation and caveats |
|---|---|---|
| Frontend | `frontend/tests/` | Many `unittest` cases mock Streamlit/backend dependencies; others use `streamlit.testing.v1.AppTest`. Select files for the changed pages, navigation, localization, metrics or MCP. Inspect each case before assuming it is offline. |
| Browser analytics client | `frontend/components/metrics_client/metrics.test.js` | Node's built-in test runner with a local browser/DOM harness; no analytics requests or external services. |
| Source search | `backend_pipeline/QA/Tests/test_source_search.py` | Uses `FakeDBapi`/`FakeCollection` and mocks similarity engines to cover filtering, pagination and ranking. The fake implements only a subset of Mongo behavior. |
| Sorting | `backend_pipeline/QA/Tests/test_source_sorting.py` | Exercises source section ordering, including fake collection examples. |
| Source population | `backend_pipeline/QA/Tests/test_source_population.py` | Mocked Sefaria responses and DB writer; no network or live DB writes. |
| Graph validation and maintenance | `test_entity_relationship_validations.py`, `test_citation_number_cleanup.py`, `test_delete_entity_cascade.py`, `test_remove_entity_family_relationships.py`, report and index tests in `backend_pipeline/QA/Tests/` | Targeted tests use in-memory data or mocks. They do not prove real Mongo transaction, permissions or query behavior. |
| Merge candidates | `backend_pipeline/data_pipeline/populator_scripts/merge_scripts/test_merge_candidates.py` | DB-free candidate finding, rendering and parsing tests; distinct from the DB-connected identify/apply populators. |
| Live DB health | `backend_pipeline/QA/Tests/test_db_health.py` | Skipped: population credentials and automatic index creation; the basic-functions check also inserts, updates and deletes a live document. |
| Graph population | `backend_pipeline/QA/Tests/test_populate_lmm_data.py` | Skipped: its body would drop **all** graph entities, relationships and source metadata. Populators themselves are explicit operations, not tests. |
| CSV questions | `backend_pipeline/QA/Tests/test_questions_from_csv.py` | Skipped: setup clears/recreates the question output directory and connects to the app DB. |

The automated journeys cover source filtering, ranking and result display; selection
and relationship details for people, places, nations and tribes; number and unit
searches; and family, lineage, studied-from and places-visited views. MCP tests exercise
all published tools, including both places-visited directions and a protocol-level
request. Studied-from has no MCP counterpart because its data is excluded there.
These tests use mocked or in-memory data: they do not establish that live data,
similarity indexes, browser rendering or hosted MCP deployment are healthy.

`backend_pipeline/QA/Tests/conftest.py` defines a small list-backed `FakeCollection` and
`FakeDBapi`. These custom fakes do not emulate transactions or every Mongo operator.
Tests elsewhere may use their own fakes, mocks or temporary directories.

## Focused examples

From the app repository root:

```text
python -m pip install -r mcp_cloud/requirements.txt
python run_tests.py
```

CI uses Node.js 24 for the JavaScript suite; use that version locally for parity. Use
the repository's Python virtual environment if one is configured.

For DB-write logic, use fake collections or an isolated mock DB and copied input files
first; fake transactions cannot establish real rollback behavior. A live test or a
population method needs explicit approval for its specific effects. Test commands and
manual UI checks for individual features are linked from their
[`frontend`](../frontend/overview.md) and [`pipeline`](../pipeline/population_pipeline_overview.md)
guides. For user-facing changes, also assess MCP and metrics contracts, even if they are
unchanged.
