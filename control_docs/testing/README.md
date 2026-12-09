# Testing map and safety

Populators are ordinary classes and are not test cases. The live database health checks,
CSV report, and destructive graph population test are skipped during normal discovery.
A separate test target is supported but must be configured and verified; see
[`../conventions/safety_and_testing.md`](../conventions/safety_and_testing.md).
Run CI on disposable, isolated runners without production credentials or network access to
production. Some integration tests start local subprocesses and servers. Review new tests
and workflow changes; test names and skip decorators are not a security boundary.

## Choosing a test

| Area | Where to start | Isolation and caveats |
|---|---|---|
| Frontend | `frontend/tests/` | Many `unittest` cases mock Streamlit/backend dependencies; others use `streamlit.testing.v1.AppTest`. Select files for the changed pages, navigation, localization, metrics or MCP. Inspect each case before assuming it is offline. |
| Source search | `backend_pipeline/QA/Tests/test_source_search.py` | Uses `FakeDBapi`/`FakeCollection` and mocks similarity engines to cover filtering, pagination and ranking. The fake implements only a subset of Mongo behavior. |
| Sorting | `backend_pipeline/QA/Tests/test_source_sorting.py` | Exercises source section ordering, including fake collection examples. |
| Source population | `backend_pipeline/QA/Tests/test_source_population.py` | Mocked Sefaria responses and DB writer; no network or live DB writes. |
| Graph validation and maintenance | `test_entity_relationship_validations.py`, `test_citation_number_cleanup.py`, `test_delete_entity_cascade.py`, `test_remove_entity_family_relationships.py`, report and index tests in `backend_pipeline/QA/Tests/` | Targeted tests use in-memory data or mocks. They do not prove real Mongo transaction, permissions or query behavior. |
| Merge candidates | `backend_pipeline/data_pipeline/populator_scripts/merge_scripts/test_merge_candidates.py` | DB-free candidate finding, rendering and parsing tests; distinct from the DB-connected identify/apply populators. |
| Live DB health | `backend_pipeline/QA/Tests/test_db_health.py` | Skipped: population credentials and automatic index creation; the basic-functions check also inserts, updates and deletes a live document. |
| Graph population | `backend_pipeline/QA/Tests/test_populate_lmm_data.py` | Skipped: its body would drop **all** graph entities, relationships and source metadata. Populators themselves are explicit operations, not tests. |
| CSV questions | `backend_pipeline/QA/Tests/test_questions_from_csv.py` | Skipped: setup clears/recreates the question output directory and connects to the app DB. |

`backend_pipeline/QA/Tests/conftest.py` defines a small list-backed `FakeCollection` and
`FakeDBapi`; its module docstring mentions mongomock, but these helpers are custom fakes.
They do not emulate transactions or every Mongo operator. Tests elsewhere may use their own
fakes, mocks or temporary directories.

## Focused examples

From the app repository root, after checking the selected files and available environment:

```powershell
.\venv\Scripts\python.exe -m unittest frontend.tests.test_navigation_menu frontend.tests.test_metrics
.\venv\Scripts\python.exe -m unittest backend_pipeline.QA.Tests.test_source_search backend_pipeline.QA.Tests.test_entity_relationship_validations
.\venv\Scripts\python.exe -m unittest backend_pipeline.data_pipeline.populator_scripts.merge_scripts.test_merge_candidates
```

These are examples, not a blanket guarantee for future revisions; check new setup and
dependencies first. For another interpreter, use its Python executable with the same
module selectors. Do not install dependencies just to run an unrelated test.

For DB-write logic, use fake collections or an isolated mock DB and copied input files
first; fake transactions cannot establish real rollback behavior. A live test or a
population method needs explicit approval for its specific effects. Test commands and
manual UI checks for individual features are linked from their
[`frontend`](../frontend/overview.md) and [`pipeline`](../pipeline/population_pipeline_overview.md)
guides. For user-facing changes, also assess MCP and metrics contracts, even if they are
unchanged.
