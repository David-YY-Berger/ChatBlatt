# Sefaria catalog and version inventory

Snapshot: 2026-12-09. Companion to [plan.md](plan.md). This is discovery, not an approved import list.

Each row is one exact Sefaria index; H/E codes resolve to exact version titles and license metadata below. A listed version means the versions endpoint returned it, **not** that it is complete, mutually aligned, suitable for use, or even that all its content is in the advertised language. Some community, anthology, machine-translation and other versions may cover only a few segments. Check actual text and rights before deciding. `none` means no version was returned in that language, not proof no translation exists elsewhere. Hebrew source text may contain Aramaic.

Method: recursively enumerated Sefaria `/api/index` base Mishnah sedarim, Yerushalmi sedarim, Midrash primary categories (including some collections/modern works), and Kehati indexes, then called `/api/texts/versions/{index}` individually for all 217 indexes. Classified by `actualLanguage` when present, otherwise legacy `language`; Sefaria may label inconsistent languages (for example a Finnish-named Berakhot version is labeled `en`), so inspect candidates. Excluded commentary and footnote indexes from the Midrash choice table. Coverage is not checked. No version selections are final.

## Midrash choices

All entries are options for review, not selected works. Some are compilations or modern texts rather than classical Midrash; select intentionally. 45 of 52 have at least one version labeled Hebrew and English; seven do not. Many English versions are partial.

### Halakhah

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mekhilta DeRabbi Shimon Ben Yochai | מכילתא דרבי שמעון בן יוחאי | H018 | E009, E004, E023 |
| Mekhilta DeRabbi Yishmael | מכילתא דרבי ישמעאל | H019 | E024, E004, E025 |
| Sifra | ספרא | H020 | E026, E004 |
| Sifrei Bamidbar | ספרי במדבר | H021, H022 | E027, E009, E004 |
| Sifrei Zuta | ספרי זוטא | H023 | none |
| Sifrei Devarim | ספרי דברים | H024, H025, H026 | E028, E027, E004 |
| Midrash Tannaim on Deuteronomy | מדרש תנאים על ספר דברים | H027 | E004 |

### Aggadah

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Bereshit Rabbah | בראשית רבה | H028, H029, H030, H031 | E029, E004, E030, E031, E032, E033, E009, E034, E035, E036, E037, E038, E039, E040, E041 |
| Shemot Rabbah | שמות רבה | H028 | E029, E004, E033, E025, E042, E043, E044, E045 |
| Vayikra Rabbah | ויקרא רבה | H028 | E029, E004, E033, E009, E046, E047, E048, E049 |
| Bamidbar Rabbah | במדבר רבה | H028 | E029, E004, E033, E009, E050, E051 |
| Devarim Rabbah | דברים רבה | H028 | E029, E004, E025, E052, E053, E054 |
| Shir HaShirim Rabbah | שיר השירים רבה | H028 | E029, E004, E055, E009, E056 |
| Ruth Rabbah | רות רבה | H028 | E029, E004 |
| Esther Rabbah | אסתר רבה | H028 | E029, E004, E025 |
| Kohelet Rabbah | קוהלת רבה | H028 | E029, E004, E033, E009, E057, E058, E059 |
| Eikhah Rabbah | איכה רבה | H028, H032 | E029, E004, E009, E060, E061 |
| Ruth Rabbah (Lerner) | רות רבה (לרנר) | H033 | E004 |
| Aggadat Bereshit | אגדת בראשית | H034 | E004 |
| Bereshit Rabbati | בראשית רבתי | H035 | E004 |
| Ein Yaakov | עין יעקב | H036, H037 | E062, E004 |
| Ein Yaakov (Glick Edition) | עין יעקב (מאת שמואל צבי גליק) | H038 | E063 |
| Legends of the Jews | אגדות היהודים | none | E064, E004 |
| Midrash Aggadah | מדרש אגדה | H039 | E004 |
| Midrash Lekach Tov | מדרש לקח טוב | H040 | E004 |
| Midrash Lekach Tov on Ecclesiastes | מדרש לקח טוב על קהלת | H041 | none |
| Midrash Lekach Tov on Esther | מדרש לקח טוב על אסתר | H042 | E004 |
| Midrash Lekach Tov on Lamentations | מדרש לקח טוב על איכה | H043 | E065 |
| Midrash Lekach Tov on Ruth | מדרש לקח טוב על רות | H044 | none |
| Midrash Lekach Tov on Song of Songs | מדרש לקח טוב על שיר השירים | H045 | E004 |
| Midrash Mishlei | מדרש משלי | H046, H047 | E009, E004 |
| Midrash Sekhel Tov | מדרש שכל טוב | H048 | E004 |
| Midrash Shmuel | מדרש שמואל | H049 | none |
| Midrash Tanchuma | מדרש תנחומא | H050, H051 | E066, E067, E004, E009 |
| Midrash Tanchuma Buber | תנחומא בובר | H052 | E068 |
| Midrash Tehillim | מדרש תהילים | H053 | E009, E069, E070, E071 |
| Midrash Yelamdenu, Selections from Yalkut Talmud Torah | מדרש ילמדנו מתוך ילקוט תלמוד תורה | H054 | none |
| Mishnat Rabbi Eliezer | משנת רבי אליעזר | H055 | E004 |
| Otzar Midrashim | אוצר מדרשים | H056, H057 | E025, E004, E072, E073 |
| Pesikta DeRav Kahana | פסיקתא דרב כהנא | H058 | E009, E004, E065 |
| Pesikta Rabbati | פסיקתא רבתי | H053 | E009, E004, E074 |
| Pirkei DeRabbi Eliezer | פרקי דרבי אליעזר | H059, H060 | E075, E076, E004, E033, E009, E077 |
| Seder Olam Rabbah | סדר עולם רבה | H061 | E004, E009, E078, E079 |
| Seder Olam Zutta | סדר עולם זוטא | H062, H063 | E004, E080, E081 |
| Sefer HaYashar (midrash) | ספר הישר (מדרש) | H064 | E082, E083 |
| Sifrei Aggadah on Esther | ספרי דאגדתא על מגילת אסתר | H065 | none |
| Tanna DeBei Eliyahu Rabbah | תנא דבי אליהו רבה | H066 | E004 |
| Tanna DeBei Eliyahu Zuta | תנא דבי אליהו זוטא | H067 | E025, E004 |
| Yalkut Shimoni on Nach | ילקוט שמעוני על נ"ך | H068 | E004, E009 |
| Yalkut Shimoni on Torah | ילקוט שמעוני על התורה | H069 | E004, E033, E009 |

### Modern Texts

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Learning to Read Midrash | לפשוטו של מדרש | H070, H071 | E084 |
| Sifrei Zuta; Midrashah shel Lod | ספרי זוטא; מדרשה של לוד | H072 | E004 |

## Mishnah: proposed 63 tractates

All 63 have at least one version labeled Hebrew and English; completeness is unverified.

### Seder Zeraim

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mishnah Berakhot | משנה ברכות | H001, H002, H003, H004 | E001, E002, E003, E004, E005, E006 |
| Mishnah Peah | משנה פאה | H001, H002, H003, H004 | E002, E003, E004 |
| Mishnah Demai | משנה דמאי | H001, H002, H003, H004 | E002, E003, E004 |
| Mishnah Kilayim | משנה כלאים | H001, H002, H003, H004 | E002, E005, E004 |
| Mishnah Sheviit | משנה שביעית | H001, H002, H003, H004 | E002, E004 |
| Mishnah Terumot | משנה תרומות | H001, H002, H003, H004 | E002, E004, E007 |
| Mishnah Maasrot | משנה מעשרות | H001, H002, H003, H004 | E002, E004 |
| Mishnah Maaser Sheni | משנה מעשר שני | H001, H002, H003, H004 | E002, E004 |
| Mishnah Challah | משנה חלה | H001, H002, H003, H004 | E002, E004 |
| Mishnah Orlah | משנה ערלה | H001, H002, H003, H004 | E002, E008, E004 |
| Mishnah Bikkurim | משנה ביכורים | H001, H005, H002, H003, H006, H007, H004 | E002, E004, E009 |

### Seder Moed

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mishnah Shabbat | משנה שבת | H001, H002, H003, H004 | E001, E002, E003, E004, E005, E006 |
| Mishnah Eruvin | משנה עירובין | H001, H002, H003, H004 | E001, E002, E003, E005, E006, E004 |
| Mishnah Pesachim | משנה פסחים | H001, H002, H003, H004 | E001, E002, E003, E004, E005, E006 |
| Mishnah Shekalim | משנה שקלים | H001, H002, H003, H004 | E001, E002, E004, E006 |
| Mishnah Yoma | משנה יומא | H001, H002, H003, H004 | E001, E002, E003, E004, E005, E006, E009 |
| Mishnah Sukkah | משנה סוכה | H001, H002, H003, H004 | E001, E002, E003, E005, E006, E004, E010 |
| Mishnah Beitzah | משנה ביצה | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Mishnah Rosh Hashanah | משנה ראש השנה | H001, H002, H003, H004 | E001, E002, E003, E005, E004, E006 |
| Mishnah Ta'anit | משנה תענית | H001, H002, H003, H008 | E001, E002, E011, E004, E005, E006 |
| Mishnah Megillah | משנה מגילה | H001, H002, H003, H004 | E001, E002, E004, E006 |
| Mishnah Moed Katan | משנה מועד קטן | H001, H002, H003, H004 | E001, E002, E005, E004, E006 |
| Mishnah Chagigah | משנה חגיגה | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |

### Seder Nashim

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mishnah Yevamot | משנה יבמות | H001, H002, H003, H004 | E001, E002, E012, E004, E006 |
| Mishnah Ketubot | משנה כתובות | H001, H002, H003, H004 | E001, E002, E004, E013, E006 |
| Mishnah Nedarim | משנה נדרים | H001, H002, H003, H004 | E001, E002, E004, E006 |
| Mishnah Nazir | משנה נזיר | H001, H002, H003, H004 | E001, E002, E004, E006 |
| Mishnah Sotah | משנה סוטה | H001, H002, H003, H004 | E001, E002, E004 |
| Mishnah Gittin | משנה גיטין | H001, H002, H003, H004 | E001, E002, E004, E013, E006 |
| Mishnah Kiddushin | משנה קידושין | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |

### Seder Nezikin

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mishnah Bava Kamma | משנה בבא קמא | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Mishnah Bava Metzia | משנה בבא מציעא | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Mishnah Bava Batra | משנה בבא בתרא | H001, H002, H003, H004 | E001, E002, E004, E006 |
| Mishnah Sanhedrin | משנה סנהדרין | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Mishnah Makkot | משנה מכות | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Mishnah Shevuot | משנה שבועות | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Mishnah Eduyot | משנה עדיות | H001, H002, H003, H004 | E002, E004, E006 |
| Mishnah Avodah Zarah | משנה עבודה זרה | H001, H002, H003, H004 | E001, E002, E003, E004, E006 |
| Pirkei Avot | משנה אבות | H002, H001, H003, H008 | E002, E003, E004, E014, E006, E015, E016, E017 |
| Mishnah Horayot | משנה הוריות | H001, H002, H003, H004 | E001, E002, E004, E006 |

### Seder Kodashim

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mishnah Zevachim | משנה זבחים | H001, H002, H003, H004 | E001, E002, E004 |
| Mishnah Menachot | משנה מנחות | H001, H002, H003, H004 | E001, E002, E004 |
| Mishnah Chullin | משנה חולין | H001, H002, H003, H004 | E001, E002, E004, E005 |
| Mishnah Bekhorot | משנה בכורות | H001, H002, H003, H009, H004 | E001, E002, E004 |
| Mishnah Arakhin | משנה ערכין | H001, H002, H003, H004 | E001, E002, E004 |
| Mishnah Temurah | משנה תמורה | H001, H002, H003, H004 | E001, E002, E004, E018 |
| Mishnah Keritot | משנה כריתות | H001, H002, H003, H004 | E001, E002, E003, E004 |
| Mishnah Meilah | משנה מעילה | H001, H002, H003, H004 | E001, E002, E004 |
| Mishnah Tamid | משנה תמיד | H001, H002, H003, H004 | E001, E002, E003, E004 |
| Mishnah Middot | משנה מדות | H001, H002, H003, H004 | E002, E004 |
| Mishnah Kinnim | משנה קינים | H001, H002, H003, H004 | E002, E003, E004 |

### Seder Tahorot

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Mishnah Kelim | משנה כלים | H001, H002, H003, H004 | E002, E004 |
| Mishnah Oholot | משנה אהלות | H001, H002, H003, H004 | E002, E004 |
| Mishnah Negaim | משנה נגעים | H001, H002, H003, H004 | E002, E004 |
| Mishnah Parah | משנה פרה | H001, H002, H003, H004 | E002, E003, E004 |
| Mishnah Tahorot | משנה טהרות | H001, H002, H003, H004 | E002, E004 |
| Mishnah Mikvaot | משנה מקואות | H001, H002, H003, H004 | E002, E004 |
| Mishnah Niddah | משנה נדה | H001, H002, H003, H010, H004 | E001, E002, E004 |
| Mishnah Makhshirin | משנה מכשירין | H001, H002, H003, H004 | E002, E004 |
| Mishnah Zavim | משנה זבים | H001, H002, H003, H004 | E002, E004 |
| Mishnah Tevul Yom | משנה טבול יום | H001, H002, H003, H004 | E002, E004 |
| Mishnah Yadayim | משנה ידים | H001, H002, H003, H004 | E002, E005 |
| Mishnah Oktzin | משנה עוקצים | H001, H002, H003, H004 | E002, E003, E004 |

## Yerushalmi: proposed 39 tractates

All 39 have at least one version labeled source/Hebrew and English. Niddah was omitted from the translated-title endpoint, but its own versions endpoint and a sampled v3 section return Guggenheimer Hebrew and English. Completeness is unverified.

### Seder Zeraim

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Jerusalem Talmud Berakhot | תלמוד ירושלמי ברכות | H013, H014, H015 | E019, E004, E020 |
| Jerusalem Talmud Peah | תלמוד ירושלמי פאה | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Demai | תלמוד ירושלמי דמאי | H013, H014, H015 | E019 |
| Jerusalem Talmud Kilayim | תלמוד ירושלמי כלאים | H013, H014, H015 | E019 |
| Jerusalem Talmud Sheviit | תלמוד ירושלמי שביעית | H013, H014, H015, H016 | E019 |
| Jerusalem Talmud Terumot | תלמוד ירושלמי תרומות | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Maasrot | תלמוד ירושלמי מעשרות | H013, H014, H015 | E019 |
| Jerusalem Talmud Maaser Sheni | תלמוד ירושלמי מעשר שני | H013, H014, H015 | E019 |
| Jerusalem Talmud Challah | תלמוד ירושלמי חלה | H013, H014, H015 | E019 |
| Jerusalem Talmud Orlah | תלמוד ירושלמי ערלה | H013, H014, H015 | E019 |
| Jerusalem Talmud Bikkurim | תלמוד ירושלמי בכורים | H013, H014, H015 | E019, E004 |

### Seder Moed

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Jerusalem Talmud Shabbat | תלמוד ירושלמי שבת | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Eruvin | תלמוד ירושלמי עירובין | H013, H014, H015 | E019 |
| Jerusalem Talmud Pesachim | תלמוד ירושלמי פסחים | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Yoma | תלמוד ירושלמי יומא | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Shekalim | תלמוד ירושלמי שקלים | H013, H014, H015, H017 | E019, E021 |
| Jerusalem Talmud Sukkah | תלמוד ירושלמי סוכה | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Rosh Hashanah | תלמוד ירושלמי ראש השנה | H013, H014, H015 | E019 |
| Jerusalem Talmud Beitzah | תלמוד ירושלמי ביצה | H013, H014, H015 | E019, E022 |
| Jerusalem Talmud Taanit | תלמוד ירושלמי תענית | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Megillah | תלמוד ירושלמי מגילה | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Chagigah | תלמוד ירושלמי חגיגה | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Moed Katan | תלמוד ירושלמי מועד קטן | H013, H014, H015 | E019, E004 |

### Seder Nashim

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Jerusalem Talmud Yevamot | תלמוד ירושלמי יבמות | H013, H014, H015 | E019 |
| Jerusalem Talmud Sotah | תלמוד ירושלמי סוטה | H013, H014, H015 | E019 |
| Jerusalem Talmud Ketubot | תלמוד ירושלמי כתובות | H013, H014, H015 | E019 |
| Jerusalem Talmud Nedarim | תלמוד ירושלמי נדרים | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Nazir | תלמוד ירושלמי נזיר | H013, H014, H015 | E019 |
| Jerusalem Talmud Gittin | תלמוד ירושלמי גיטין | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Kiddushin | תלמוד ירושלמי קידושין | H013, H014, H015 | E019, E004 |

### Seder Nezikin

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Jerusalem Talmud Bava Kamma | תלמוד ירושלמי בבא קמא | H013, H014, H015 | E019 |
| Jerusalem Talmud Bava Metzia | תלמוד ירושלמי בבא מציעא | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Bava Batra | תלמוד ירושלמי בבא בתרא | H013, H014, H015 | E019 |
| Jerusalem Talmud Sanhedrin | תלמוד ירושלמי סנהדרין | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Shevuot | תלמוד ירושלמי שבועות | H013, H014, H015 | E019 |
| Jerusalem Talmud Avodah Zarah | תלמוד ירושלמי עבודה זרה | H013, H014, H015 | E019 |
| Jerusalem Talmud Makkot | תלמוד ירושלמי מכות | H013, H014, H015 | E019, E004 |
| Jerusalem Talmud Horayot | תלמוד ירושלמי הוריות | H013, H014, H015 | E019 |

### Seder Tahorot

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Jerusalem Talmud Niddah | תלמוד ירושלמי נדה | H013, H014, H015 | E019 |

## Kehati commentary: 63 separate indexes

Each commentary index returned Hebrew versions and no English-labeled version. This is separate from the Hebrew base Mishnah edition. Bikkurim has an additional Hebrew version with unspecified license.

### All

| Sefaria index | Hebrew title | Hebrew versions | English versions |
|---|---|---|---|
| Kehati on Mishnah Berakhot | קהתי על משנה ברכות | H011 | none |
| Kehati on Mishnah Peah | קהתי על משנה פאה | H011 | none |
| Kehati on Mishnah Demai | קהתי על משנה דמאי | H011 | none |
| Kehati on Mishnah Kilayim | קהתי על משנה כלאים | H011 | none |
| Kehati on Mishnah Sheviit | קהתי על משנה שביעית | H011 | none |
| Kehati on Mishnah Terumot | קהתי על משנה תרומות | H011 | none |
| Kehati on Mishnah Maasrot | קהתי על משנה מעשרות | H011 | none |
| Kehati on Mishnah Maaser Sheni | קהתי על משנה מעשר שני | H011 | none |
| Kehati on Mishnah Challah | קהתי על משנה חלה | H011 | none |
| Kehati on Mishnah Orlah | קהתי על משנה ערלה | H011 | none |
| Kehati on Mishnah Bikkurim | קהתי על משנה ביכורים | H012, H011 | none |
| Kehati on Mishnah Shabbat | קהתי על משנה שבת | H011 | none |
| Kehati on Mishnah Eruvin | קהתי על משנה עירובין | H011 | none |
| Kehati on Mishnah Pesachim | קהתי על משנה פסחים | H011 | none |
| Kehati on Mishnah Shekalim | קהתי על משנה שקלים | H011 | none |
| Kehati on Mishnah Yoma | קהתי על משנה יומא | H011 | none |
| Kehati on Mishnah Sukkah | קהתי על משנה סוכה | H011 | none |
| Kehati on Mishnah Beitzah | קהתי על משנה ביצה | H011 | none |
| Kehati on Mishnah Rosh Hashanah | קהתי על משנה ראש השנה | H011 | none |
| Kehati on Mishnah Ta'anit | קהתי על משנה תענית | H011 | none |
| Kehati on Mishnah Megillah | קהתי על משנה מגילה | H011 | none |
| Kehati on Mishnah Moed Katan | קהתי על משנה מועד קטן | H011 | none |
| Kehati on Mishnah Chagigah | קהתי על משנה חגיגה | H011 | none |
| Kehati on Mishnah Yevamot | קהתי על משנה יבמות | H011 | none |
| Kehati on Mishnah Ketubot | קהתי על משנה כתובות | H011 | none |
| Kehati on Mishnah Nedarim | קהתי על משנה נדרים | H011 | none |
| Kehati on Mishnah Nazir | קהתי על משנה נזיר | H011 | none |
| Kehati on Mishnah Sotah | קהתי על משנה סוטה | H011 | none |
| Kehati on Mishnah Gittin | קהתי על משנה גיטין | H011 | none |
| Kehati on Mishnah Kiddushin | קהתי על משנה קידושין | H011 | none |
| Kehati on Mishnah Bava Kamma | קהתי על משנה בבא קמא | H011 | none |
| Kehati on Mishnah Bava Metzia | קהתי על משנה בבא מציעא | H011 | none |
| Kehati on Mishnah Bava Batra | קהתי על משנה בבא בתרא | H011 | none |
| Kehati on Mishnah Sanhedrin | קהתי על משנה סנהדרין | H011 | none |
| Kehati on Mishnah Makkot | קהתי על משנה מכות | H011 | none |
| Kehati on Mishnah Shevuot | קהתי על משנה שבועות | H011 | none |
| Kehati on Mishnah Eduyot | קהתי על משנה עדיות | H011 | none |
| Kehati on Mishnah Avodah Zarah | קהתי על משנה עבודה זרה | H011 | none |
| Kehati on Pirkei Avot | קהתי על משנה אבות | H011 | none |
| Kehati on Mishnah Horayot | קהתי על משנה הוריות | H011 | none |
| Kehati on Mishnah Zevachim | קהתי על משנה זבחים | H011 | none |
| Kehati on Mishnah Menachot | קהתי על משנה מנחות | H011 | none |
| Kehati on Mishnah Chullin | קהתי על משנה חולין | H011 | none |
| Kehati on Mishnah Bekhorot | קהתי על משנה בכורות | H011 | none |
| Kehati on Mishnah Arakhin | קהתי על משנה ערכין | H011 | none |
| Kehati on Mishnah Temurah | קהתי על משנה תמורה | H011 | none |
| Kehati on Mishnah Keritot | קהתי על משנה כריתות | H011 | none |
| Kehati on Mishnah Meilah | קהתי על משנה מעילה | H011 | none |
| Kehati on Mishnah Tamid | קהתי על משנה תמיד | H011 | none |
| Kehati on Mishnah Middot | קהתי על משנה מדות | H011 | none |
| Kehati on Mishnah Kinnim | קהתי על משנה קינים | H011 | none |
| Kehati on Mishnah Kelim | קהתי על משנה כלים | H011 | none |
| Kehati on Mishnah Oholot | קהתי על משנה אהלות | H011 | none |
| Kehati on Mishnah Negaim | קהתי על משנה נגעים | H011 | none |
| Kehati on Mishnah Parah | קהתי על משנה פרה | H011 | none |
| Kehati on Mishnah Tahorot | קהתי על משנה טהרות | H011 | none |
| Kehati on Mishnah Mikvaot | קהתי על משנה מקואות | H011 | none |
| Kehati on Mishnah Niddah | קהתי על משנה נדה | H011 | none |
| Kehati on Mishnah Makhshirin | קהתי על משנה מכשירין | H011 | none |
| Kehati on Mishnah Zavim | קהתי על משנה זבים | H011 | none |
| Kehati on Mishnah Tevul Yom | קהתי על משנה טבול יום | H011 | none |
| Kehati on Mishnah Yadayim | קהתי על משנה ידים | H011 | none |
| Kehati on Mishnah Oktzin | קהתי על משנה עוקצים | H011 | none |

## Version code legend

Codes are grouped by actual-language classification. Titles and licenses are those returned by the API; `not specified` is not a license grant. The same title with different license metadata has distinct codes. Check the original API response for notes, exact whitespace, source and current terms.

### Hebrew/source

| Code | Exact API version title | License |
|---|---|---|
| H001 | Kehati Mishna; Jerusalem, 2016 | Copyright |
| H002 | Torat Emet 357 | CC-BY-NC |
| H003 | Mishnah, ed. Romm, Vilna 1913 | Public Domain |
| H004 | Mishnah based on the Kaufmann manuscript, edited by Dan Be'eri | PD |
| H005 | Version of the Gemara - vocalized | Public Domain |
| H006 | Version of the Gemara | unknown |
| H007 | Version of the Rashash | unknown |
| H008 | Mishnah based on the Kaufmann manuscript, edited by Dan Be'eri | unknown |
| H009 | מסכת בכורות פרק א | Public Domain |
| H010 | Kaufmann A 50 | unknown |
| H011 | Kehati Commentary; Jerusalem, 2016 | Copyright |
| H012 | kehati_comm | not specified |
| H013 | The Jerusalem Talmud, edition by Heinrich W. Guggenheimer. Berlin, De Gruyter, 1999-2015 | CC-BY |
| H014 | Mechon-Mamre | unknown |
| H015 | Venice Edition | unknown |
| H016 | Jerusalem Talmud Sheviit temp | unknown |
| H017 | William Davidson Edition - Hebrew | unknown |
| H018 | Mechilta de-Rabbi Simon b. Jochai, Dr. D. Hoffman, Frankfurt 1905 | Public Domain |
| H019 | Beeri Edition, Koren, Jerusalem, 2019 | CC-BY-NC |
| H020 | Venice 1545 | unknown |
| H021 | Wikisource | CC-BY-SA |
| H022 | ספרי במדבר ט:ו | CC-BY-SA |
| H023 | Leipzig, 1917 | Public Domain |
| H024 | Sefaria Vocalized Edition | CC0 |
| H025 | Sifre on Deuteronomy, ed. Dr. Louis Finkelstein. JTS, 1969 | CC-BY |
| H026 | Sifrei Devarim, Hebrew | Public Domain |
| H027 | Berlin, 1908 | Public Domain |
| H028 | Midrash Rabbah -- TE | CC-BY-NC |
| H029 | Wikisource Bereshit Rabbah | CC-BY-SA |
| H030 | Daat Bereshit Rabbah | Public Domain |
| H031 | Bereishit Rabbah 33,5 | unknown |
| H032 | מדרש רבה  מדרש ארץ ישראלי לפי פרשיות השבוע | unknown |
| H033 | Midrash Ruth Rabbah, edited by Prof. Meron Bialik Lerner, 1971 | Public Domain |
| H034 | Krakow, 1903 | Public Domain |
| H035 | Jerusalem, 1940 | unknown |
| H036 | Daat | Public Domain |
| H037 | Ein Yaakov temp | unknown |
| H038 | En Jacob, translated by SH Glick, 1916 | Public Domain |
| H039 | Midrash Aggadah, ed. Buber, Vienna, 1894. | Public Domain |
| H040 | Midrash Lekach Tov on Torah, Vilna 1884 | Public Domain |
| H041 | Tobia ben Elieser's Commentar zu Koheleth, Berlin 1904 | Public Domain |
| H042 | Sifre DeAgadeta, Vilna 1886 | Public Domain |
| H043 | The Commentary of R. Tobia ben Elieser on Echah. London, 1908 | Public Domain |
| H044 | Perush Lekach Tov. Pesikta Zutrata on Ruth, Mainz 1887 | Public Domain |
| H045 | The Commentary of R. Tobia ben Elieser on Canticles. London, 1908 | Public Domain |
| H046 | מדרש משלי - שלמה באבער | unknown |
| H047 | bar ilan responsa project | unknown |
| H048 | Sechel Tob, Berlin 1900-1901 | Public Domain |
| H049 | Krakow, 1893 | Public Domain |
| H050 | Midrash Tanchuma -- Torat Emet | Public Domain |
| H051 | Tsel Midrash Tanchuma | unknown |
| H052 | Midrash Tanhuma haKadum veHaYashan, S. Buber, 1885 | Public Domain |
| H053 | OYW | Public Domain |
| H054 | Yalkut Talmud Torah. Cincinnati, 1940 | Public Domain |
| H055 | New York, 1934 | Public Domain |
| H056 | Otzar Midrashim, New York, 1915 | Public Domain |
| H057 | Zohar Ruth - Midrash HaNe'elam | unknown |
| H058 | Pesikta de Rav Kahana according to an Oxford manuscript, Dov Mandelbaum ed., N.Y. 1987 | CC-BY |
| H059 | Pirke DeRabbi Eliezer, Sefaria Vocalized Edition | Public Domain |
| H060 | Pirkei Derabi Eliezer | unknown |
| H061 | Seder Olam, Warsaw 1904 | Public Domain |
| H062 | Seder Olam Zuta, Rabbi M. Grossberg. London, 1910 | Public Domain |
| H063 | Seder Olam Zutta -- Wikisource | CC-BY-SA |
| H064 | Sefer HaYashar, Livorno 1870 | Public Domain |
| H065 | Vilna, 1886 | Public Domain |
| H066 | OYW (segmentation according to Warsaw 1880) | Public Domain |
| H067 | Tanna deBei Eliyahu Zuta | Public Domain |
| H068 | Yalkut Shimoni on Nach | unknown |
| H069 | Torat Emet | CC-BY-NC |
| H070 | Learning to Read Midrash, by Simi Peters, Urim 2004 Hebrew Paragraphs | Copyright: Urim |
| H071 | Learning to Read Midrash, Hebrew edition; Trans. by Eliezer Kamon, Maggid Books, 2024 | CC-BY-NC |
| H072 | New York, 1968 | CC-BY-NC |

### English

| Code | Exact API version title | License |
|---|---|---|
| E001 | William Davidson Edition - English | CC-BY-NC |
| E002 | Mishnah Yomit by Dr. Joshua Kulp | CC-BY |
| E003 | Open Mishnah | CC-BY-SA |
| E004 | Sefaria Community Translation | CC0 |
| E005 | Eighteen Treatises from the Mishna | Public Domain |
| E006 | The Mishna with Obadiah Bartenura by Rabbi Shraga Silverstein | CC-BY |
| E007 | Mishna Yomit | unknown |
| E008 | Wikisource Mishna | CC-BY-SA |
| E009 | Rabbi Mike Feuer, Jerusalem Anthology | CC-BY |
| E010 | Mishná : Sucá  - edição Vicky e Joseph Safra [pt-br] | unknown |
| E011 | Rodkinson | unknown |
| E012 | Eighteen Treatises from the Mishna, by D. A. Sola and M. J. Raphall, [1843], at sacred-texts.com | Public Domain |
| E013 | Eighteen Treatises from the Mishnah | Public Domain |
| E014 | The Saying of the Jewish Fathers: Gorfinkle 1913 | Public Domain |
| E015 | Sayings of the Jewish Fathers (Pirqe Aboth) translated by Charles Taylor [1897] | unknown |
| E016 | Shona version (Zimbabwe) | unknown |
| E017 | Italian | unknown |
| E018 | Fischer - correction | unknown |
| E019 | The Jerusalem Talmud, translation and commentary by Heinrich W. Guggenheimer. Berlin, De Gruyter, 1999-2015 | CC-BY |
| E020 | Talmud Yerushalmi - Suomeksi [FI] Kalle Kannisto | unknown |
| E021 | William Davidson Edition - English | unknown |
| E022 | Le Talmud de Jérusalem, Moïse Schwab, 1871. converted via DeepL | unknown |
| E023 | Lauterbach | unknown |
| E024 | Mechilta, translated by Rabbi Shraga Silverstein | CC-BY |
| E025 | Rabbi Mike Feuer, Jerusalem Anthology | unknown |
| E026 | Sifra by Rabbi Shraga Silverstein | CC-BY |
| E027 | Sifrei by Rabbi Shraga Silverstein | CC-BY |
| E028 | Trans. by Marty Jaffee, 2015 | CC-BY-NC |
| E029 | The Sefaria Midrash Rabbah, 2022 | CC-BY |
| E030 | Wikisource | CC-BY-SA |
| E031 | JTS | unknown |
| E032 | VBM Torah | unknown |
| E033 | Rabbi Dr. David Mevorach Seidenberg, from "Kabbalah and Ecology" | unknown |
| E034 | Classic translation | unknown |
| E035 | Pashanut Salt of the Earth | unknown |
| E036 | Genesis translated by Rabbi Dr. H. Freedman, B.A., PhD (London & Bournemouth, Soncino Press 1951) | unknown |
| E037 | Genesis Translated by Rabbi Dr. H. Freedman, BA, PhD | unknown |
| E038 | Rabbi Mordechai Silverstein | unknown |
| E039 | Ami Silver, 2020 | unknown |
| E040 | Midrash Rabbah, Translated Into English With Notes, Glossary And Indices Under The Editorship Of Rabbi Dr. H. Freedman, B.A., Ph.D. And Maurice Simon, M.A. | unknown |
| E041 | Trans. Ephraim Nissan, 2023 | unknown |
| E042 | Solomon Wiener | unknown |
| E043 | Dena Weiss translation | unknown |
| E044 | Nechama Liebowitz | unknown |
| E045 | New Studies in Shemot | unknown |
| E046 | Vayikra Rabbah 23:3 | unknown |
| E047 | debra robbins adapted vayikra rabba 2;7 first paragraph | unknown |
| E048 | Theodor and Albeck | unknown |
| E049 | Dr. Tziporah Lifshitz | unknown |
| E050 | Townsend 1989 translation of Midrash Tanhuma, S. Buber Recension, edited and supplemented by R. Francis Nataf | unknown |
| E051 | Sefaria | unknown |
| E052 | VBM Parshat Hukat | unknown |
| E053 | Yeshiva Har Etzion | unknown |
| E054 | From Joshua Kulp source sheet | unknown |
| E055 | The Best Guarantors | unknown |
| E056 | Shir HaShirim Rabbah 1:20 | unknown |
| E057 | Kohelet Rabbah 5:11:5 | unknown |
| E058 | Kohelet Rabbah | unknown |
| E059 | Jewish Bostong & Veg Translations | unknown |
| E060 | eicha rabba 1:2 | unknown |
| E061 | Livius translation | unknown |
| E062 | S.H. Glick. En Jacob: Agada of the Babylonian Talmud. New York, 1916-1921 | Public Domain |
| E063 | En Jacob, translated by SH Glick, 1916 | Public Domain |
| E064 | The Legends of the Jews by Louis Ginzberg [1909] | Public Domain |
| E065 | Google Translate | unknown |
| E066 | Townsend 1989 translation of Midrash Tanhuma, S. Buber Recension, edited and supplemented by R. Francis Nataf | CC-BY |
| E067 | Midrash Tanhuma-Yelammedenu, trans. Samuel A. Berman | CC-BY |
| E068 | Midrash Tanhuma, S. Buber Recension; trans. by John T. Townsend, 1989. | CC-BY |
| E069 | unknown | unknown |
| E070 | adapted to modernize | unknown |
| E071 | Sefaria Community Translation | not specified |
| E072 | British library | unknown |
| E073 | Otzar Midrashim, New York, 1915 | unknown |
| E074 | Matan | unknown |
| E075 | Pirke de Rabbi Eliezer, trans. Rabbi Gerald Friedlander, London, 1916 | Public Domain |
| E076 | Pirke de Rabbi Eliezer, trans. and annotated by Rabbi Gerald Friedlander, London, 1916 | Public Domain |
| E077 | Gustavo Surazski | unknown |
| E078 | Zachary Kleiman's translation of Seder Olam | unknown |
| E079 | Seder Olam Translation Draft | unknown |
| E080 | Espanto Traducción por AI adaptación Jaim Yoel ben Avraham | unknown |
| E081 | Midrash Aggadah | unknown |
| E082 | Sefer ha-Yashar,  trans. Edward B.M. Browne, New York, 1876 | Public Domain |
| E083 | Sefer ha-Yashar sacred text translation | unknown |
| E084 | Learning to Read Midrash, by Simi Peters, Urim 2004 | Copyright |

