"""Populate explicitly named Sefaria sections; dry-run unless --apply is given."""

import argparse
import json
import re

from backend.db.Collections import CollectionObjs
from backend.db.data_names.Books import Books
from backend.models_db.Enums import SourceType
from backend_pipeline.data_pipeline.data_fetchers.SefariaVersionedSections import SefariaVersionedSections


_DEFAULTS = {
    "MS": ("Mishnah, ed. Romm, Vilna 1913", "Sefaria Community Translation"),
    "JT": ("The Jerusalem Talmud, edition by Heinrich W. Guggenheimer. Berlin, De Gruyter, 1999-2015",
           "The Jerusalem Talmud, translation and commentary by Heinrich W. Guggenheimer. Berlin, De Gruyter, 1999-2015"),
    "MD": ("Midrash Rabbah -- TE", "The Sefaria Midrash Rabbah, 2022"),
}


def prepare_section(source_type, work, ref, hebrew_version=None, english_version=None, reader=None,
                    kehati=False, kehati_version="Kehati Commentary; Jerusalem, 2016"):
    if source_type not in _DEFAULTS:
        raise ValueError(f"Unsupported source type: {source_type!r}")
    if kehati and source_type != "MS":
        raise ValueError("Kehati commentary is only available for Mishnah")
    book = Books.get_by_db_name(work)
    if book is None or book.source_type != SourceType[source_type]:
        raise ValueError(f"Work is not registered for {source_type}: {work!r}")
    if "_" in work:
        raise ValueError(f"Work name cannot contain underscores: {work!r}")
    defaults = _DEFAULTS[source_type]
    if work == "Mishnah Yadayim":
        defaults = (defaults[0], "Eighteen Treatises from the Mishna")
    reader = reader or SefariaVersionedSections()
    result = reader.fetch_section(ref, hebrew_version or defaults[0], english_version or defaults[1])
    if not result["ref"].startswith(work + " "):
        raise ValueError(f"Section {result['ref']!r} is not a simple section of {work!r}")
    documents = []
    for segment in result["segments"]:
        section = segment["ref"][len(work) + 1:]
        if not re.fullmatch(r"\d+(?::\d+)+", section):
            raise ValueError(f"Unsupported segment address {segment['ref']!r}")
        documents.append({"key": f"{source_type}_{work}_0_{section}", "content": segment["content"]})
    if len(documents) > 200:
        raise ValueError("A section may contain at most 200 bilingual segments per transaction")
    edition_key = f"{source_type}_{work}"
    edition = {"_id": edition_key, "key": edition_key, "source_type": source_type,
               "work": work, "versions": result["versions"]}
    prepared = {"edition": edition, "documents": documents, "omissions": result["omissions"],
                "ref": result["ref"], "fetched_at": result["fetched_at"]}
    if kehati:
        prepared["kehati"] = [reader.fetch_kehati(segment["ref"], kehati_version)
                              for segment in result["segments"]]
    return prepared


def apply_section(db, prepared):
    """Atomically register the work's editions and insert/check one section."""
    edition = prepared["edition"]
    collection = CollectionObjs.get_col_obj_from_str(edition["source_type"])
    if collection is None:
        raise ValueError("Unknown source collection")

    def apply():
        existing_edition = db.find_one(CollectionObjs.SOURCE_EDITIONS, edition["key"])
        if existing_edition:
            if any(existing_edition.get(k) != edition[k] for k in ("source_type", "work", "versions")):
                raise ValueError(f"Edition conflict for {edition['key']!r}")
        else:
            prefix = f"{edition['source_type']}_{edition['work']}_"
            existing = db.get_collection(collection).find_one({"key": {"$regex": "^" + re.escape(prefix)}})
            if existing is not None:
                raise ValueError(f"Existing passages without edition provenance for {edition['key']!r}")
            db.insert(CollectionObjs.SOURCE_EDITIONS, edition)
        inserted = 0
        for document in prepared["documents"]:
            existing = db.find_one(collection, document["key"])
            if existing is not None:
                if existing.get("content") != document["content"]:
                    raise ValueError(f"Passage content conflict for {document['key']!r}")
            else:
                db.insert(collection, {"_id": document["key"], **document})
                inserted += 1
        return inserted

    return db.run_in_transaction(apply)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-type", choices=tuple(_DEFAULTS), required=True)
    parser.add_argument("--work", required=True, help="Canonical registered Sefaria index title")
    parser.add_argument("--ref", action="append", required=True, help="Explicit bottom-level section; repeatable")
    parser.add_argument("--hebrew-version")
    parser.add_argument("--english-version")
    parser.add_argument("--kehati", action="store_true", help="Fetch, but never store, Hebrew Kehati commentary")
    parser.add_argument("--kehati-version", default="Kehati Commentary; Jerusalem, 2016")
    parser.add_argument("--apply", action="store_true", help="Write to the configured population database")
    args = parser.parse_args(argv)
    reader = SefariaVersionedSections()
    prepared = [prepare_section(args.source_type, args.work, ref, args.hebrew_version,
                                args.english_version, reader, args.kehati, args.kehati_version)
                for ref in args.ref]
    if len({item["ref"] for item in prepared}) != len(prepared):
        raise ValueError("Duplicate section references")
    if args.apply:
        from backend.db.DBFactory import DBFactory
        db = DBFactory.get_population_db_mongo()
        try:
            for item in prepared:
                item["inserted"] = apply_section(db, item)
        finally:
            db.disconnect()
    print(json.dumps({"applied": args.apply, "sections": prepared}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
