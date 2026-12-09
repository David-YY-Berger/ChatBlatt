# SourceContent

Source: `backend/models_db/SourceClasses/SourceContent.py`, `backend/db/mongo_parts/source_content_mixin.py`,
`backend_pipeline/data_pipeline/populator_scripts/DBPopulateSourceContent.py`.

For TN and BT, one document per Sefaria passage in the corresponding collection in
`Sources` (see `db_and_collections.md` for the key format). Other source types can
instead use one document per individual source unit.

## Structure

```
{ key: "BT_Bava Batra_0_16b:1-5", content: [ <EN html>, <HEB html> ] }
```

- `content` is exactly **2 strings**, indexed by `SourceContentType`: `EN = 0`, `HEB = 1`.
  Both are **raw HTML as fetched from Sefaria** (inline tags, `<i>` etc.).
- `SourceContentType.EN_CLEAN = 2` is **legacy**: clean English used to be stored as a 3rd
  element, but clean text is now computed on demand
  (`get_clean_en_text` / `get_clean_heb_text` via `miscFuncs`). Never write index 2.
  `DBPopulateSourceContent.DO_NOT_USE_populate_clean_english_content` is the dead writer.
- Validation (`is_valid_else_get_error_list`): list of strings, at least one non-empty.
  It does not enforce length 2.
- `insert_source_content` writes exactly EN and HEB and skips existing keys without
  updating them. It can insert a `SourceContent` directly without passage metadata and
  resolves its collection from the source type; callers must provide a valid source.

## Sefaria passage population

`DBPopulateSourceContent.populate_BT_and_TN_to_db` reads a local JSON **array of Sefaria
passage records**, not the source-content backup. Each record requires `type`, `full_ref`
and `ref_list` (an ordered array of individual segment references). Types `Mishnah` and
`Sugya` map to BT; `biblical-story` maps to TN. `full_ref` supplies the unchanged book and
section of the `TN_<book>_0_<section>` or `BT_<book>_0_<section>` key. `ref_list`
determines exactly which segments are included, in order; ordering and segment endpoints
(or chapter endpoints for chapter-only TN ranges) are checked against the reference.
Malformed, empty, unsupported or incomplete records fail
the run instead of inserting partial text.

The fetcher calls Sefaria's **Texts API**:
`GET https://www.sefaria.org/api/texts/{book}.{chapter-or-daf}?context=0`, with a
30-second timeout. For each passage it fetches each needed chapter or daf side once,
selects the one-based `ref_list` segments from the `text` (English) and `he` (Hebrew)
arrays, and joins each language's HTML with spaces. A missing segment or HTTP/API error
stops the run. The API's default versions are used, not pinned versions; translations
can change, and their respective licensing and attribution terms must be reviewed before
redistribution. The local passage index is the input; the API does not generate it.

Set `SEFARIA_PASSAGES_JSON` to the index path before running; the legacy fallback is the
machine-specific `Paths.SEFARIA_INDEX_BT_PASSAGES` and may not exist. From the project
root, after checking database safety and the input file:

```powershell
$env:SEFARIA_PASSAGES_JSON = 'C:\path\to\passages.json'
.\venv\Scripts\python.exe -m backend_pipeline.data_pipeline.populator_scripts.run_populator backend_pipeline.data_pipeline.populator_scripts.DBPopulateSourceContent.DBPopulateSourceContent populate_BT_and_TN_to_db
```

Fetching uses up to eight workers in batches of 64; DB writes happen in index order.
Failures report the zero-based original index and propagate; earlier writes remain, and
some other requests in the current batch may already have run. Rerunning from the start
skips already present keys, but does not refresh them. For a programmatic resume,
`fetch_and_init_process_sefaria_passages(process_function, start_index)` uses a zero-based
index into the same, unchanged input array. There is no transaction across the batch.
See [`../conventions/safety_and_testing.md`](../conventions/safety_and_testing.md).

For another corpus, implement its own unit enumeration and fetching; construct one
`SourceContent` per desired unit and pass it to `insert_source_content`. The shared
writer does not require passage JSON. Register the source type, book and collection
before enabling the corpus; no other corpus is populated by the TN/BT operation.

## Cleanup

Leftover 3-element docs are trimmed by the one-time script
`backend_pipeline/data_pipeline/one_time_scripts/trim_source_content_to_en_heb.py`
(preview by default; `--apply` runs `$slice: ["$content", 2]` on TN and BT, skipping
docs whose first two elements aren't strings). Its population DB connection can create
missing indexes even in preview. See [`../pipeline/maintenance_scripts.md`](../pipeline/maintenance_scripts.md)
and [`../conventions/safety_and_testing.md`](../conventions/safety_and_testing.md) before running.

(The older `remove_third_content_element` query in `data_cleanup_mongo_queries.json` is
wrong: it concatenates the first 2 with the tail from index 3, i.e. it only removes index 2
and would keep any 4th+ element.)
