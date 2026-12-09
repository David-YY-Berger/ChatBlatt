# System monitor (`/system_monitor`)

A public, read-only operations dashboard inside the regular Streamlit app. It shows live
health of the web app, the MCP server and Redis, plus the audit of recent UI actions and MCP
tool calls. It is **not** linked from any menu; open `{site}/system_monitor` directly.

Runs unchanged on every deployment: `railway_prod`, `streamlit_prod`, `streamlit_testing`.

## What the page shows

| Section | Source |
|---|---|
| Header pills (Web / MCP / Redis online) | Computed on each ping |
| Web app server: CPU %, memory %, disk %, process memory/CPU, threads, uptime, swap, load average, host, Python | `psutil` in the web process (`backend/monitoring/system_stats.py`); inside a container the memory gauge uses the cgroup limit |
| MCP server: the same gauges plus response time, tools exposed, calls since start | HTTP `GET /health` on the MCP (`backend/monitoring/mcp_probe.py`) |
| Redis audit store: state, key prefix, latency, memory, rows used / cap | `INFO` / `LLEN` |
| User actions (last 30), collapsible rows | Redis list `eitz:{setup}:actions` |
| MCP calls (last 100), grouped by AI session, collapsible sessions and calls, 6 sessions per page | Redis list `eitz:{setup}:mcp_calls` |

The MCP being down is a normal state: the MCP card turns red ("MCP server is offline") and
everything else keeps working.

### Ping modes

- **Manual** (default): "Ping now" refreshes everything once.
- **Auto**: the toggle runs a Streamlit fragment with `run_every=10`. The timer lives in the
  browser session, so closing the tab ends the session and stops pinging. No server-side
  background job exists. "Ping now" is disabled while auto is on.

## Architecture

```
frontend/pages/system_monitor.py        page + ping modes + pagination
frontend/pages/system_monitor_view.py   HTML builders (all dynamic text escaped)
frontend/assets/system_monitor.css      dark theme
backend/monitoring/
  models.py        ActionEvent, McpCallEvent (JSON helpers, value clipping)
  config.py        caps, Redis URL and key names per DEPLOYMENT_SETUP
  store.py         CappedListStore (interface), RedisCappedListStore, RedisConnection
  audit.py         AuditLog[T] + BackgroundWriter (async, never blocks or raises)
  system_stats.py  SystemSnapshot via psutil
  mcp_probe.py     health URL + probe
  mcp_sessions.py  caller identification + session grouping
  dashboard.py     one parallel "ping" -> DashboardData
```

`frontend/app.py` resolves navigation first; for `system_monitor` it renders only the page
(no header, menus, footer, analytics component) and returns.

## Redis

Redis (Upstash REST API or Redis protocol URL) is used only for these two capped lists. Each write is
`LPUSH` + `LTRIM` in one transaction, so the oldest rows are discarded automatically:

| Key | Cap |
|---|---|
| `eitz:{DEPLOYMENT_SETUP}:actions` | 30 |
| `eitz:{DEPLOYMENT_SETUP}:mcp_calls` | 100 |

`{DEPLOYMENT_SETUP}` is `railway_prod`, `streamlit_prod` or `streamlit_testing`, so the three
setups never mix even when they share one free Redis database.

### Configuration

| Variable | Meaning |
|---|---|
| `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | Shared Upstash REST endpoint and write-capable token |
| `UPSTASH_REDIS_REST_URL_<SETUP>`, `UPSTASH_REDIS_REST_TOKEN_<SETUP>` | Optional setup-specific REST credential pair; takes precedence over the shared pair |
| `REDIS_URL` | Optional legacy Redis-protocol connection URL (`rediss://default:<password>@<host>:6379`) |
| `REDIS_URL_<SETUP>` | Optional setup-specific legacy Redis URL; takes precedence over the shared URL |
| `MCP_HEALTH_URL` | Optional override of the probed MCP health URL |

Set them as Railway variables and Streamlit Cloud secrets (web app **and** the separate MCP
app, because both write). Never commit them. For the shared Upstash database, configure
`DEPLOYMENT_SETUP` correctly on each app. The monitor code restricts its audit reads and
writes to that setup's `eitz:<setup>:` key namespace. This is **logical separation only**:
any deployment holding the shared Upstash token can still access every key in the database.
For a true security boundary, use separate databases and credentials (or provider-enforced
per-key permissions).

If no credentials are configured, or Redis is down, **nothing fails**: writes are dropped
silently (one warning is logged), and the monitor shows "Redis not configured/unreachable".

### Upstash setup (when you create the account)

1. Create a Redis database at Upstash.
2. Copy its HTTPS REST URL and write-capable token.
3. Add `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` to: Railway variables, the
   Streamlit prod app secrets, the Streamlit testing app secrets, and the Streamlit
   prod/testing MCP app secrets.
4. Open `/system_monitor` on each deployment and check Redis shows "connected" and the
   key prefix of that setup.

## What is stored

**User action** (`ActionEvent`): action name, language, page path, the same parameters sent to
Google Analytics (clipped), a random 8-character per-browser-session id, an `admin` flag,
timestamp. Everything is logged on all setups, including the testing site and `admin=true`
sessions (the latter are tagged). Page views are logged too (`page_view`).

**MCP call** (`McpCallEvent`): tool name, outcome, duration, arguments (clipped), client label
and user agent, request id, `admin` flag, timestamp, session id.

Privacy: no raw IP address is stored; client and session ids are truncated unsalted SHA-256
hashes (they cannot be read back directly, but a hash of an IPv4 address could be brute-forced,
so treat them as pseudonymous, not anonymous). Do not add personal data to event params.

### MCP session grouping

The MCP runs `stateless_http=True`, so the protocol has no session id. `identify_caller`
uses, in order: the `Mcp-Session-Id` header (if a client sends one), else a hash of
`X-Forwarded-For` (first hop; nginx forwards it on Railway) + `User-Agent`. Calls from the
same session id more than 30 minutes apart start a new session block.

## Known limitations

- The PDF download button is a client-only GA event and is not written to Redis.
- Requests rejected by input validation before the tool body runs are not logged.
- Several users behind one IP with the same user agent share an MCP session block.
- The monitor is intentionally public: it exposes resource figures and recent (clipped) actions.

## Tests

`frontend/tests/test_system_monitor.py` covers the cap, key separation, URL precedence,
caller identification, session grouping and HTML escaping. Local manual check: run a fake or
real Redis, set `REDIS_URL`, start the app and MCP, and open `/system_monitor`.
