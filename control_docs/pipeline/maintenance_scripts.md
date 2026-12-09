# Pipeline maintenance and one-time scripts

Source of truth: `backend_pipeline/data_pipeline/one_time_scripts/` and each script's
`if __name__ == "__main__"` block. These are operator tools, not automatic pipeline
stages. Defaults below describe the checked-in executable blocks, not merely docstrings:
inspect them again before each run, especially if locally edited.

## Safety first

The separate test target is not isolated until configured and verified. Stop competing population jobs, inspect the exact
target and inputs, take a backup, preview where possible, and obtain explicit approval
before a real write. A dry-run branch is not necessarily a read-only connection:
`get_population_db_mongo()` enables automatic creation of missing Mongo indexes. It uses
population credentials even for scripts whose main work is a preview or report.
`DBapiMongoDB(..., ensure_indexes=False)` and the read-only app factory do not create
indexes on connection. See [`../conventions/safety_and_testing.md`](../conventions/safety_and_testing.md).

The scripts below default to preview in their current executable blocks; `--apply` or
setting `APPLY = True` enables writes. Check local settings before running: the flag is
combined with `APPLY` using OR, so no command-line flag overrides an enabled setting.

## Database maintenance

Paths in the table are relative to `backend_pipeline/data_pipeline/one_time_scripts/`.
“Preview” means the script's main operation does not mutate its target records; connection
setup may still create indexes as described above.

| Script | Current direct-entry default | Scope and caveats |
|---|---|---|
| `clean_entity_rel_graph.py` | Preview | Drops all entities, relationships and source metadata when applied. `main(False)` returns before connecting. Graph JSON/TXT output remains on disk and must be considered separately before repopulation. |
| `trim_source_content_to_en_heb.py` | Preview | Trims TN/BT content arrays to the first two strings when applied, skipping documents whose first two elements are not strings. Does not rebuild text indexes. |
| `remove_entity_family_relationships.py` | Preview; requires an entity key | Removes matching family relationships and their metadata references in one transaction when applied. Future population may recreate them. |
| `clean_faiss_and_bm25.py` | Preview | With `--apply`, clears both language indexes for FAISS and BM25, not source documents. Its preview returns before connecting. |
| `clean_folio_page_numbers.py` | Preview | With `--apply`, removes Number entities with English unit `folio` or `page`, their relationships and metadata references. One transaction per Number; summed preview counts may overlap. |
| `delete_entity_cascade.py` | Preview; requires an entity key | With `--apply`, deletes one entity, its relationships and source metadata references in one transaction. Other entities' `alias_keys` pointing to it are reported but **not** cleaned. |
| `backfill_person_to_tribe_rels.py` | Preview | Reads graph extraction JSON under `real_data/entity_rels`; resolves endpoints among each source's metadata entities. With `--apply`, inserts missing relationships and updates metadata; ambiguous and missing matches are reported and skipped. |
| `create_application_read_indexes.py` | Preview | Checks `Sources.TN` and `Sources.BT` for usable key indexes, failing on missing collections or conflicts. Preview uses read-only credentials; `--apply` uses population credentials to create missing indexes. |

For apply-capable modules, `--apply` enables the write; an operator may also set the
script's `APPLY` variable. `delete_entity_cascade`
and `remove_entity_family_relationships` construct the DB with index creation disabled;
their previews use the selected reader and applies use the selected writer.
Inspect the script before assuming that any preview, retry, or operation is atomic.

## Exports, validation, and local files

- `display_db/comparison_relationships.py` and `display_db/descendant_relationships.py`
  read graph documents and overwrite Markdown reports under `real_data/display_db/`,
  or a supplied `--output-dir`. Comparison reports cover `comparedTo`, `contrastedWith`
  and `AliasOf` in both directions. Descendant reports count stored `descendantOf`
  records, not inferred ancestry. Invalid/missing referenced entities raise errors.
  Their population DB connection can create indexes even though the report logic only reads.
- `QA/Validations/check_person_to_tribe_rels.py` prints relationship diagnostics and
  also connects through the population factory. `validate_entity_relationships.py`
  contains a validation function for parent gender, conflicting family roles and
  reciprocal `studiedFrom`; its tests use supplied in-memory documents.
- `backup_scripts/BackupDB.py` uses the selected reader to dump accessible non-system
  databases. `TransferDB.py` copies or restores the three application databases with a
  destination backup and explicit confirmation. See [`../devops/02-database.md`](../devops/02-database.md)
  for prerequisites, consistency, recovery and the unverified live deployment.
- `frontend/scripts/optimize_icons.py` is a local asset maintenance script. It writes
  optimized copies, skips up-to-date files and removes optimized image files without an
  original. See [`../frontend/overview.md`](../frontend/overview.md#icons).
- The sibling data repository's `add_role_timeperiod_notes.py` modifies existing
  confidence Markdown in place based on review chunks. It currently looks for the
  same-name confidence file directly under `merge_review/` and the prefix file under
  `merge_review/prefix_matches/`; it can add duplicate notes on repeated runs. Inspect
  its paths and preserve review decisions before use. Merge generation and apply are
  separate; see [`merge_workflow.md`](merge_workflow.md).

## Recovery and reruns

`RerunMissingSourcesRunner` is a population runner, not a read-only report. Its
`preview_missing()` reports sources without `SourceMetadata`, separating those with an
existing graph JSON/TXT file from those with none. `run_missing()` may call the LLM and
write the DB; enabling `populate_existing_files` also reprocesses existing JSON and runs
enrichment. Phase 2 reads all JSONs in the book directory, not only the reported keys.
The module's current direct-entry block calls `run_missing()`, not the preview.
See [`entity_pipeline_runner.md`](entity_pipeline_runner.md) and
[`population_pipeline_overview.md`](population_pipeline_overview.md) for stale output,
retry and stage behavior.
