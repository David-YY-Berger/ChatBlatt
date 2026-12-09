import unittest
from unittest.mock import Mock

from backend.db.Collections import CollectionObjs
from backend.db.data_names.Books import Books
from backend.models_db.Enums import SourceType
from backend.models_db.SourceClasses.SourceContent import SourceContent
from backend_pipeline.data_pipeline.populator_scripts.populate_sefaria_sections import apply_section, prepare_section


class FakeDB:
    def __init__(self):
        self.docs = {}

    def find_one(self, collection, key):
        return self.docs.get((collection.name, key))

    def get_collection(self, collection):
        result = Mock()
        result.find_one.return_value = next((doc for (name, _), doc in self.docs.items()
                                            if name == collection.name), None)
        return result

    def insert(self, collection, doc):
        self.docs[(collection.name, doc["key"])] = dict(doc)

    def run_in_transaction(self, callback):
        old = self.docs.copy()
        try:
            return callback()
        except Exception:
            self.docs = old
            raise


class SectionPopulationTests(unittest.TestCase):
    def setUp(self):
        self.reader = Mock()
        self.reader.fetch_section.return_value = {
            "ref": "Mishnah Berakhot 1", "fetched_at": "today",
            "versions": {"en": {"versionTitle": "English"}, "he": {"versionTitle": "Hebrew"}},
            "segments": [{"ref": "Mishnah Berakhot 1:1", "content": ["en", "he"]}],
            "omissions": [{"ref": "Mishnah Berakhot 1:2", "missing": ["en"]}],
        }

    def test_registered_works_and_prepared_keys(self):
        self.assertEqual(len(Books.by_source(SourceType.MS)), 63)
        self.assertEqual(len(Books.by_source(SourceType.JT)), 39)
        prepared = prepare_section("MS", "Mishnah Berakhot", "Mishnah Berakhot 1", reader=self.reader)
        self.assertEqual(prepared["documents"][0]["key"], "MS_Mishnah Berakhot_0_1:1")
        self.assertEqual(prepared["omissions"][0]["missing"], ["en"])
        self.assertEqual(SourceContent(prepared["documents"][0]["key"], ["en", "he"]).get_sefaria_url(),
                         "https://www.sefaria.org/Mishnah_Berakhot.1.1")

    def test_population_is_idempotent_and_conflicts_are_rejected(self):
        prepared = prepare_section("MS", "Mishnah Berakhot", "Mishnah Berakhot 1", reader=self.reader)
        db = FakeDB()
        self.assertEqual(apply_section(db, prepared), 1)
        self.assertEqual(apply_section(db, prepared), 0)
        prepared["documents"][0]["content"] = ["different", "he"]
        with self.assertRaisesRegex(ValueError, "content conflict"):
            apply_section(db, prepared)
        prepared["edition"]["versions"] = {"en": {"versionTitle": "Other"}}
        with self.assertRaisesRegex(ValueError, "Edition conflict"):
            apply_section(db, prepared)

    def test_unattributed_existing_data_and_wrong_work_are_rejected(self):
        prepared = prepare_section("MS", "Mishnah Berakhot", "Mishnah Berakhot 1", reader=self.reader)
        db = FakeDB()
        db.insert(CollectionObjs.MS, {"key": "MS_Mishnah Berakhot_0_1:9", "content": ["a", "b"]})
        with self.assertRaisesRegex(ValueError, "without edition provenance"):
            apply_section(db, prepared)
        with self.assertRaises(ValueError):
            prepare_section("JT", "Mishnah Berakhot", "Mishnah Berakhot 1", reader=self.reader)
        self.reader.fetch_section.return_value["ref"] = "Mishnah Peah 1"
        with self.assertRaises(ValueError):
            prepare_section("MS", "Mishnah Berakhot", "Mishnah Berakhot 1", reader=self.reader)

    def test_kehati_is_preview_only(self):
        self.reader.fetch_kehati.return_value = {"text": ["comment"]}
        prepared = prepare_section("MS", "Mishnah Berakhot", "Mishnah Berakhot 1", reader=self.reader,
                                   kehati=True)
        db = FakeDB()
        apply_section(db, prepared)
        self.assertEqual(prepared["kehati"][0]["text"], ["comment"])
        self.assertFalse(any("kehati" in doc for doc in db.docs.values()))


if __name__ == "__main__":
    unittest.main()
