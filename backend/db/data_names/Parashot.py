"""Parasha lookup from inclusive, canonical Torah verse ranges."""

import re

from backend.db.data_names.ParashotData import PARASHOT, VERSE_COUNTS


_ORDER = {name: index for index, (_, name, _, _, _) in enumerate(PARASHOT)}
_TORAH = {book for book, _, _, _, _ in PARASHOT}


def validate_parasha_component(component):
    if component == "0":
        return
    names = component.split("+")
    if any(name not in _ORDER for name in names):
        raise ValueError(f"Unknown parasha component: {component!r}")
    order = [_ORDER[name] for name in names]
    if order != sorted(set(order)):
        raise ValueError(f"Parashot must be unique and in Torah order: {component!r}")


def parashot_for_segment_refs(refs):
    if not refs:
        raise ValueError("At least one segment reference is required")
    names = set()
    book_seen = None
    for ref in refs:
        match = re.fullmatch(r"(.+?) (\d+):(\d+)", ref)
        if not match:
            raise ValueError(f"Expected a single verse reference: {ref!r}")
        book, chapter, verse = match.groups()
        if book_seen is not None and book != book_seen:
            raise ValueError("A passage cannot span different books")
        book_seen = book
        if book not in _TORAH:
            continue
        position = (int(chapter), int(verse))
        if not (1 <= position[0] <= len(VERSE_COUNTS[book]) and
                1 <= position[1] <= VERSE_COUNTS[book][position[0] - 1]):
            raise ValueError(f"Invalid Torah verse: {ref!r}")
        matches = [name for row_book, name, _, start, end in PARASHOT
                   if row_book == book and start <= position <= end]
        if len(matches) != 1:
            raise ValueError(f"No unique parasha range for {ref!r}")
        names.add(matches[0])
    return tuple(sorted(names, key=_ORDER.__getitem__))


def parasha_component_for_segment_refs(refs):
    names = parashot_for_segment_refs(refs)
    return "+".join(names) if names else "0"
