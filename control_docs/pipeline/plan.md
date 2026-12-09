# Plan: Sefaria Mishnah, Yerushalmi, Midrash and parashot

Status: research and proposal only, updated 2026-12-09. **Do not implement or
populate until the owner selects the Midrash works, versions, commentary
treatment, and key-migration policies below.** The accompanying
[`sefaria-version-inventory.md`](sefaria-version-inventory.md) is a snapshot,
not proof that an entire version is translated or that its license permits
redistribution. See the [version comparison](sefaria-version-comparison.md)
for the research, exclusions and provisional recommendations. Recheck live
responses before a run.

## What is proposed

* Mishnah: all 63 base tractates individually listed in the inventory.
* Yerushalmi: all 39 tractates individually listed in the inventory.
  Their versions endpoints each list both source and English editions,
  including Niddah; the translated-titles endpoint omits Niddah, so it is
  not a reliable exhaustive inventory. Coverage remains unverified. The
  original-language version includes Aramaic, not exclusively Hebrew.
* Midrash: only Sefaria's `Midrash > Aggadah` works, chosen from the inventory.
  Exclude `Midrash > Halakhah`, `Midrash > Modern Texts`, and modern
  compilations such as `Legends of the Jews` even if categorized as Aggadah.
  No Midrash titles have been approved yet. Include only selected works and
  bilingual segments; expose absent/partial translations in a report.
* Keep existing Tanakh/Bavli passage grouping. For new corpora, a "passage"
  is one lowest-level Sefaria segment (one Mishnah, one Yerushalmi segment,
  or one Midrash paragraph), not a whole chapter, sugya, halakhah, or inferred
  literary passage. Keep the two original HTML strings `[English, Hebrew]`.
* Add all approved Mishnah, Yerushalmi and Midrash works to `Books` with
  canonical, unique database names, Hebrew and English display names, source
  type, order and appropriate categories; add categories if necessary.
  `Books.get_by_db_name` currently has no source-type argument, so do not
  reuse the same database name for a Bavli, Mishnah or Yerushalmi tractate.
  `Pirkei Avot` and `Mishnah Ta'anit` are examples of canonical Sefaria
  titles that do not follow a mechanically uniform naming scheme.
* No selected translation is final yet. Pin exact title and language for each
  work; do not silently substitute Sefaria's current defaults or combine
  translations. The inventory includes per-title version names and licenses.

## Decisions required before implementation

Owner's response on 2026-12-09: Midrash selections and translation/
commentary preferences will be decided later. Exclude versions by authors
with the specified Conservative, Reform, pluralistic or secular backgrounds
when another version is actually available; retain an identified edition when
it is the only one available in that language, and retain unknowns rather
than guessing. This is not authorization to populate or redistribute.

1. Select Midrash titles from the inventory. It includes works without English
   for transparency; those cannot satisfy the bilingual requirement unless a
   suitable English version becomes available.
2. Select the English and Hebrew/source versions, including alternatives for
   works with several versions. A second version's catalog listing is not
   proof it supplies the same segments. Retain flagged editions in the
   exception report where needed and get explicit approval before combining
   versions. Preflight must report gaps and provenance; do not silently
   substitute or mix editions.
3. Decide whether to import Hebrew Kehati commentary, and where to store it.
   The existing two-string `SourceContent` has no commentary field. Don't
   concatenate commentary to base text or claim an English Kehati translation
   exists merely because an English Mishnah translation exists. See below.
4. Approve an explicit key migration and the representation of existing
   Tanakh passages that cross parasha boundaries. A key component supporting
   an ordered list, e.g. `Bereshit+Noach`, is proposed; alternatively split
   the passage, but that changes the existing passage breakdown. `0` means
   no determinable/applicable parasha. Never silently pick the first parasha.
5. For Midrash, confirm whether parasha means its **structural portion**
   (recommended) or every Torah portion cited. Sefaria's links can contain
   many citations, so a link alone is not proof of structural membership.
   Use `0` for an unmapped/non-Torah work and report it, rather than guess.
6. Confirm licensing and attribution per selected edition for this project's
   intended storage, display and redistribution. `Copyright`, `unknown`,
   missing license, and noncommercial terms require explicit review; API
   availability is not permission to republish.

### Selection guide

The [inventory](sefaria-version-inventory.md) identifies each retained
work and its cataloged versions. The [comparison](sefaria-version-comparison.md)
explains selection, provenance uncertainty, licenses, and coverage limitations.
The inventory lists 42 Aggadah candidates, of which 37 have cataloged
editions labeled both Hebrew and English. This does **not** establish that
the versions supply every segment. Select titles individually.

Preliminary consistency-oriented choices, not approved defaults:

* **Mishnah Hebrew:** the public-domain `Mishnah, ed. Romm, Vilna 1913` is
  preferable on license terms to CC-BY-NC `Torat Emet 357` if those
  restrictions are unsuitable. The live shape audit found the same five
  missing Bikkurim segments in both; neither is shape-complete across all 63.
* **Mishnah English:** `Sefaria Community Translation` is CC0 and listed on
  62, but only 39 of those indexes passed the shape-completeness check;
  exclude it as a single-version complete default. Davidson passed for all
  38 indexes where cataloged, but is CC-BY-NC and absent from the other 25.
  No audited English candidate provides a complete, license-cleared version
  across all 63 tractates.
* **Yerushalmi:** the matched Guggenheimer source edition and English
  translation are CC-BY and cataloged for all 39. The source passed 38/39
  indexes; the translation passed 35/39. Their precise gaps are listed in
  the comparison and must be reported rather than silently filled.
* **Midrash Rabbah:** `Midrash Rabbah -- TE` (CC-BY-NC) and `The Sefaria
  Midrash Rabbah, 2022` (CC-BY) are listed for all ten. Each passed 6/10
  indexes and both have the same 11 shape-listed gaps across four works.
  Confirm whether the Hebrew license is acceptable; see the comparison for
  exact refs and the limited alternatives.
* **Other Aggadah:** use work-specific editions after checking actual coverage,
  editorial origin and licenses. No single identified edition covers them all.
* **Kehati:** the base Mishnah edition is not its commentary. Commentary is
  separately indexed in Hebrew for 63 tractates; no English-labeled Kehati
  commentary was returned. Decide whether and how to store it.
* **Parasha and migration:** decide cross-portion representation, unresolved
  Midrash structural mappings, and approve a separate migration.

## API calls and exact fields

Use the [Sefaria API reference](https://developers.sefaria.org/reference);
requests are public and do not require a key. URL-encode each path reference
and each query value, and preserve repeated `version` parameters.

1. **Catalog**: `GET https://www.sefaria.org/api/index`. Traverse `contents`
   to leaves; use `title`, `heTitle`, `categories` and ordering to discover
   base works. Do not accidentally import commentary titles as base works.
   `GET /api/texts/translations/en` is a discovery aid, not a coverage proof.
2. **Versions**: `GET /api/texts/versions/{encoded-index-title}` once per
   selected title, and for each selected commentary. Record `versionTitle`,
   `actualLanguage` (not only the legacy `language`), `license`, `versionSource`,
   `versionNotes` and `firstSectionRef`. Catalog presence does not imply
   complete segment coverage; validate the actual arrays. Freeze selected
   version identifiers in a run manifest and verify the returned titles.
3. **Structure**: `GET /api/index/{encoded-index-title}` to read `schema`,
   `sectionNames`, `addressTypes`, `depth`, node titles and `alts`; and
   `GET /api/shape/{encoded-index-title}` for existing sections and complex
   nodes. Treat shape as structural guidance, not a translation completeness
   assertion. `GET /api/v2/raw/index/{encoded-index-title}` is useful when the
   raw `alt_structs`/schema needs inspection. Do not infer address formats
   from book names or assume all works have uniform depth.
4. **Text**: prefer
   `GET /api/v3/texts/{encoded-bottom-level-section-ref}` with query parameters
   `version=hebrew|<exact Hebrew versionTitle>` and
   `version=english|<exact English versionTitle>` (two separate parameters),
   `fill_in_missing_segments=0`, `return_format=default`. For example:

   ```text
   GET https://www.sefaria.org/api/v3/texts/Mishnah_Berakhot.1?version=hebrew%7CTorat%20Emet%20357&version=english%7CWilliam%20Davidson%20Edition%20-%20English&fill_in_missing_segments=0&return_format=default
   ```

   This is a tested example, **not an approved version selection**. Retrieve
   `versions[*].text`, `versionTitle`, `actualLanguage`, `license`, `ref`,
   `sections`, `toSections`, `sectionNames`, `addressTypes`, `textDepth`,
   `next` and `warnings`. Verify exact requested versions actually came back;
   v3 may return HTTP 200 with warnings or empty `versions`. A request above the
   bottom section resolves to the first bottom section; it is not a request for
   the complete book. Use actual index/shape and canonical response refs to
   enumerate sections; verify `next` cannot cross into another node/index.
   Zip by canonical segment position, not by dropping empty array elements.
   Reject unexpected nesting, duplicates, misaligned counts and missing text;
   list per-segment omissions separately from fetch/parse failures. For complex
   works, enumerate named nodes explicitly and retain each full node path in
   the section/key so two named nodes cannot collide.
   For each selected segment, inspect actual nonempty responses from every
   cataloged non-excluded version in that language, not just the preferred
   version, before calling an excluded edition the only available option.
   Also query the identified excluded editions in the comparison's exception
   ledger; report their exact segment refs, available alternatives and rights.
   If only an excluded edition exists, preserve it as a flagged exception for
   the owner's decision, rather than silently discarding it or mixing it into
   another edition. Distinguish an unavailable API response from an empty
   segment; neither a network error nor a licensing problem proves that no
   alternative text exists.
5. **Parasha source**: `GET /api/index/Genesis`, `/Exodus`, `/Leviticus`,
   `/Numbers`, `/Deuteronomy`. Their `alts.Parasha.nodes` supply `wholeRef`
   and primary `titles` in both languages; validate all 54 portions and
   inclusive verse ranges. `GET /api/terms/{encoded-parasha-name}` supplies
   `name`, bilingual `titles`, `scheme`, `order`, `ref` as an optional
   cross-check. The raw v2 response uses `alt_structs`, not `alts`, and
   may expose `sharedTitle` rather than expanded bilingual `titles`.
6. **Midrash mapping**: for a structurally named work such as
   `Midrash Tanchuma`, `GET /api/index/Midrash_Tanchuma` provides named,
   bilingual parasha nodes under `schema`; e.g. `Bereshit`. Fetch the actual
   node and section, e.g. `GET /api/v3/texts/Midrash_Tanchuma%2C%20Bereshit.1`
   with the selected repeated version parameters. Not all Midrashim have such
   nodes: `Bereshit Rabbah` has a chapter/paragraph schema, not a verified
   parasha map. For selected works, inspect their own schema and alternate
   structures, then produce an auditable work-specific mapping only where
   structural evidence supports it. If needed, investigate
   `GET /api/links/{encoded-segment-ref}?with_text=0&with_sheet_links=0`:
   `anchorRef`, `ref`, `index_title`, `type` and `category` describe linked
   sources, but may be multiple quotations or unrelated commentaries. Do not
   infer a unique parasha merely from a linked quotation; flag unknown and
   ambiguous cases for review.

Use timeouts, explicit HTTP/JSON/warning errors and bounded retries with
backoff for transient errors/429, honoring `Retry-After`. No fallback from an
exact version to a different edition. Save a reproducible manifest including
API date, selected versions/licenses, mapping, counts and failures.

## Parasha enum and source keys

`SourceClass` currently uses `TYPE_book_chapter_section`, calls `int()` on
the third part, and defaults it to `0`. It is not safely available for a
string without changing readers, validators, serialization and consumers.
The proposal is to rename it to `parasha` throughout, retaining `0` for
unknown/not applicable and storing canonical English names from the new
bilingual enum for known portions. Avoid underscores in book/portion/section
components or introduce an explicitly reversible encoding; validate `split`
and all existing key consumers. If approved, represent multiple portions
with `+` in canonical Torah order. Do not claim a unique value for a
cross-boundary passage. Keep complete individual node/segment addresses in
the section; examples (illustrative, subject to encoding tests):

```text
TN_Genesis_Bereshit_1:1-5
MS_Mishnah Berakhot_0_1:1
JT_Jerusalem Talmud Berakhot_0_1:1:1
MD_Midrash Tanchuma_Bereshit_Bereshit 1:1
```

Non-Torah Tanakh books have no weekly Torah-portion membership just because
they may appear as haftarot. For a Torah passage, determine all covered
parashot from its actual `ref_list` segment references, not solely the start
of a range; compare inclusive chapter/verse pairs. For existing DB documents
without that metadata, map only if the stored section/range unambiguously
determines membership; report the rest. Respect chapter-only and multi-chapter
refs and existing en/em dashes. Do not resegment existing TN passages without
the owner's approval.

Enum contents, in Torah order, from live `alts.Parasha` (English — Hebrew):

* Genesis: Bereshit — בראשית; Noach — נח; Lech Lecha — לך לך; Vayera — וירא;
  Chayei Sara — חיי שרה; Toldot — תולדות; Vayetzei — ויצא; Vayishlach — וישלח;
  Vayeshev — וישב; Miketz — מקץ; Vayigash — ויגש; Vayechi — ויחי.
* Exodus: Shemot — שמות; Vaera — וארא; Bo — בא; Beshalach — בשלח;
  Yitro — יתרו; Mishpatim — משפטים; Terumah — תרומה; Tetzaveh — תצוה;
  Ki Tisa — כי תשא; Vayakhel — ויקהל; Pekudei — פקודי.
* Leviticus: Vayikra — ויקרא; Tzav — צו; Shmini — שמיני; Tazria — תזריע;
  Metzora — מצורע; Achrei Mot — אחרי מות; Kedoshim — קדושים; Emor — אמור;
  Behar — בהר; Bechukotai — בחוקתי.
* Numbers: Bamidbar — במדבר; Nasso — נשא; Beha'alotcha — בהעלותך;
  Sh'lach — שלח; Korach — קרח; Chukat — חקת; Balak — בלק; Pinchas — פנחס;
  Matot — מטות; Masei — מסעי.
* Deuteronomy: Devarim — דברים; Vaetchanan — ואתחנן; Eikev — עקב;
  Re'eh — ראה; Shoftim — שופטים; Ki Teitzei — כי תצא; Ki Tavo — כי תבוא;
  Nitzavim — נצבים; Vayeilech — וילך; Ha'Azinu — האזינו;
  V'Zot HaBerachah — וזאת הברכה.

### Migration safety

Changing the key changes identity. Existing source insertion checks the whole
key and would otherwise duplicate existing TN documents. Inventory all
references, including `Sources.TN`, `Graphs.src_metadata`, relation/source
links, `NumberContext.source_keys`, entity identities, saved extraction
JSON/TXT filenames and content, FAISS/BM25 metadata, URLs and external saved
references. Produce a collision-checked old→new map and dry-run counts;
backup, quiesce writers, migrate all persisted references with a resumable
journal and verify referential integrity; rebuild affected search indexes
where needed. Plan rollback and compatibility for old keys/links before
apply. A one-document transaction does not make the entire migration atomic.
Never silently change or discard existing user data. Ask before running a
write or any migration.

## Kehati

Sefaria exposes a base Hebrew Mishnah edition named `Kehati Mishna; Jerusalem,
2016` for some works; it is not itself the separate explanatory commentary.
The commentary is under distinct indexes such as
`Kehati on Mishnah Berakhot`, with Hebrew version `Kehati Commentary;
Jerusalem, 2016`, marked `Copyright`. A live v3 call to
`/api/v3/texts/Kehati_on_Mishnah_Berakhot.1.1?version=hebrew%7CKehati%20Commentary%3B%20Jerusalem%2C%202016`
returns a list of commentary segments for that single Mishnah. Check the
inventory for each tractate's actual language/version availability; an
English base translation such as Kulp or Davidson is not English Kehati.
If commentary is approved, design an explicit separately attributed model,
preserve the one-to-many commentary references and license metadata, and
handle unequal Hebrew/English commentary availability rather than stuffing
it into the base text fields.

## Implementation and verification sequence (future session)

1. Get the decisions above; rerun catalog/version discovery; produce a
   per-title pinned selection and segment-level bilingual coverage report.
2. Implement/test source-aware book registry, categories, canonical refs,
   source key/parasha parsing and 54-name enum. `JT` currently dispatches to
   Bavli-style folio sorting, but actual Yerushalmi primary refs are
   chapter:halakhah:segment; fix sorting and Sefaria URL construction for
   each selected schema without regressing TN/BT.
3. Build read-only dry-run and approved TN key migration with complete
   cross-reference/index handling and rollback as above. Preserve legacy key
   reads during migration as needed.
4. Fetch per bottom-level section, cache within the run, align and validate
   segments, then insert through existing collection conventions. New `MS`,
   `JT`, `MD` collections exist, but `SourceType.available` is false: enable
   only when the corresponding UI/backend paths are ready and approved.
   Make writes idempotent and detect version/key conflicts rather than treating
   an existing key as proof it contains the selected edition.
5. Use modest bounded concurrency for independent network requests only after
   correctness is established; deterministic ordering and controlled writes,
   no parallel mutation of the same key. Resume from a manifest/checkpoint;
   distinguish partial success, missing translations and API failures.
6. Test sample simple and complex indexes; a named Tanchuma node; individual
   Mishnah and Yerushalmi three-level refs; missing Hebrew/English, mismatch,
   200-with-warning, retries and resume; version pinning, parasha inclusive
   boundaries, non-Torah and cross-parasha cases, old/new key compatibility,
   migration collision and reference integrity; relevant existing TN/BT tests.
   Dry-run before any approved limited write, compare exact API/output counts,
   then run the agreed scope. Update source-content and pipeline docs.

Reference: [v3 Texts](https://developers.sefaria.org/reference/get-v3-texts),
[Versions](https://developers.sefaria.org/reference/get-versions),
[Index metadata](https://developers.sefaria.org/reference/get-index-by-title),
[Shape](https://developers.sefaria.org/reference/get-shape),
[Terms](https://developers.sefaria.org/reference/get-terms),
[Links](https://developers.sefaria.org/reference/get-links).
