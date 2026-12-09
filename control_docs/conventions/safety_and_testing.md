# Safety & Testing

## Verify the selected database

`DBParentClass.setUpClass` (`backend_pipeline/data_pipeline/DBScriptParentClass.py`) connects
via `DBFactory.get_population_db_mongo()` to the target selected by `DEPLOYMENT_SETUP`.
The code supports a separate test cluster, but actual isolation is unverified until the
owner configures and checks it. This factory uses selected writer credentials and enables
automatic index creation, so even a method whose body only reads can create indexes.
Many populator `test_*` methods write persistent data or local output; inspect the exact
method and its setup before running it. The app's historically named `get_prod_db_mongo()`
uses the selected target's reader and disables automatic index creation. Application writes
require `EITZ_DB_READ_ONLY=false`; production writer connections also require typing
`WRITE PRODUCTION`. The MongoDB user permissions are the actual security boundary.

Rules of thumb:
- Never run a populator script that writes without the user's explicit go-ahead for that
  specific run; report-only methods can still create indexes or overwrite local files.
- A read-only query is not necessarily a read-only *command*: check the connection setup
  for index creation and the output paths for file overwrites. Check each script's
  executable block for locally changed `APPLY` settings before running it.
- Destructive calls (`drop_all_entities`, `drop_all_rels`, `drop_all_source_metadata`, bulk deletes) need extra-explicit
  confirmation — confirm scope (which collection(s)) before calling.

See [`../pipeline/maintenance_scripts.md`](../pipeline/maintenance_scripts.md) for the
actual script defaults, and [`../testing/README.md`](../testing/README.md) before test
discovery. `test_populate_graph` is skipped because its body would drop all graph data.

## Backups

`python -m backend_pipeline.data_pipeline.backup_scripts.BackupDB` uses the selected
reader to archive all accessible non-system databases under `Paths.DB_BACKUPS_DIR`.
The copy/restore tool backs up the destination automatically, but neither a dump nor a
restore is atomic. Pause writers, secure the unencrypted backups, verify capacity and
practice recovery. The complete commands and caveats are in
[`../devops/02-database.md`](../devops/02-database.md).

## Testing DB logic without touching real data

Use `mongomock` instead of a real connection:

```python
db = DBapiMongoDB()           # no connection_string -> __init__ skips connect()
db.client = mongomock.MongoClient()
db.dbs = {name: db.client[name] for name in {"Sources", "Graphs", "Faiss"}}
db.run_in_transaction = lambda callback: callback()   # mongomock has no real transactions
```

- For mock writes, set `EITZ_DB_READ_ONLY=false` in the throwaway test process only;
  never use live credentials in that process.
- `DBapiMongoDB` is a `@singleton` — this reconfigures the one process-wide instance, which
  is exactly what you want in a throwaway test script/process (never do this inside the
  actual running app).
- `run_in_transaction` faked as a plain passthrough is enough to validate *our* logic/shape
  (dedup, resolution, rel direction) — it does not exercise Mongo's own rollback semantics.
  For that, use a real throwaway single-node replica set instead (`mongod --replSet rs0
  --dbpath <tmp> --port 27999 --bind_ip 127.0.0.1`, then `replSetInitiate`, then
  `DBapiMongoDB("mongodb://127.0.0.1:27999/?directConnection=true")`).
- Install `mongomock` into a scratch `pip install --target <dir>` location, not the project
  venv (it's a test-only dependency, not a project dependency) — prepend that dir to
  `sys.path` in the throwaway script.
- Copy the real input JSON to a scratch path before running a populator against the fake DB,
  so any progress/idempotency file it writes doesn't land in the real project tree.

## Verifying a populator before a real run

1. Run its `test_print_*` / report-only method against the real DB (read-only) to confirm
   pre-flight checks pass and see the resolution/plan numbers.
2. Run the full mutating path once against a mongomock DB seeded with a copy of the real
   input, and spot-check a few non-trivial resolutions directly (by DB key, not just by name
   — two same-named entities make name-only checks misleading).
3. Run it a second time against the same mongomock DB and confirm entity/rel counts are
   unchanged (idempotency).
4. Only then run for real, after explicit approval.
