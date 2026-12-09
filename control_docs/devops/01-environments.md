# Part 1 — Environments and release basics

[Contents](README.md) · **Prerequisites:** none · **Effort:** 3–6 hours for
design and a first release checklist · **Cost:** $0

## The idea

An **environment** is an independently configured combination of code, data, secrets,
permissions, and runtime. A branch is only a version of code; it is not an isolated
environment. **Development** is your workstation, **test** is disposable and
repeatable, **staging** approximates production for a final check, and **production**
serves real users. The same code should behave according to explicit configuration,
not a secret branch-specific edit.

For a podcast: explain the difference between a deployment and a release, why
“staging URL” alone is not staging isolation, and how promoting the same Git commit
reduces “works on my machine” surprises.

## Current facts and desired target

| Environment | Compute | Database | Secrets and analytics |
|---|---|---|---|
| Local development | Windows/WSL, optionally container | Local, non-production Mongo | Local-only credentials; no production analytics |
| Automated test | Local or CI process | Synthetic fixture or disposable Mongo | No real app credentials or real user telemetry |
| Staging, optional | Existing Streamlit testing site or local | Separate staging deployment or synthetic fixture | Distinct read-only credentials; analytics disabled |
| Production | Streamlit Community Cloud | Explicitly selected production Mongo | Production read-only credential; own base URL/analytics |

The code now selects the target using `DEPLOYMENT_SETUP`; the separate Free testing
cluster and hosted configuration still need owner setup and verification. Do not call
staging isolated until the target, permissions and app
configuration have been verified. Its banner and analytics opt-out are useful, not
safety boundaries. Local staging remains a $0 fallback, but cannot validate the
hosted provider's network, secrets or runtime.

## Deployment setups

The `DEPLOYMENT_SETUP` system variable selects the database target, public URLs and
analytics behavior. The options are the `DeploymentSetup` enum in
`system_common/DeploymentSetup.py`, which also holds the URL tables.

| `DEPLOYMENT_SETUP` | Deployment URL | MCP URL | Analytics |
|---|---|---|---|
| `streamlit_prod` | https://eitz-habina.streamlit.app/ | https://eitz-habina-mcp.streamlit.app/ | On (unless `admin=true`) |
| `streamlit_testing` | https://eitz-habina-testing.streamlit.app/ | https://eitz-habina-mcp-testing.streamlit.app/ | Always off (site and MCP) |
| `railway_prod` | https://eitz-habina-prod.up.railway.app/ | https://eitz-habina-prod.up.railway.app/mcp | On (unless `admin=true`) |

The MCP setup page shows only the current setup's MCP URL, even in admin mode. An
invalid or missing value fails rather than defaulting to production, except that
`BASE_URL` falls back to the Railway URL for tooling that runs without a deployment.
`EITZ_HABINA_BASE_URL` is no longer read.

**Redis audit store.** Each setup writes its audit lists under its own key prefix
(`eitz:railway_prod:*`, `eitz:streamlit_prod:*`, `eitz:streamlit_testing:*`) in one free
Upstash Redis database (`REDIS_URL`); `REDIS_URL_<SETUP>` optionally gives a setup its own
database. Add the URL as a secret to every deployment and to each MCP app, since both write.
Unset means the audit is silently disabled. Details: [system monitor](../frontend/system_monitor.md).

## Tasks and choices

1. Inventory, without printing secret values: deployment URLs, branch/commit, hosting
   settings, secret **names**, DB targets and roles, `DEPLOYMENT_SETUP` and its derived URLs, external
   links, and rollback owner. Record which settings are unknown and verify them.
2. Learn the full CI/CD promotion path: feature branch → reviewed checks → testing
   deployment → production release of the same commit. Agree on branches and which
   commit moves between them. Streamlit can redeploy on branch changes, so confirm
   actual branch settings: merging to an auto-deployed production branch **is** a
   release. Add branch protection or another verified mechanism so failed checks
   cannot release; do not claim a CI gate unless deployment really waits for it.
3. Configure and verify the required, validated `DEPLOYMENT_SETUP` and target-specific
   connection settings on each deployment. Missing or unknown settings fail rather than
   selecting production. Part 2 covers the singleton, authentication and write guards.
4. Confirm `DEPLOYMENT_SETUP` yields the correct base and MCP URLs; verify shareable links,
   browser analytics and testing-site suppression. A URL flag is not an auth system.
5. Document a release: record the tested commit, validate staging, promote, verify
   the production commit and key user journeys, and document who can approve a
   database change. Rollback means redeploying a known-good commit **and** confirming
   it is compatible with the current data; it does not undo database changes.

## Before retiring Railway (while keeping a return path)

- Confirm Community Cloud runs `streamlit_app.py` with the intended branch, Python,
  secrets and production **read-only** DB role. Verify its URL configuration and
  analytics behavior. Check source search, Hebrew and English, entity and number
  search, a tree, shared links, PDF, and mobile navigation.
- The default in `system_common/UrlPaths.py` and the MCP setup page currently refer
  to Railway. Plan code/docs updates so links don't send users to a removed site.
  Update both language strings if the UI message changes; check metrics and MCP docs.
- Deploy separate production and testing MCP apps using `mcp_cloud/app.py` and
  their respective read-only secrets. The root URLs serve the standalone MCP
  page and the same research protocol; verify both hosted deployments before
  treating either as available. See [MCP deployment](../app/mcp.md#streamlit-community-cloud-deployments).
  Community Cloud may require a browser visitor to wake an inactive app.
- Remove the Fly deployment workflow from the repository as requested. GitHub still
  lists the current workflow as active until the deletion reaches the remote branch.
  Then verify it is no longer runnable and check whether the Fly token/service is
  used elsewhere before revoking credentials or retiring resources. Preserve the
  Railway-compatible Docker deployment path as a possible return route.
- Keep a rollback decision and a verified manual database backup before retiring
  anything. A code rollback does not undo database changes.

## Done when

You can identify the code commit, database target, privilege level and analytics
setting of each environment without revealing secrets; a release and compatible
rollback are documented and rehearsed. Until Part 2 is complete, label hosted
testing as **not data-isolated** until the separate testing database is verified.
When Railway is retired, check the actual public site and the hosted MCP endpoints
rather than treating this checklist as proof.

**References:** [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app);
[existing frontend configuration](../frontend/overview.md);
[metrics](../frontend/metrics.md); [MCP deployment](../app/mcp.md).

## Eitz Habina context for a standalone podcast

Eitz Habina, also called ChatBlatt, is a Torah-source research app. Visitors can
explore Hebrew and English passages, search for people, places and numbers, and
view relationships and trees with links back to sources. An offline pipeline uses
Sefaria passages and language-model-assisted extraction, validation and review to
prepare the data; the website reads the prepared data rather than running that
pipeline for every request. Its metadata can contain errors.

The website is a Python Streamlit app whose backend logic reads MongoDB: `Sources`
holds passages, `Graphs` holds entities, relationships and passage metadata, and
`Faiss` holds semantic and keyword search indexes. The populated corpus is currently
Tanach and Babylonian Talmud; Talmud Yerushalmi, Midrash and Mishna are planned.
The user intends to retain the public Streamlit website and retire Railway while
preserving a way to restore its Docker deployment. The existing Streamlit testing
site previously pointed to production; the code now supports a separate Free test
cluster, which must be provisioned and verified before it is called isolated. The
separate Community Cloud MCP entrypoint has local tests but still requires hosted
verification. A gated CI/CD release process is a learning
goal, not an existing feature.
