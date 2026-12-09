# Frontend metrics (GA4)

The Streamlit app sends browser-side events to GA4 using the web measurement ID
`G-9ZHLKD65GM` (web stream ID `16319805930`). The stream ID is an identifier in
the Google Analytics administration UI, not a credential and not part of event
requests. MCP tool events are also sent server-side through the GA4 Measurement
Protocol when `GA4_API_SECRET` is configured; see
[MCP GA4 metrics](../app/mcp.md#ga4-mcp-metrics). Browser event production lives
in `frontend/metrics.py` and `frontend/components/metrics_client/`; MCP event
production lives in `research_mcp.py`.

For the exact GA4 screens, custom-dimension names, and verification steps, use
the [Google Analytics setup checklist](google_analytics_setup.md).

## Configuration and deployment

- The canonical app URL is `BASE_URL` in `system_common/UrlPaths.py`, derived from
  the `DEPLOYMENT_SETUP` system variable (`system_common/DeploymentSetup.py`; see
  [deployment setups](../devops/01-environments.md#deployment-setups)). It controls
  generated links and the only origin on which the analytics component sends
  events. `EITZ_HABINA_BASE_URL` is no longer used.
- Analytics is permanently disabled when `DEPLOYMENT_SETUP=streamlit_testing`,
  even if `admin=false` is in the URL: the GA tag never loads and neither app
  events nor MCP tool events are sent. The shared UI shows a testing banner.
- Set `GA4_MEASUREMENT_ID` to override the default ID. An invalid ID disables
  tracking and is reported in the browser console.
- Create a Measurement Protocol API secret for the web stream and set the
  Railway variable `GA4_API_SECRET` to enable MCP tool events. Keep the secret
  server-side; MCP users do not need it. The MCP sends aggregate tool name,
  success/failure, and duration only, using one synthetic server client ID.
  MCP calls made through `/mcp?admin=true` are excluded; see
  [MCP GA4 metrics](../app/mcp.md#ga4-mcp-metrics).
- In GA4 Admin, select the web stream above and **disable enhanced measurement**,
  especially automatic page changes, site search and file downloads. The app
  sends these events itself. Disable any other Google tag or integration on the
  site: it could duplicate events, bypass the admin opt-out, or send unsanitized
  data. The tag is configured with `send_page_view: false` and Google signals
  disabled. The app does not configure the GA property remotely.
- Register the desired event-scoped custom dimensions in GA4 Admin (for example
  `app_language`, `came_from`, `search_type`, `text_similarity_used`,
  `entity_type`, `entity_id`, `entity_name`, `entity_types`, `entity_ids`,
  `entity_names`, `passage_types`, `source_types`, `tree_type`,
  `relationship_filter_used`, and `download_type`). GA4 standard-property
  quotas limit how many dimensions can be registered; prioritize the reports
  you need. `page_location` and the standard `file_download` event are built in.
  Custom fields can also be inspected in DebugView or explored after registration.
- Evaluate applicable cookie/consent requirements for your deployment. This
  implementation does not provide a consent banner or consent-mode integration.

## Admin opt-out

Open `https://eitz-habina-prod.up.railway.app/?admin=true` before starting an admin session.
The app propagates `admin=true` or `admin=false` through its navigation, search
URL rewrites, home link, and relationship-source links. The browser remembers
the setting in **sessionStorage for this tab**, including a reload or a
same-origin navigation that omitted the parameter; it restores the parameter
to the URL. `admin=false` explicitly re-enables tracking in that tab. A fresh
tab without an admin URL has its own setting. Invalid or repeated conflicting
values fail closed as `admin=true`. This is an analytics exclusion, **not**
authentication or access control.
The shared UI displays an admin-mode banner while this opt-out is active.

When opted out, the Python event queue is suppressed where the setting is known;
the browser independently checks both the URL and stored setting before loading
the tag or sending each event. No GA tag is loaded in a fresh opted-out page.
If the setting changes after a tag was loaded, the GA disable flag is set before
subsequent events. Blocking session storage or otherwise preventing the opt-out
check disables tracking and reports the error in the browser console.

## Events

Every app-produced event includes `app_language` (`en` or `he`) and a sanitized
`page_location`. Events are best-effort: a blocked tag, network error, browser
shutdown, or navigation before delivery can lose events. There is no retry
queue or delivery guarantee.

| Event | When | Additional parameters |
|---|---|---|
| `page_view` | Initial page and each distinct browser URL, including search-URL changes. Ordinary Streamlit reruns do not add views. | `came_from` when known: previous app path and a recognized control (including a Home Trees card or one of the four Trees landing cards), or a recognized origin hint for links opened in a new tab. Direct visits normally have no `came_from`. |
| `app_search` | Source, number, unit, entity and tree searches, including searches executed from supported shared URLs. Pagination is not another search. | `search_type`; source searches: `search_id`, `text_similarity_used` (0/1), `passage_types`, `source_types`, `entity_types`, `entity_ids`, `entity_names`, `relationship_filter_used` (0/1); number: `number_value`; unit: `unit_name`; entity: `entity_types`, `entity_ids`, `entity_names`; tree: `tree_type`, `entity_type`, `entity_id`, `entity_name`. |
| `search_entity_filter` | Once per selected entity option in a source search. | `search_id` joins this to its `app_search`; `entity_type`, `entity_id` and canonical English `entity_name` identify the selection even when the summary lists are truncated. |
| `file_download` | The source-results PDF download button is clicked. | `file_type=pdf`, `download_type=source_results`. This records a click, not proof that the PDF was saved. |
| `mcp_tool_call` | An MCP tool function completes or raises an error. | `tool_name`, `outcome` (`success` or `failure`), and `duration_ms`. Uses one synthetic MCP server client ID; MCP arguments and user identities are not sent. |

Descendants' person and source-search icon links open a new tab. The destination
page view has `came_from=descendants_entity_search` or
`came_from=descendants_source_search`; the destination records its normal
entity or source `app_search`. Admin and language are carried in the links.

Entity IDs and names come from the app's selected database options; grouped
number options represent the selected option, not every underlying database ID.
Places Visited records `tree_type=places_visited` and `entity_type=person` or
`place` when Go is pressed, using the selected entity's ID and English name.
Switching modes or languages and ordinary reruns do not record a search.
Selecting the second person on Descendants records one tree `app_search`:
`tree_type` is `descendants` or `ancestors`, singular entity fields identify
the starting person, and `entity_ids` / `entity_names` contain both selected
people in selection order. Language changes and ordinary reruns do not record
another search. A complete shared Descendants URL records the same search once
when opened or when its selection changes.
Relationship search is recorded as a boolean; arbitrary relationship IDs and
labels from incoming URLs are not sent. Text fields are capped at 100 characters
to respect GA4 parameter limits, so comma-separated summary lists can be
truncated. Entity-filter events retain individual selections. Searches initiated
by buttons are recorded even if the same URL is searched again; a page view
requires a URL change.

## Privacy and URL handling

GA4 prohibits sending URLs or search input containing personally identifiable
information. Consequently, the app does **not** send a literal full URL:
`page_location` includes the actual origin and known page path, plus only a
strictly numeric number/fraction search, when applicable. It removes free text,
entity and relationship query parameters, `admin`, unknown parameters, and URL
fragments. Source text is represented solely by `text_similarity_used`; it is
never sent as an event field. Validated filter metadata is sent separately as
described above. The referrer sent to GA is reduced to an origin, without its
path or query; if unavailable it is the app origin. This sacrifices detailed
referrer information for privacy. Recognized `via` values are non-sensitive
navigation hints for links that open a new tab and are not included in
`page_location`.

GA4 also collects its usual automatic information independently of these custom
fields; consult Google's property settings and privacy documentation. Analytics
is intended to measure application usage, not to capture personal search text.
Entity names are public database content, not the visitor's identity.

## Redis action audit

Independently of GA4, `metrics.record()` also writes every action to the capped Redis list
shown on `/system_monitor` (last 30; page views too). Unlike GA4 this includes the testing
site and `admin=true` sessions (tagged `admin`). It is fail-silent when Redis is not
configured. Details, key names and privacy: [system_monitor.md](system_monitor.md).

## Verification

Run the frontend regression tests from the project root:

```powershell
.\venv\Scripts\python.exe -m unittest frontend.tests.test_metrics frontend.tests.test_research_mcp frontend.tests.test_navigation_menu frontend.tests.test_selector_fragments frontend.tests.test_source_search_pdf frontend.tests.test_entity_relationships
node --test frontend\tests\test_metrics_client.js
```

For browser testing without sending real data, run
`frontend/tests/metrics_fixture.py` with Streamlit, set `DEPLOYMENT_SETUP`
to its localhost origin, and intercept the `googletagmanager.com` script.
Check the iframe's `dataLayer`: normal navigation, search, and PDF clicks should
emit the events above; the entered free text must not appear. Repeat with
`?admin=true`: navigation and reload must retain the setting and the Google tag
must not be loaded. A real GA4 DebugView check on the deployed property is still
needed after deployment and GA4 configuration.
