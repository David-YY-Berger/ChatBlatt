# Sefaria versions: comparison and provisional choices

Research snapshot: 2026-12-09. Companion to [plan](plan.md) and
[per-work inventory](sefaria-version-inventory.md). This is a decision aid,
not an authorization to populate the database. Counts below are **indexes
with version records**, not counts of complete books or usable passages.

## Selection policy and evidence

The owner asked to remove editions written by people who are Conservative,
Reform, pluralistic, secular, etc., but to retain an edition if the author
is unknown, or if it is the only available edition in that language.
Apply this preference to authorship, not an assumed belief inferred from a
publisher, education, academic career or a version name. The investigation
below is **not a comprehensive authorship audit** of every catalog entry.
Unverified entries remain candidates, not certifications.

* **Removed from normal Mishnah choices:** `Mishnah Yomit by Dr. Joshua
  Kulp` (CC-BY), listed for all 63 tractates. Sefaria's
  [author biography](https://www.sefaria.org/api/topics/joshua-kulp)
  identifies him as founder and head of the Conservative Yeshiva and author
  of Mishnah Yomit. The [edition metadata](https://www.sefaria.org/api/texts/versions/Mishnah%20Sheviit)
  directly names him and links the edition to that yeshiva.
  Keep the exact edition name in this **exception ledger**: if preflight
  finds passages with no other usable English, report them for the owner's
  decision rather than silently discarding the only edition or importing it.
  A metadata listing for a different version is not a segment-level
  alternative. Kulp is not an approved fallback without explicit approval.
* `Mishna Yomit` on Mishnah Terumot has unknown author in the
  [metadata](https://www.sefaria.org/api/texts/versions/Mishnah%20Terumot),
  but its `versionSource` points to the Conservative Yeshiva's Mishnah Yomit
  site. A chapter sample differs from the named Kulp edition; that does not
  establish a different author. It remains in the inventory under the
  owner's unknowns rule, **flagged for provenance review**, not recommended
  as an independent replacement without investigating.
* `From Joshua Kulp source sheet` names a sheet source, not a confirmed
  translator; `JTS` and `Rabbi Mordechai Silverstein` similarly have
  institutional source links but the catalog does not establish who wrote
  the translation. Retained as unknown pending evidence. Do not equate
  possession or publication of a translation with authorship.
* `Legends of the Jews`, a 1909 modern compilation rather than a classical
  Midrash text, was removed from the Midrash scope although Sefaria classifies
  it as Aggadah. Sefaria also identifies its author Louis Ginzberg as a
  [leading figure in the Conservative movement](https://www.sefaria.org/api/topics/louis-ginzberg).
  Its English source edition is therefore not a regular option either;
  it has no cataloged Hebrew edition and is outside this import scope.

The 14 Mishnah tractates with exactly one cataloged non-Kulp English
alternative were checked chapter by chapter against `Torat Emet 357`.
For Sheviit, Maasrot, Maaser Sheni, Challah, Middot, Kelim, Oholot, Negaim,
Tahorot, Mikvaot, Makhshirin, Zavim and Tevul Yom, each returned Hebrew
segment had a nonempty `Sefaria Community Translation` segment; for Yadayim
the same was true of `Eighteen Treatises from the Mishna`. No Hebrew segment
in these 14 required the Kulp edition as the only English in this check.
This tests nonempty aligned segments, not quality, authorship, source accuracy,
or other versions and tractates. Community and Kulp chapter texts differed
in samples from Sheviit and Kelim, but this does not prove the provenance of
each community segment. Repeat the check live for every selected work and
language, and record all exceptions. The other 49 tractates have **not**
been checked this way; this Kulp-exception comparison is separate from the
broader candidate completeness audit below.

## Mishnah: Hebrew/source text

All four editions below have records for all 63 tractates. Wording,
punctuation, vocalization and presentation may differ; compare representative
passages before choosing, especially when matching a commentary.

| Edition | Character and tradeoff | Reported license |
|---|---|---|
| `Torat Emet 357` | Digital Hebrew base text; sampled Berakhot differs in presentation and length from the other editions. The shape audit found the same Bikkurim gaps as Romm; see below. | CC-BY-NC |
| `Mishnah, ed. Romm, Vilna 1913` | Historical Vilna printed edition; a consistent public-domain alternative if its textual form is preferred. | Public Domain |
| `Mishnah based on the Kaufmann manuscript, edited by Dan Be'eri` | Manuscript-based textual tradition, not simply the Vilna printing. Sample differs in text/presentation. | PD or unknown depending on index; check individually |
| `Kehati Mishna; Jerusalem, 2016` | Kehati-associated **base text**; distinct from the separate commentary. | Copyright |

**Recommendation:** prefer the public-domain Romm edition if the
CC-BY-NC restriction on Torat Emet is unsuitable. The shape audit found the
same five missing Bikkurim segments in both versions, so neither passes the
strict completeness check across all 63 tractates. An edition title's
appearance in 63 indexes does not prove segment-level completeness.

## Mishnah: English

| Edition | Index records | What distinguishes it |
|---|---:|---|
| `Sefaria Community Translation` | 62/63 | Largest surviving common *label*, but contributions and origin may vary by segment; no single consistent translator is established. Some entries are sparse. CC0 in the Mishnah metadata. |
| `William Davidson Edition - English` | 38/63 | Koren/Steinsaltz English, with explanatory material integrated into the text; HTML formatting appears in samples. Sefaria metadata reports CC-BY-NC. |
| `The Mishna with Obadiah Bartenura by Rabbi Shraga Silverstein` | 29/63 | Bartenura-related translation; sampled text has substantial bracketed explanation. CC-BY. It is not Kehati. |
| `Open Mishnah` | 24/63 | Wikisource-based collaborative translation; the [source project](https://en.wikisource.org/wiki/Translation:Mishnah) itself identifies it as incomplete. CC-BY-SA. |
| `Eighteen Treatises from the Mishna` | 12/63 | Older Sola/Raphall English translation; Sefaria reports Public Domain. Other similarly named catalog versions are separate exact titles and may have different coverage. |

For `Mishnah Berakhot 1:1`, sampled Davidson and Silverstein versions were
much longer than Open Mishnah and contained explanatory additions. This is
one example, not a judgment of accuracy or complete coverage. The
[Berakhot versions metadata](https://www.sefaria.org/api/texts/versions/Mishnah%20Berakhot)
identifies Davidson's Steinsaltz commentary and the other editions.

**Recommendation:** Davidson is shape-complete in all 38 tractates where it
is cataloged, but has CC-BY-NC terms and is absent from the other 25. The
Community Translation is CC0 but is shape-complete in only 39 of 62
returned indexes and has 954 missing segments. Do not use it as a
single-version English default. For Yadayim, which lacks a returned
Community Translation, the older Sola/Raphall edition was nonempty in the
14-tractate audit. Choose alternatives tractate by tractate only after
checking actual segment coverage, authorship/provenance and license; do not
silently mix passages or authors. Silverstein remains a candidate when
Bartenura-oriented explanation is desired, but its full segment coverage
was not audited here.

### Kehati

`Kehati Commentary; Jerusalem, 2016` is separately indexed in Hebrew for
all 63 tractates; no English-labeled version was returned for those indexes.
The metadata says Copyright. `Kehati Mishna; Jerusalem, 2016` above is the
base edition, not the commentary itself. No English Kehati commentary has
been established by this survey: Davidson and Silverstein are different
works, not English Kehati. Ask for the owner's commentary choice and
resolve rights and segment alignment before import.

## Yerushalmi

The 39 base indexes all list the paired Guggenheimer editions:
`The Jerusalem Talmud, edition by Heinrich W. Guggenheimer. Berlin, De
Gruyter, 1999-2015` (Hebrew/source) and `The Jerusalem Talmud, translation
and commentary by Heinrich W. Guggenheimer. Berlin, De Gruyter, 1999-2015`
(English). Both report CC-BY. A Berakhot 1:1 sample returned 38 segments
in each; the English includes extensive HTML footnotes. The source is not
necessarily entirely Hebrew: Yerushalmi contains Aramaic.

`Mechon-Mamre` and `Venice Edition` are alternative source versions, each
listed on all 39, with license `unknown`; presentation and textual tradition
can differ. Community English appears on 18 indexes and may be incomplete.
Some apparently English-labeled records have non-English names and must be
checked in actual text.

**Recommendation:** if partial coverage is acceptable, the paired
Guggenheimer editions remain the broadest matched catalog candidate. His
[Sefaria biography](https://www.sefaria.org/api/topics/heinrich-guggenheimer)
describes scholarship, not religious affiliation; the background is unknown,
not certified. The shape audit found the source complete in 38/39 tractates
and the English complete in 35/39, with shared Niddah gaps and three
English-only omissions. Approve treatment of commentary/footnotes and report
the exact gaps before a run; do not silently substitute another edition.

## Aggadic Midrash

Only the 42 retained Aggadah-category indexes in the inventory are choices;
they include some compilations. Thirty-seven have catalog records labeled
both Hebrew and English; this does not establish full bilingual coverage.
Five have no English-labeled catalog version: Midrash Lekach Tov on
Ecclesiastes, Midrash Lekach Tov on Ruth, Midrash Shmuel, Midrash
Yelamdenu (Selections from Yalkut Talmud Torah), and Sifrei Aggadah on Esther.
Do not import those as bilingual without finding a compatible translation.

* **Ten Rabbah works:** `Midrash Rabbah -- TE` (Hebrew, CC-BY-NC) and
  `The Sefaria Midrash Rabbah, 2022` (English, CC-BY) are listed on all ten.
  This pair has the broadest consistent catalog coverage across Rabbah, but
  is not shape-complete across all ten. Check translators/editors per index;
  for example the [Bereshit metadata](https://www.sefaria.org/api/texts/versions/Bereshit%20Rabbah)
  names a translator and editors. Their backgrounds have not been fully
  verified; retain under the unknowns rule, not as a guarantee. The segment
  audit found only six of ten shape-complete in either language, with the
  same 11 gaps in both editions; see below.
* **Tanchuma:** `Midrash Tanchuma -- Torat Emet` is a Hebrew option.
  The English `Midrash Tanhuma-Yelammedenu, trans. Samuel A. Berman` and
  the Townsend/Nataf version are distinct editions, not interchangeable
  descriptions of the same text. One sampled Berman section returned 20
  aligned English and Hebrew segments; the community version returned only
  one there. `Midrash Tanchuma Buber` is a distinct recension with its own
  Townsend English entry and Buber Hebrew entry. Their authors' backgrounds
  and complete coverage have not been verified.
* **Other works:** editions are work-specific. For example, Friedlander's
  English appears for Pirkei DeRabbi Eliezer, Glick's for Ein Yaakov, and
  Google Translate is cataloged for some titles. Mike Feuer's `Jerusalem
  Anthology` is an anthology and may be sparse; its Tanchuma first section
  is Noach 3. A community or machine-generated listing is not evidence of
  full, faithful coverage. Choose the specific works and editions before
  researching/approving these further.

The inventory preserves exact version names, license labels and per-work
options. Check `versionNotes` for translator/editor, actual language and
sample passages for each candidate. Unknown authorship is not evidence
that a contributor meets the preference; it remains a choice for the owner.

## Candidate-wide completeness and license screen

Live Sefaria API audit, 2026-12-09. For each index below, the exact version
was requested with `fill_in_missing_segments=0`; nonempty text was compared
against the segment addresses in `/api/shape/{index}`. “Complete” means every
shape-listed segment had nonempty text in that exact version. This is a
presence check, not a quality, accuracy, authorship, semantic-alignment or
rights determination. Other catalog candidates were not exhaustively audited.

| Corpus and exact version | Shape-listed text found | Indexes with every segment present | Gaps |
|---|---:|---:|---|
| Mishnah Hebrew: `Torat Emet 357` | 4,187/4,192 | 62/63 | Mishnah Bikkurim: 4.1–4.5 |
| Mishnah Hebrew: `Mishnah, ed. Romm, Vilna 1913` | 4,187/4,192 | 62/63 | Mishnah Bikkurim: 4.1–4.5 |
| Mishnah English: `Sefaria Community Translation` | 3,216/4,170 | 39/62 returned indexes | 23 partial indexes; no version returned for Yadayim |
| Mishnah English: `William Davidson Edition - English` | 2,439/2,439 | 38/38 returned indexes | None in the 38 indexes where cataloged |
| Yerushalmi Hebrew: Guggenheimer edition | 12,246/12,252 | 38/39 | Niddah: 4.2.1–4.7.1 |
| Yerushalmi English: Guggenheimer translation/commentary | 12,243/12,252 | 35/39 | Shabbat 16.3.7; Beitzah 1.1.7; Sanhedrin 6.6.2; Niddah 4.2.1–4.7.1 |
| Midrash Rabbah Hebrew: `Midrash Rabbah -- TE` | 3,326/3,337 | 6/10 | 11 gaps in four works; see below |
| Midrash Rabbah English: `The Sefaria Midrash Rabbah, 2022` | 3,326/3,337 | 6/10 | The same 11 gaps in the same four works |

For the Mishnah, the Community Translation is not a complete 63-tractate
English base: it has many partial tractates despite being cataloged on 62.
Berakhot, for example, has only 5 of 57 shape-listed segments in that
version. Davidson has all shape-listed segments in its 38 cataloged
tractates, but is absent from the other 25. The two Hebrew candidates have
the same five Bikkurim gaps, so those omissions are not unique to either
edition in this comparison. Treat that chapter as an index/source exception,
not as evidence that switching between these two editions fixes it.

Community Translation partial-index gaps (missing/expected segments):
Berakhot 52/57; Peah 68/69; Demai 9/53; Kilayim 68/77; Terumot 22/101;
Orlah 9/35; Shabbat 118/139; Eruvin 95/96; Pesachim 71/89; Sukkah 52/53;
Rosh Hashanah 9/35; Megillah 3/33; Yevamot 90/128; Ketubot 110/111;
Gittin 34/75; Kiddushin 33/47; Sanhedrin 24/71; Shevuot 7/62; Avodah
Zarah 16/50; Pirkei Avot 32/108; Arakhin 22/50; Tamid 6/34; Kinnim 4/15.

For Yerushalmi, the six Niddah gaps occur in both Guggenheimer editions.
The three other English gaps are English-only against the source edition.
For Midrash Rabbah, both exact editions have the same gaps: Bereshit Rabbah
48.21; Devarim Rabbah 2.27 and 2.38; Shir HaShirim Rabbah 5.1.2 and 5.1.3;
and Esther Rabbah 1.9 and 7.14–7.18. Since these addresses are absent in
both languages, this check cannot attribute them specifically to a
translation omission; all four works still fail the strict shape-complete
test.

**License screen for these candidates:**

* Prefer the public-domain Romm Mishnah Hebrew edition over `Torat Emet 357`
  when the latter's CC-BY-NC restriction is not acceptable. The segment
  audit found the same Bikkurim gap in both. `Sefaria Community Translation`
  is CC0 in the Mishnah inventory and is the most permissive English
  candidate here, but its coverage is too incomplete to use as a complete
  corpus version. Davidson is complete where cataloged but CC-BY-NC; keep it
  out of a general reuse shortlist unless the intended noncommercial use and
  terms are confirmed.
* Both Guggenheimer Yerushalmi editions are CC-BY. They remain the broadest
  matched pair, subject to attribution and explicit reporting of the
  uncovered segments.
* `The Sefaria Midrash Rabbah, 2022` is CC-BY. `Midrash Rabbah -- TE` is
  CC-BY-NC; do not make it the default if that restriction is unsuitable.
  The catalog has no clearly licensed Hebrew alternative with the same
  ten-work coverage; alternatives are limited to particular works, so do not
  silently substitute or mix them.
* Exclude editions marked `Copyright`, `unknown` or `not specified` from the
  regular reuse shortlist until rights are cleared. Sefaria's [copyright and
  data-use guidance](https://developers.sefaria.org/docs/usage-of-our-name-and-logo.md)
  says text licenses are version-specific, CC licenses may impose
  attribution/share-alike/noncommercial terms, and unknown licenses should
  be assumed to have CC-BY-NC requirements unless clarified. Public Domain
  and CC0 are the least restrictive labels in this inventory; CC-BY requires
  attribution. If an unclear or copyrighted edition is the only option for a
  segment, flag it as an exception and obtain rights clearance rather than
  silently substituting another version. This is a screening result, not
  legal clearance.

**Recommendation:** for a strict complete-text shortlist, exclude both
audited Mishnah Hebrew editions, the Community English version, the
Guggenheimer pair and the Midrash Rabbah pair: each has at least one
shape-listed gap in its cataloged scope. Davidson can remain a candidate for
its 38 complete tractates, subject to its CC-BY-NC terms, but it does not
cover all Mishnah. The Community Translation is a CC0 per-work candidate
only where its actual segment coverage is complete and a per-work choice is
approved. No one Mishnah English version audited here is both complete over
all 63 tractates and license-cleared. If partial editions are retained,
record their exact gaps and get approval for handling them; do not silently
fill or mix versions. Confirm whether CC-BY-NC is acceptable for the
proposed Mishnah and Midrash Hebrew editions before selection.

## Rights and preflight

Reported licenses attach to a particular version and sometimes vary even
when names match. CC-BY requires attribution; CC-BY-NC additionally restricts
commercial use; Copyright and unknown/not-specified licenses require rights
review. See [Sefaria's licensing guidance](https://developers.sefaria.org/docs/usage-of-our-name-and-logo.md).
Check current source and terms before importing, publishing or redistributing.
Every record should retain actual version provenance. For each bottom-level
reference fetch explicitly selected versions with
`fill_in_missing_segments=0`; report missing or mismatched segments, actual
languages, excluded-only exceptions and rights failures before any write.
