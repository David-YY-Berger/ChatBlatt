# Part 2 — Database isolation, copy and recovery

[Contents](README.md) · [Safety rules](../conventions/safety_and_testing.md)

## Status and free-tier boundary

The code supports two independently configured Atlas targets, but the testing cluster,
credentials, access restrictions, copy and hosted deployments have **not** been verified.
Do not call the testing site isolated until they are configured and tested. Keep Atlas
Free only: MongoDB documents one Free cluster per project, so use a separate project for
testing. Each Free cluster has a 0.5 GB limit, including uncompressed BSON and indexes.
Check actual source size, destination's other data, and growth headroom in Atlas before
copying; free storage on the production cluster does not prove a copy will fit on test.
Free clusters also have transfer and throughput limits, and may pause when idle. Do not
enable a paid tier or trial. See [Atlas Free limits](https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/).

Both clusters use the same three logical databases: `Sources`, `Graphs`, and `Faiss`.
The latter contains FAISS and BM25 GridFS collections. Separate projects, users and
network access lists provide isolation; separate database names alone would not isolate
the workloads or their shared capacity.

## Atlas UI setup

1. In Atlas, select your organization and create a **new project** for testing. In
   Database / Clusters, create a **Free** cluster in an available region. Confirm the
   displayed tier is Free before deploying. Leave the existing production project and
   cluster unchanged; do not select a trial, Flex or a paid cluster.
2. In **Security → Database & Network Access → Database Users** (called Database Access
   in some Atlas versions), create the test reader and test writer described below.
   Review your existing production reader and writer separately; do not modify them
   without checking the impact on existing services.
3. In **Network Access**, add the operator computer's current public IP to both projects
   for copy/restore, preferably temporarily. Add only the necessary Streamlit or Railway
   outbound IP ranges when available. Atlas uses a project-wide access list; home IPs
   can change. If a hosted provider cannot supply a stable restricted range, evaluate
   the risk before allowing `0.0.0.0/0`; it allows connections from anywhere and is not
   a replacement for strong credentials. See [Atlas IP access lists](https://www.mongodb.com/docs/atlas/security/ip-access-list/).
4. On each cluster's **Connect → Drivers** screen, obtain its SRV connection string.
   Store it without the `<username>:<password>@` portion. Atlas password users authenticate
   against `admin`: the code adds `authSource=admin` when absent and rejects a different
   authentication database. Keep hosts, passwords and API keys out of Git, logs and chat.
   Confirm the production and test hosts differ.
5. In each Streamlit app's **Settings → Secrets**, add its settings as root-level TOML
   strings. Set `DEPLOYMENT_SETUP="streamlit_prod"` on production and
   `DEPLOYMENT_SETUP="streamlit_testing"` on testing. Set only that environment's URI
   and reader credentials from the table below, and `EITZ_DB_READ_ONLY="true"`.
   Railway uses `railway_prod` and production reader settings. Do not put writer or
   production credentials on the testing website. Preserve other existing app secrets.
   Use each deployment's own `EITZ_HABINA_BASE_URL`. See [Streamlit secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).
6. On the operator machine, securely set the relevant variables for both clusters
   before a copy; set `DEPLOYMENT_SETUP` for ordinary scripts. Confirm each URI and
   username belong to the intended project. Restart processes after changing targets,
   because the database object is a process-wide singleton.

## Accounts and credentials: complete chart

These are **database users**, not your Atlas website login. Names below are suggestions;
choose unique usernames and strong, different passwords. Four regular users are useful;
the existing production pair may already satisfy the first two rows. Temporary admin
users are created only when needed and are not permanent extra variables.

| Account | Create in project | Privileges | Where its credentials go | Used for |
|---|---|---|---|---|
| Production reader | Production | `read` on `Sources`, `Graphs`, `Faiss` | `DB_READ_ONLY_USERNAME`, `DB_READ_ONLY_PASSWORD` | Production website/MCP, backup and reading production as copy source |
| Production writer | Production | `readWrite` on `Sources`, `Graphs`, `Faiss` | `DB_BT_USERNAME`, `DB_BT_PASSWORD`, on the operator machine only | Approved production population and maintenance |
| Test reader | Testing | `read` on `Sources`, `Graphs`, `Faiss` | `TEST_DB_READ_ONLY_USERNAME`, `TEST_DB_READ_ONLY_PASSWORD` | Testing website, backup and reading test as copy source |
| Test writer | Testing | `readWrite` on `Sources`, `Graphs`, `Faiss` | `TEST_DB_USERNAME`, `TEST_DB_PASSWORD`, on the operator machine only | Test population and maintenance |
| Temporary test restore admin | Testing, only when needed | `Atlas admin` (`atlasAdmin`), broader than the normal writer | Temporarily override `TEST_DB_USERNAME`, `TEST_DB_PASSWORD` **in the operator shell** | Destination for prod → test or restoring test |
| Temporary production restore admin | Production, only when needed | `Atlas admin` (`atlasAdmin`), broader than the normal writer | Temporarily override `DB_BT_USERNAME`, `DB_BT_PASSWORD` **in the operator shell** | Destination for test → prod or restoring production |

`DB_URI` is the production cluster's credential-free URI; `TEST_DB_URI` is the test
cluster's. The Atlas UI login manages projects; it is not entered in these variables.
Gemini API keys are separate Google credentials and do not create MongoDB users.
The remaining variables (`DEPLOYMENT_SETUP`, `EITZ_DB_READ_ONLY`,
`EITZ_HABINA_BASE_URL`, `PRINT_DEBUG_LOGS_FE`) are configuration, not Atlas accounts.

### Create each regular database user

1. Select the correct project at the top of Atlas. Under **Security → Database &
   Network Access → Database Users**, select **Add New Database User**. Labels may
   vary slightly in the UI.
2. Choose **Password** authentication. Enter a distinctive username and a strong,
   unique password; save the password in your secure password manager.
3. Under database user privileges, choose specific/built-in roles. Add the role `read`
   for a reader or `readWrite` for a writer **three times**, once for each exact database
   name: `Sources`, `Graphs`, `Faiss`. Leave the collection unspecified so GridFS
   collections are covered. Do not select `readWriteAnyDatabase` or `Atlas admin` for
   regular users. If offered, restrict access to that project's intended cluster.
4. Save the user. Repeat for the other role and other project as needed. Ensure the
   reader cannot write; do not perform write-denial probes against real data without
   explicit approval. If any role or UI option is unclear, stop and consult the
   [database-user guide](https://www.mongodb.com/docs/atlas/security-add-mongodb-users/).

### Create a temporary restore admin

MongoDB documents that Atlas `mongorestore` requires an **Atlas admin** database user,
not merely a scoped `readWrite` user. This account can modify more than the three
application databases. Create it only in the **destination** project, never on a hosted
website or in committed configuration:

1. Select the destination project, open **Database Users → Add New Database User**,
   choose Password authentication, and create a fresh unique username/password.
2. Choose the built-in **Atlas admin** role. If offered, restrict the user to the
   destination cluster. Enable **Temporary User** and set a short expiration; Atlas
   permits up to seven days. Save the user.
3. In the local operator shell only, temporarily set that destination's writer username
   and password variables to this admin account. Keep the source reader credentials
   separate. Do not overwrite or lose the saved normal writer credentials.
4. After the operation and any needed recovery, delete the temporary user in Atlas
   (do not rely only on expiry), close the operator shell, and use the normal writer
   for future population. If replacement fails, retain the destination backup and
   arrange a temporary admin again before recovery.

The transfer tool checks the destination's authenticated `atlasAdmin` role before any
replacement. [MongoDB documents the requirement](https://www.mongodb.com/docs/database-tools/mongorestore/mongorestore-behavior-access-usage/#required-access).

For example, the **production** Streamlit Secrets box needs only:

```toml
DEPLOYMENT_SETUP = "streamlit_prod"
DB_URI = "mongodb+srv://<production-cluster-host>/?retryWrites=true&w=majority"
DB_READ_ONLY_USERNAME = "<production-reader>"
DB_READ_ONLY_PASSWORD = "<production-reader-password>"
EITZ_DB_READ_ONLY = "true"
EITZ_HABINA_BASE_URL = "<production-site-url>"
```

The **testing** Streamlit Secrets box instead needs:

```toml
DEPLOYMENT_SETUP = "streamlit_testing"
TEST_DB_URI = "mongodb+srv://<testing-cluster-host>/?retryWrites=true&w=majority"
TEST_DB_READ_ONLY_USERNAME = "<testing-reader>"
TEST_DB_READ_ONLY_PASSWORD = "<testing-reader-password>"
EITZ_DB_READ_ONLY = "true"
EITZ_HABINA_BASE_URL = "<testing-site-url>"
```

Replace placeholders privately and retain any other existing settings the site uses.
`PRINT_DEBUG_LOGS_FE` can be omitted; it then defaults to false. These examples do not
give the website any writer credentials. On the operator machine, use Windows environment
settings or an untracked local `.env`, not a committed file. For a production-to-test
preview configure both URIs and both readers; to apply it, configure the production reader
and temporarily put the test restore admin in the test writer variables. For
test-to-production, use the test reader and the temporary production restore admin.

`streamlit_prod` and `railway_prod` select production; `streamlit_testing` selects
test. Missing/invalid deployment or required selected-target settings fail explicitly.
Unrelated environment secrets are not required. `EITZ_DB_READ_ONLY=true`, missing or
invalid blocks application-managed writes; set it to `false` deliberately for writes.
Population connections can create indexes immediately; production population requires
typing `WRITE PRODUCTION`. Atlas permissions remain the security boundary, especially
against tools that bypass this application. Gemini keys are only needed by the relevant
LLM pipeline, not by the website, backup or copy.

## Backup, copy and restore

Run commands from the application repository root with its Python environment and
MongoDB Database Tools (`mongodump` and `mongorestore`, version 100.3 or later) on
PATH. Use the same Database Tools version for both dump and restore, and check that
the source and destination MongoDB versions match; MongoDB warns that archive/metadata
restores across server versions can fail or corrupt data. See
[MongoDB's version compatibility guidance](https://www.mongodb.com/docs/database-tools/mongodump/mongodump-behavior/#restore-to-matching-server-version).
On Windows the backup tools require Python 3.13+ for restricted temporary
credential files. The temporary config is removed after each tool invocation; local
backups themselves are **not encrypted**. Secure their directory and never commit
or publish them.

```powershell
# Back up all accessible non-system databases on DEPLOYMENT_SETUP's target.
python -m backend_pipeline.data_pipeline.backup_scripts.BackupDB

# Read-only preview; source and destination may also be reversed.
python -m backend_pipeline.data_pipeline.backup_scripts.TransferDB copy --source prod --destination test

# Only after reviewing targets, capacity, backups and stopped writers:
$env:DEPLOYMENT_SETUP = "streamlit_testing"
$env:TEST_DB_USERNAME = Read-Host "Temporary TEST Atlas admin username"
$secret = Read-Host "Temporary TEST Atlas admin password" -AsSecureString
$buffer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:TEST_DB_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($buffer)
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($buffer)
    Remove-Variable secret, buffer
}
$env:EITZ_DB_READ_ONLY = "false"
python -m backend_pipeline.data_pipeline.backup_scripts.TransferDB copy --source prod --destination test --apply

# Preview a restore to DEPLOYMENT_SETUP's selected target; add --apply to execute.
python -m backend_pipeline.data_pipeline.backup_scripts.TransferDB restore "<backup-directory>"
```

For test → production, substitute the temporary production admin's `DB_BT_USERNAME`
and `DB_BT_PASSWORD`, and reverse the `--source` and `--destination` flags. For a
restore, select the destination with `DEPLOYMENT_SETUP` and temporarily override its
writer pair. Close this PowerShell window afterward to discard its temporary environment
overrides; separately delete the temporary Atlas admin user.

The copy checks distinct Atlas replica-set identities, displays cluster hosts and
collection names, and requires operator confirmation that writes are paused and
capacity is adequate. It dumps the source and automatically saves a timestamped
destination recovery backup before removing destination application collections.
Production replacement requires `REPLACE PRODUCTION`; testing requires `REPLACE TEST`.
The destination credentials must belong to a temporary Atlas admin user, as above.
Only `Sources`, `Graphs`, and `Faiss` are replaced, including destination-only
collections, indexes and both GridFS buckets; other databases are untouched. It checks
collection counts, index definitions and views against the source after a copy. These
checks do not prove document contents or searches are correct.

Backups live in `Paths.DB_BACKUPS_DIR` (`ChatBlatt_data_files/backups`): one gzip archive
per database, a SHA-256 manifest and a README. A completed manifest distinguishes an
absent database from a failed dump. Restore accepts these archives or the older
mongodump directory layout; it validates archives, previews with `mongorestore --dryRun`,
and automatically backs up the selected destination before replacing the three app
databases. The old standalone custom BSON export from `DBapiMongoDB.get_backup_mongo_dump`
is not a mongodump directory and is not a full restore input.

**Recovery limitations:** these operations are not atomic and can leave an incomplete
destination after a failure. Keep the printed destination-backup path, stop other writers,
and restore that backup only after checking the target. Free Atlas does not support
`mongodump --oplog` / `mongorestore --oplogReplay`: pause writes to *both* clusters for
the whole operation to make the source and destination backups coherent. Verify
collection counts, indexes, GridFS files and chunks, linked data, and English/Hebrew
source, entity and similarity searches; rehearse recovery on disposable test data.
Keep an appropriately secured separate backup and record RPO/RTO. Atlas Free snapshot
backup is a private preview, not a recovery guarantee. No live copy or restore has been
performed by this change.

## Eitz Habina context for a standalone podcast

Eitz Habina is a Streamlit Torah research app. Its pipeline prepares passages and
relationship metadata; the application reads them and uses FAISS/BM25 search indexes.
The three logical MongoDB databases above are intended to be duplicated on separate
Free clusters. The code supports this configuration, but infrastructure isolation,
capacity, the copy, and a recovery drill still require owner verification.
