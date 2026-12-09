import re
from urllib.parse import quote

import requests

from backend.models_db.Enums import SourceType
from backend.models_db.SourceClasses.SourceClass import SourceClass
from backend.models_db.SourceClasses.SourceContent import SourceContent


class SefariaFetcher:
    """Fetch passage segments from Sefaria's texts API."""

    TEXTS_BASE_URL = "https://www.sefaria.org/api/texts"
    _SEGMENT = re.compile(r"^(.+?)\s+(\d+[ab]|\d+):(\d+)$")
    _FULL_REF = re.compile(
        r"^(.+?)\s+((\d+[ab]|\d+):(\d+)(?:[-\u2013\u2014](?:(\d+[ab]|\d+):)?(\d+))?)$"
    )
    _CHAPTER_REF = re.compile(r"^(.+?)\s+((\d+)(?:[-\u2013\u2014](\d+))?)$")
    _PASSAGE_TYPES = {
        "Mishnah": SourceType.BT,
        "Sugya": SourceType.BT,
        "biblical-story": SourceType.TN,
    }

    def fetch_text_unit(self, book: str, unit: str) -> dict:
        """Fetch one chapter or daf side; errors are not treated as empty text."""
        reference = quote(f"{book}.{unit}", safe=".")
        response = requests.get(
            f"{self.TEXTS_BASE_URL}/{reference}", params={"context": 0}, timeout=30
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or "error" in data:
            raise ValueError(f"Sefaria returned invalid data for {book} {unit}: {data}")
        return data

    def fetch_sefaria_passage_as_Source_from_data(self, json_data: dict) -> SourceContent:
        passage_type = json_data["type"]
        if passage_type not in self._PASSAGE_TYPES:
            raise ValueError(f"Unknown passage type {passage_type!r}")
        source_type = self._PASSAGE_TYPES[passage_type]
        full_ref = json_data["full_ref"]
        match = self._FULL_REF.fullmatch(full_ref)
        chapter_match = self._CHAPTER_REF.fullmatch(full_ref) if source_type == SourceType.TN else None
        if match:
            book, section, start_unit, start_number, end_unit, end_number = match.groups()
        elif chapter_match:
            book, section, start_unit, end_unit = chapter_match.groups()
            start_number = end_number = None
        else:
            raise ValueError(f"Invalid passage reference {full_ref!r}")

        ref_list = json_data["ref_list"]
        if not isinstance(ref_list, list) or not ref_list:
            raise ValueError(f"Passage {full_ref!r} has no segment references")

        segments = []
        for ref in ref_list:
            segment = self._SEGMENT.fullmatch(ref) if isinstance(ref, str) else None
            if not segment:
                raise ValueError(f"Invalid segment reference {ref!r} in {full_ref!r}")
            segment_book, unit, number = segment.groups()
            if segment_book != book or (source_type == SourceType.BT) != unit.endswith(("a", "b")):
                raise ValueError(f"Segment {ref!r} does not belong to {full_ref!r}")
            index = int(number) - 1
            if index < 0:
                raise ValueError(f"Invalid segment number in {ref!r}")
            segments.append((unit, index))

        if start_number is None:
            endpoints_match = segments[0][0] == start_unit and segments[-1][0] == (end_unit or start_unit)
        else:
            start = (start_unit, int(start_number) - 1)
            end = (end_unit or start_unit, int(end_number or start_number) - 1)
            endpoints_match = segments[0] == start and segments[-1] == end
        if not endpoints_match:
            raise ValueError(f"Segment endpoints do not match {full_ref!r}")

        def segment_order(segment):
            unit, index = segment
            if source_type == SourceType.BT:
                return int(unit[:-1]) * 2 + (unit[-1] == "b"), index
            return int(unit), index

        if any(segment_order(a) >= segment_order(b) for a, b in zip(segments, segments[1:])):
            raise ValueError(f"Segments are not in passage order in {full_ref!r}")

        units = {}
        english, hebrew = [], []
        for ref, (unit, index) in zip(ref_list, segments):
            if unit not in units:
                units[unit] = self.fetch_text_unit(book, unit)
            data = units[unit]
            for field, output in (("text", english), ("he", hebrew)):
                values = data.get(field)
                if not isinstance(values, list) or index >= len(values) or not isinstance(values[index], str):
                    raise ValueError(f"Missing or invalid {field} for segment {ref!r}")
                output.append(values[index])

        key = SourceClass.get_key_from_details(source_type, book, 0, section)
        return SourceContent(key=key, content=[" ".join(english), " ".join(hebrew)])
