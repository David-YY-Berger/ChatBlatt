"""Read explicitly selected Sefaria sections without writing to the database."""

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import re
import time
from urllib.parse import quote

import requests


class SefariaVersionedSections:
    BASE_URL = "https://www.sefaria.org/api/v3/texts/"

    def __init__(self, session=None):
        self.session = session or requests.Session()

    def _get(self, ref, versions):
        params = [("version", f"{language}|{title}") for language, title in versions]
        params += [("fill_in_missing_segments", "0"), ("return_format", "default")]
        for attempt in range(3):
            try:
                response = self.session.get(self.BASE_URL + quote(ref, safe=""),
                                            params=params, timeout=30)
                if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    retry_after = response.headers.get("Retry-After", "")
                    if retry_after.isdigit():
                        delay = int(retry_after)
                    elif retry_after:
                        retry_time = parsedate_to_datetime(retry_after)
                        if retry_time.tzinfo is None:
                            raise ValueError(f"Invalid Retry-After header: {retry_after!r}")
                        delay = max(0, (retry_time - datetime.now(timezone.utc)).total_seconds())
                    else:
                        delay = 2 ** attempt
                    if delay > 30:
                        raise ValueError(f"Retry-After exceeds 30 seconds for {ref!r}: {retry_after}")
                    time.sleep(delay)
                    continue
                response.raise_for_status()
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
                continue
            data = response.json()
            if not isinstance(data, dict) or data.get("error") or data.get("warnings"):
                raise ValueError(f"Sefaria error or warning for {ref!r}: {data}")
            return data
        raise RuntimeError(f"Sefaria retries exhausted for {ref!r}")

    @staticmethod
    def _normalize_ref(ref):
        match = re.fullmatch(r"(.+?)[ .](\d+(?:[.:]\d+)*)", ref.replace("_", " "))
        if not match:
            raise ValueError(f"Expected a numeric bottom-level section reference: {ref!r}")
        return match.group(1), match.group(2).replace(".", ":")

    def fetch_section(self, ref, hebrew_version, english_version):
        data = self._get(ref, [("hebrew", hebrew_version), ("english", english_version)])
        if self._normalize_ref(ref) != self._normalize_ref(data.get("ref", "")):
            raise ValueError(f"Sefaria resolved {ref!r} to a different section: {data.get('ref')!r}")
        sections = data.get("sections")
        depth = data.get("textDepth")
        if not isinstance(sections, list) or not isinstance(depth, int) or len(sections) != depth - 1:
            raise ValueError(f"Expected a bottom-level section for {ref!r}")
        if sections != data.get("toSections"):
            raise ValueError(f"Section ranges are not supported: {ref!r}")

        wanted = {"he": hebrew_version, "en": english_version}
        selected = {}
        for version in data.get("versions", []):
            lang = version.get("actualLanguage")
            if lang not in wanted or version.get("versionTitle") != wanted[lang] or lang in selected:
                raise ValueError(f"Unexpected or duplicate version in {ref!r}")
            selected[lang] = version
        if set(selected) != set(wanted):
            raise ValueError(f"Requested versions missing for {ref!r}")

        texts = {lang: version.get("text") for lang, version in selected.items()}
        for lang, text in texts.items():
            if not isinstance(text, list) or not text or not all(isinstance(item, str) for item in text):
                raise ValueError(f"Unexpected {lang} text structure for {ref!r}")
        if len(texts["en"]) != len(texts["he"]):
            raise ValueError(f"Unequal version lengths for {ref!r}")

        segments, omissions = [], []
        for number, (english, hebrew) in enumerate(zip(texts["en"], texts["he"]), 1):
            segment_ref = f"{data['ref']}:{number}"
            missing = [lang for lang, text in (("en", english), ("he", hebrew)) if not text.strip()]
            if missing:
                omissions.append({"ref": segment_ref, "missing": missing})
            else:
                segments.append({"ref": segment_ref, "content": [english, hebrew]})
        metadata_fields = ("versionTitle", "actualLanguage", "license", "versionSource", "versionNotes")
        return {
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "ref": data["ref"],
            "versions": {lang: {field: version.get(field) for field in metadata_fields}
                         for lang, version in selected.items()},
            "segments": segments,
            "omissions": omissions,
        }

    def fetch_kehati(self, mishnah_ref, version="Kehati Commentary; Jerusalem, 2016"):
        if not mishnah_ref.startswith("Mishnah "):
            raise ValueError("Kehati is supported only for explicit Mishnah segment references")
        ref = "Kehati on " + mishnah_ref
        data = self._get(ref, [("hebrew", version)])
        if self._normalize_ref(ref) != self._normalize_ref(data.get("ref", "")):
            raise ValueError(f"Unexpected Kehati reference for {mishnah_ref!r}")
        versions = data.get("versions", [])
        if len(versions) != 1 or versions[0].get("versionTitle") != version or versions[0].get("actualLanguage") != "he":
            raise ValueError(f"Requested Kehati version missing for {mishnah_ref!r}")
        text = versions[0].get("text")
        if not isinstance(text, list) or not all(isinstance(item, str) for item in text):
            raise ValueError(f"Unexpected Kehati text structure for {mishnah_ref!r}")
        return {"ref": data["ref"], "text": text,
                "version": {field: versions[0].get(field) for field in
                            ("versionTitle", "actualLanguage", "license", "versionSource", "versionNotes")}}
