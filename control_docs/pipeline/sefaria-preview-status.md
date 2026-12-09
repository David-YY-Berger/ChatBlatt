# Sefaria preview and implementation status

The versioned-section preview is read-only and requires explicitly selected
bottom-level references and exact versions. Example from the repository root:

```powershell
.\venv\Scripts\python.exe -m backend_pipeline.data_pipeline.populator_scripts.preview_sefaria_sections --ref "Mishnah Berakhot.1" --hebrew-version "Mishnah, ed. Romm, Vilna 1913" --english-version "William Davidson Edition - English"
```

Use `--kehati` to fetch the separate Hebrew commentary for each returned
bilingual Mishnah segment. It is returned only in the preview, not stored.
The output includes per-section edition metadata, bilingual segments and
missing-text references. It does not certify coverage of a whole work. Treat
API failures, unexpected versions or unequal arrays as errors, not omissions.

The source type alone cannot identify the attribution: different works and
languages may use different editions. The section populator records an
immutable per-work edition record in `Sources.source_editions`, including
exact titles, licenses, source URLs and notes, rather than repeating that
metadata on each passage. It refuses to attach an edition to pre-existing
unattributed passages, change an edition, or overwrite conflicting content.
License and copyright clearance remain open issues.

## Bounded section population

The populator defaults to a dry run and accepts explicit bottom-level sections,
for example:

```powershell
.\venv\Scripts\python.exe -m backend_pipeline.data_pipeline.populator_scripts.populate_sefaria_sections --source-type MS --work "Mishnah Berakhot" --ref "Mishnah Berakhot.1" --english-version "William Davidson Edition - English"
```

Add `--apply` only when database writes and licensing are authorized. Each
section is written in a database transaction, and no more than 200 bilingual
segments are permitted per transaction. An interrupted multi-section run may
have committed earlier sections; rerunning with the same editions is
idempotent. Overrides are `--hebrew-version` and `--english-version`.
`--kehati` fetches separate commentary into the command output only; it is
never written. Output and omission reports can contain copyrighted text.

## Midrash exclusions and outstanding review

The [inventory](sefaria-version-inventory.md) records the candidates. The
[comparison](sefaria-version-comparison.md) records the audit and its
limitations. On the 2026-12-09 snapshot, these do not meet the bilingual
catalog requirement: Midrash Lekach Tov on Ecclesiastes, Midrash Lekach Tov
on Ruth, Midrash Shmuel, Midrash Yelamdenu, Selections from Yalkut Talmud
Torah, and Sifrei Aggadah on Esther. Legends of the Jews is excluded as a
modern compilation. Halakhah and modern-text categories are outside scope.

For the audited Rabbah edition pair, Bereshit Rabbah, Devarim Rabbah, Shir
HaShirim Rabbah and Esther Rabbah fail the strict shape-completeness test;
the comparison lists the missing references. The other six Rabbah works
passed that particular test. Remaining Aggadah works have not been
exhaustively audited, so this is not yet a complete selected-work list:
do not equate a cataloged English edition with a complete translation.

## Key migration planning and remaining work

The read-only `plan_tanakh_parasha_keys` module accepts a JSON file containing
`existing_keys` (the complete TN key inventory) and `passages` (objects with
`key` and the actual `ref_list` segment references). It reports unresolved
keys, detects collisions and emits ordered combinations such as
`Bereshit+Noach`. It does not update any database, references, filenames or
search indexes. It cannot prove the supplied inventory or segment lists are
complete. The existing [plan](plan.md) describes the remaining migration
inventory, backup, reference updates, rollback, and verification; an apply
migration has not been implemented.

Whole-work enumeration and completeness checks and structural Midrash
parasha mappings are not implemented. Only the six Rabbah works already
verified complete in the snapshot are currently registered; the remaining
Aggadah candidates still need auditing. No migration or database population
has been run. Do not enable the new source types until downstream support and
licensing are addressed.
