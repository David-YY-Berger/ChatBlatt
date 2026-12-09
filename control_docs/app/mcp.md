# Eitz Habina MCP

The MCP URL is chosen by the `DEPLOYMENT_SETUP` system variable (see
[Deployment setups](../devops/01-environments.md#deployment-setups)):
`streamlit_prod` -> `https://eitz-habina-mcp.streamlit.app/`,
`streamlit_testing` -> `https://eitz-habina-mcp-testing.streamlit.app/`,
`railway_prod` -> `https://eitz-habina-prod.up.railway.app/mcp`. The MCP setup
page shows only the URL of the current setup, even in admin mode. No MCP
authentication is required. Support for remote MCP and its setup varies by chat provider.

## Streamlit Community Cloud deployments

Create two separate Community Cloud apps from this repository and configure both
to run `mcp_cloud/app.py`. Choose the intended subdomains
`eitz-habina-mcp` and `eitz-habina-mcp-testing`, respectively. The entrypoint's
`mcp_cloud/requirements.txt` includes the shared requirements and pins Streamlit
1.68.0, whose ASGI app support serves the existing MCP alongside the standalone
information page. The main website continues to use `streamlit_app.py`.

Set root-level Secrets for each app as described in
[database configuration](../devops/02-database.md):
production uses `DEPLOYMENT_SETUP="streamlit_prod"` and the production `DB_*`
reader settings; testing uses `DEPLOYMENT_SETUP="streamlit_testing"` and the
separate testing `TEST_DB_*` reader settings. Use read-only MongoDB accounts and
existing indexes. Optionally add `GA4_API_SECRET` for production MCP metrics;
testing never sends them. The MCP forces read-only application mode.

The browser and Streamable HTTP MCP clients use the same root URL. A browser
shows the existing translated MCP page, not the full website. `MCP_ENABLED=false`
disables the protocol and shows the existing unavailable warning; an invalid
value fails startup. Restart after changing settings.

Community Cloud apps sleep after inactivity and may need a person to wake them
in a browser before an MCP client can connect. Deployment, chosen subdomains,
database permissions, actual resource fit, and Gemini compatibility must be
verified on the hosted apps; local tests alone do not prove them. After deployment,
check browser rendering, MCP initialization and tool discovery, and a real
read-only research call for each environment. Do not retire Railway until its
replacement has passed these checks.

## GA4 MCP metrics

When `GA4_API_SECRET` is configured, successful and failed tool executions send
a `mcp_tool_call` event to the existing GA4 web stream. Events contain only the tool name, outcome
(`success` or `failure`), and duration in milliseconds; prompts, tool arguments,
source/entity data, client addresses, and user identifiers are not sent. GA4
uses one synthetic MCP server client ID, so MCP events do not identify or count
individual chat users. Calls that fail before a tool function runs (for example,
invalid JSON-RPC or tool arguments rejected during schema validation) are not
included. Delivery is asynchronous and best-effort.

Create a **Measurement Protocol API secret** for the existing web stream in
Google Analytics: **Admin → Data streams → Eitz Habina web stream →
Measurement Protocol API secrets → Create**. Set its value as the Railway
service variable `GA4_API_SECRET`; do not put it in the repository or MCP
client URL. `GA4_MEASUREMENT_ID` is optional and defaults to the existing
`G-9ZHLKD65GM` web stream. MCP clients do not need the secret or any additional
setup.

MCP tool calls are never sent to analytics on `streamlit_testing`. Elsewhere, add
`?admin=true` to the server URL to opt out (for example
`https://eitz-habina-prod.up.railway.app/mcp?admin=true`). This is an analytics
opt-out, not authentication or access control. `admin=false` explicitly enables
collection for that MCP connection; invalid or repeated conflicting values
fail closed as opted out. The MCP setup page does not advertise a separate admin URL.

The server exposes read-only tools for entity discovery and details, source
search and text, numbers and units, places visited, family graphs, and
ancestor/descendant lines. Entity matches are suggestions, not identity
assertions. Search results contain summaries and source keys; full Hebrew or
English text is retrieved separately in bounded chunks. Results include
pagination information. Source summaries and number occurrences include a
`sefaria_url` when a supported source reference can be constructed. Server
instructions ask clients to list relevant sources with these links in research
answers, search words separately in English and Hebrew, and check both food and
plant entity types for food or plant queries. Client compliance depends on the
MCP client and its model. The studied-from graph and studiedFrom and
disagreedWith relationships are deliberately excluded everywhere, as are
symbols and unavailable source filters. Similarity text reorders structural
matches; it does not filter them.

## Tool reference

The MCP setup page includes a bilingual, collapsible overview of the research
flow and these tools, with their main inputs and outputs.

All list tools use `offset` (default `0`) and `limit` (default `20`, maximum
`50`) unless noted. Continue with the returned `next_offset`; a `null` value
means there are no more results. Tool arguments are JSON objects.

| Tool | Use | Key arguments and example |
|---|---|---|
| `find_entities` | Find or list people, places, nations, tribes, numbers, animals, foods, or plants. Approximate name matches are candidates. | `entity_type` required; optional `name`. People filters: `is_woman`, `is_non_jew`, `is_group`, `roles`, `time_periods`; place filter: `place_types`. Example: `{"entity_type":"people","name":"Rabbi Ami"}` |
| `get_entity` | Get details and paginated relationships for a person, place, nation, or tribe. | `entity_type` and `key` required. Example: `{"entity_type":"people","key":"<entity_key>"}` |
| `search_sources` | Find source summaries by entity/relationship keys and optional text or source filters. Text must be Hebrew or English, not a mixture. Text similarity ranks structural matches; it is not a text filter. | Optional `entity_keys`, `relationship_keys`, `text`, `match_all_entities`, `source_types` (`TN`, `BT`), and `passage_types`. Example: `{"entity_keys":["<entity_key>"],"text":"almond"}` |
| `get_source_text` | Retrieve a bounded chunk of a source in English or Hebrew. | Required `key`, `language` (`en` or `he`); optional `offset`, `max_characters` (default `5000`, maximum `10000`). Example: `{"key":"<source_key>","language":"en"}` |
| `search_number` | Find occurrences of a whole number greater than 1 or a nonzero fraction other than 1. | Required `value`. Example: `{"value":"7"}` |
| `list_units` | List number units, optionally filtered by part of a name. | Optional `name`. Example: `{"name":"days"}` |
| `search_unit` | Find number occurrences for an English unit name. | Required `unit`, preferably from `list_units`. Example: `{"unit":"days"}` |
| `places_visited` | Find recorded visits, births, or deaths for a person or place. | Required `key` and `entity_type` (`people` or `places`). Example: `{"key":"<entity_key>","entity_type":"people"}` |
| `family_tree` | Get a family graph around a person, including relationship keys for source searches. | Required `key`; optional `depth` (`1` or `2`). Example: `{"key":"<person_key>","depth":1}` |
| `lineage_candidates` | List people reachable from a person in an ancestor or descendant direction. | Required `start_key` and `direction` (`ancestors` or `descendants`). Example: `{"start_key":"<person_key>","direction":"ancestors"}` |
| `lineage` | Find one shortest recorded parent-child line between two people. | Required `start_key`, `target_key`, and `direction` (`ancestors` or `descendants`). Example: `{"start_key":"<person_key>","target_key":"<person_key>","direction":"ancestors"}` |

`get_source_text` uses character-based pagination instead of `limit`; its
`offset` defaults to `0`. Entity and relationship keys should come from tool
results rather than being guessed.

## Health endpoint and call audit

`GET /health` on the MCP (also forwarded by the Streamlit Cloud `McpRouter`; on Railway it is
reachable internally at `127.0.0.1:8502/health`) returns JSON with CPU/memory stats, uptime,
tools exposed and calls since start. It is read by `/system_monitor`. Every tool call is also
written to the capped Redis list `eitz:{DEPLOYMENT_SETUP}:mcp_calls` (last 100) with tool,
outcome, duration, clipped arguments and a pseudonymous session id (caller IP via
`X-Forwarded-For` + user agent, or `Mcp-Session-Id` when sent). See
[system_monitor](../frontend/system_monitor.md).

## Railway deployment

The Docker entrypoint runs Streamlit and the MCP server as separate processes,
behind nginx on Railway's `PORT`. `/mcp` is routed to MCP and the remaining
paths, including Streamlit's WebSocket, go to Streamlit. The existing public
hostname remains unchanged. This adds a second Python process and may require
more memory, especially for similarity indexes and the embedding model.

Set the Railway service variable `MCP_ENABLED=false` and deploy to run the
website without starting MCP. In this mode `/mcp` returns HTTP 503, and the MCP
setup page reports that the service is unavailable. Set `MCP_ENABLED=true` or
remove the variable to enable MCP again; it is enabled by default. Values other
than `true` and `false` fail startup. Disabling MCP does not disable the site's
own source search or remove its database and memory requirements.

Before deploying, create a MongoDB user with **read only** access to the
`Sources`, `Graphs`, and `Faiss` databases, including the GridFS collections.
Set `DEPLOYMENT_SETUP=railway_prod`, `DB_URI`, `DB_READ_ONLY_USERNAME` and
`DB_READ_ONLY_PASSWORD` in Railway. The URI must not embed credentials. For a test
deployment, use `streamlit_testing` and the corresponding `TEST_DB_*` reader settings
instead. Both app processes use the selected reader; `EITZ_DB_READ_ONLY=true` guards
application-managed writes and MCP startup but does not select credentials. MongoDB permissions, not
MCP tool annotations, enforce the read-only guarantee. Confirm the account
cannot insert, update, delete, or create indexes. Existing indexes must
already be present, since app startup deliberately does not create them.

Population scripts use the selected writer only when `EITZ_DB_READ_ONLY=false`, with
an additional production confirmation. To run MCP locally, configure the selected URI,
reader, `DEPLOYMENT_SETUP`, and `EITZ_DB_READ_ONLY=true`, then run `python research_mcp.py`; it listens on
`127.0.0.1:8502/mcp`.

The MCP validates the public host and allows requests with no Origin header
(as for server-to-server clients), or the site's own Origin. Browser-direct
cross-origin clients are not enabled. The server does not expose environment
variables, database credentials, raw backend errors, arbitrary Mongo queries,
or database write operations.

After deployment, verify the site and Streamlit WebSocket, MCP initialization
and tool discovery, a source search with both languages, fuzzy entity
disambiguation, a number search, a family graph and its supporting sources.
Also verify that the studied-from relationship types and symbols are rejected,
that the read-only account cannot write, and that concurrent similarity
searches fit the Railway memory and timeout limits.
