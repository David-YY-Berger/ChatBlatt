# Control Docs — index

Living reference docs for Copilot (and humans) working on this repo. Each file is scoped,
succinct, and kept up to date — prefer editing an existing doc over adding a new one or
piling on bullet points. See `.github/copilot-instructions.md` for the standing rules that
govern how these docs get used and maintained.

## Program architecture
| Doc | Covers |
|---|---|
| [`program_overview.md`](program_overview.md) | End-to-end map of the data pipeline, persisted data, website/backend request flow, MCP interface, and operational boundaries. |
| [`devops/README.md`](devops/README.md) | Modular, free-first DevOps learning and implementation roadmap for the app. |

## Data model
| Doc | Covers |
|---|---|
| [`data_model/entities_and_relationships.md`](data_model/entities_and_relationships.md) | Entity base schema, transient fields, RelType directions, identity/dedup philosophy, DB write helpers. Indexes the per-entity docs below. |
| [`data_model/entities/person.md`](data_model/entities/person.md) | `EPerson` fields, identity (no disambiguation at the Entity layer), `insert_entity` rule |
| [`data_model/entities/place.md`](data_model/entities/place.md) | `EPlace` fields, extraction-time exact-match filter |
| [`data_model/entities/tribe_of_israel.md`](data_model/entities/tribe_of_israel.md) | `ETribeOfIsrael` fixed 13-tribe list, auto-overlap with Person |
| [`data_model/entities/nation.md`](data_model/entities/nation.md) | `ENation` demonym conversion, generic-word filter |
| [`data_model/entities/symbol.md`](data_model/entities/symbol.md) | `ESymbol` fields, mutual exclusion with Animal/Food/Plant |
| [`data_model/entities/number.md`](data_model/entities/number.md) | `ENumber` fields, identity (value+category+unit), deterministic exclusions (verse-unit, value 0/1) |
| [`data_model/entities/animal.md`](data_model/entities/animal.md) | `EAnimal` fields, `spokeWith`-only relationship |
| [`data_model/entities/food.md`](data_model/entities/food.md) | `EFood` fields, overlap with Animal/Plant |
| [`data_model/entities/plant.md`](data_model/entities/plant.md) | `EPlant` fields, overlap with Food |
| [`data_model/source_content.md`](data_model/source_content.md) | `SourceContent` doc shape (`content` = [EN html, HEB html]), legacy 3rd clean-EN element, trim script |
| [`data_model/db_and_collections.md`](data_model/db_and_collections.md) | Mongo collections, `DBapiMongoDB` mixins, transactions, key API methods |

## Population pipeline
| Doc | Covers |
|---|---|
| [`pipeline/population_pipeline_overview.md`](pipeline/population_pipeline_overview.md) | Populator scripts, run order, two-phase LLM scaffold, idempotency conventions |
| [`pipeline/entity_pipeline_runner.md`](pipeline/entity_pipeline_runner.md) | `EntityPipelineRunner` - run entity-rel-graph/enrichment across many books from one place, `Step`/`Stage`, multi-book DB connection handling, recommended large-run workflow |
| [`pipeline/entity_prepopulation.md`](pipeline/entity_prepopulation.md) | Pre-populating well-known ambiguous people (`DBPrePopulateAmbiguosEntitys`) |
| [`pipeline/merge_entities.md`](pipeline/merge_entities.md) | `DBPopulateMergeEntities` CSV merge behaviour (detailed) + `merge_scripts/` candidate finders (prefix / same-name review .md files with merge/dont-merge checkboxes, re-run-safe), and `DBApplyMergeDecisions` (merge by key) |
| [`pipeline/merge_workflow.md`](pipeline/merge_workflow.md) | **Runbook**: how to identify, review (tick), and apply person merges, with settings and re-run behaviour |
| [`pipeline/person_disambiguation.md`](pipeline/person_disambiguation.md) | How a same-named Person mention is routed to the right DB entity |
| [`pipeline/entity_ignore_filter.md`](pipeline/entity_ignore_filter.md) | Non-proper-noun filter for extracted Person/Place names |
| [`pipeline/llm_context_caching.md`](pipeline/llm_context_caching.md) | Gemini explicit context caching in `EntityRelGraphCaller`/`EntityEnrichmentCaller` - mechanism, lifecycle, cost, dependency tradeoff, 1024-token cache minimum |
| [`pipeline/maintenance_scripts.md`](pipeline/maintenance_scripts.md) | Inventory of one-time scripts, their actual entry-point defaults, effects, and recovery precautions |

## Conventions
| Doc | Covers |
|---|---|
| [`conventions/paths.md`](conventions/paths.md) | Every path lives in `backend/common/Paths.py` - check/add there, never hardcode |
| [`conventions/safety_and_testing.md`](conventions/safety_and_testing.md) | Database target, write safeguards, backups, and isolated testing |
| [`testing/README.md`](testing/README.md) | Test map, safe focused examples, and live/destructive test warnings |

## App, frontend, and search
| Doc | Covers |
|---|---|
| [`frontend/overview.md`](frontend/overview.md) | Shared UI, desktop/mobile menus, page entry points, translations and RTL |
| [`frontend/urls.md`](frontend/urls.md) | Page routes, query parameters, navigation and shareable searches |
| [`frontend/metrics.md`](frontend/metrics.md) | Browser and MCP analytics, opt-out and privacy |
| [`frontend/system_monitor.md`](frontend/system_monitor.md) | Public `/system_monitor` dashboard, Redis audit of UI actions and MCP calls |
| [`search/faiss_bm25.md`](search/faiss_bm25.md) | Semantic (FAISS) + lexical (BM25) search indexes |
| [`search/source_search.md`](search/source_search.md) | Source-search query flow: source-type / passage-type / entity filters, re-ranking |
| [`app/controllers.md`](app/controllers.md) | Backend controllers that serve the frontend |
| [`app/mcp.md`](app/mcp.md) | MCP tools, deployment, access and analytics |

## Hidden tools (unlisted, not part of the product)
| Doc | Covers |
|---|---|
| [`hidden_tools/download_sources_md.md`](hidden_tools/download_sources_md.md) | `/download_sources_md`: standalone Mishnah (Hebrew + English + Kehati) Markdown export page and script |

## Maintenance rule
After *any* code change — including ad hoc fixes made mid-task, not just planned feature
work — check this index for a doc that covers the touched area and update it in place
(fix/restructure existing content rather than appending). Also assess whether MCP behavior
or contracts, or metrics events, fields, and collections are affected; update each affected
surface in the same change so docs, implementation, and collections stay in sync. This is
part of finishing every change, not an optional follow-up. Only add a new file when nothing
existing fits, and list it here. If a doc grows unfocused, split or re-outline it.
