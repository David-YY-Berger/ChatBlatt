import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests

from backend.db.Collections import CollectionObjs
from backend.db.interface_parts.source_content_interface import SourceContentInterfaceMixin
from backend.models_db.SourceClasses.SourceContent import SourceContent
from backend_pipeline.data_pipeline.data_fetchers.SefariaFetcher import SefariaFetcher
from backend_pipeline.data_pipeline.populator_scripts.DBPopulateSourceContent import DBPopulateSourceContent


class TestSefariaPassages(unittest.TestCase):
    def test_tanach_preserves_exact_segments_across_chapters(self):
        fetcher = SefariaFetcher()
        fetcher.fetch_text_unit = Mock(side_effect=[
            {"text": ["a", "omit", "c"], "he": ["A", "omit", "C"]},
            {"text": ["d", "e"], "he": ["D", "E"]},
        ])
        passage = {
            "type": "biblical-story",
            "full_ref": "Genesis 1:1-2:2",
            "ref_list": ["Genesis 1:1", "Genesis 1:3", "Genesis 2:2"],
        }
        source = fetcher.fetch_sefaria_passage_as_Source_from_data(passage)
        self.assertEqual(source.key, "TN_Genesis_0_1:1-2:2")
        self.assertEqual(source.content, ["a c e", "A C E"])
        self.assertEqual(fetcher.fetch_text_unit.call_count, 2)

    def test_bavli_uses_segment_list_across_multiple_dafim(self):
        fetcher = SefariaFetcher()
        fetcher.fetch_text_unit = Mock(side_effect=[
            {"text": ["a", "b"], "he": ["A", "B"]},
            {"text": ["c"], "he": ["C"]},
            {"text": ["d", "e"], "he": ["D", "E"]},
        ])
        source = fetcher.fetch_sefaria_passage_as_Source_from_data({
            "type": "Sugya", "full_ref": "Bava Batra 2a:2-3a:1",
            "ref_list": ["Bava Batra 2a:2", "Bava Batra 2b:1", "Bava Batra 3a:1"],
        })
        self.assertEqual(source.key, "BT_Bava Batra_0_2a:2-3a:1")
        self.assertEqual(source.content, ["b c d", "B C D"])

    def test_tanach_chapter_range_uses_segment_list(self):
        fetcher = SefariaFetcher()
        fetcher.fetch_text_unit = Mock(return_value={"text": ["en"], "he": ["he"]})
        source = fetcher.fetch_sefaria_passage_as_Source_from_data({
            "type": "biblical-story", "full_ref": "Ezekiel 21\u201324",
            "ref_list": ["Ezekiel 21:1", "Ezekiel 24:1"],
        })
        self.assertEqual(source.key, "TN_Ezekiel_0_21\u201324")
        self.assertEqual(source.content, ["en en", "he he"])

    def test_missing_segments_and_bad_references_fail(self):
        fetcher = SefariaFetcher()
        fetcher.fetch_text_unit = Mock(return_value={"text": ["a"], "he": []})
        base = {"type": "Mishnah", "full_ref": "Berakhot 2a:1", "ref_list": ["Berakhot 2a:1"]}
        with self.assertRaisesRegex(ValueError, "Missing or invalid he"):
            fetcher.fetch_sefaria_passage_as_Source_from_data(base)
        for refs in ([], ["Genesis 1:1"], ["Berakhot 2a:0"], ["not a reference"]):
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                fetcher.fetch_sefaria_passage_as_Source_from_data({**base, "ref_list": refs})
        for refs in (
            ["Berakhot 2a:2", "Berakhot 2a:3"],
            ["Berakhot 2a:1", "Berakhot 2a:1", "Berakhot 2a:3"],
            ["Berakhot 2a:1", "Berakhot 2a:4", "Berakhot 2a:3"],
        ):
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                fetcher.fetch_sefaria_passage_as_Source_from_data({
                    **base, "full_ref": "Berakhot 2a:1-3", "ref_list": refs,
                })

    @patch("backend_pipeline.data_pipeline.data_fetchers.SefariaFetcher.requests.get")
    def test_http_failure_is_propagated(self, get):
        get.return_value.raise_for_status.side_effect = requests.HTTPError("failed")
        with self.assertRaises(requests.HTTPError):
            SefariaFetcher().fetch_text_unit("Bava Batra", "2a")
        self.assertEqual(get.call_args.kwargs["timeout"], 30)


class TestSourcePopulation(unittest.TestCase):
    @patch("backend_pipeline.data_pipeline.data_fetchers.SefariaFetcher.requests.get")
    def test_population_from_index_is_idempotent(self, get):
        response = Mock()
        response.json.return_value = {"text": ["en1", "en2"], "he": ["he1", "he2"]}
        get.return_value = response
        records = [
            {"type": "biblical-story", "full_ref": "Genesis 1:1-2",
             "ref_list": ["Genesis 1:1", "Genesis 1:2"]},
            {"type": "Mishnah", "full_ref": "Berakhot 2a:1",
             "ref_list": ["Berakhot 2a:1"]},
        ]
        documents = {}
        db = Mock()
        db.exists.side_effect = lambda collection, key: (collection.name, key) in documents
        db.insert.side_effect = lambda collection, data: documents.update({(collection.name, data["key"]): data})
        writer = lambda source, ref, index: SourceContentInterfaceMixin.insert_source_content(db, source, ref, index)
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "passages.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump(records, file)
            with patch.dict(os.environ, {"SEFARIA_PASSAGES_JSON": path}):
                populator = DBPopulateSourceContent()
                populator.fetch_and_init_process_sefaria_passages(writer, 0)
                populator.fetch_and_init_process_sefaria_passages(writer, 0)
        self.assertEqual(len(documents), 2)
        self.assertEqual(documents[("TN", "TN_Genesis_0_1:1-2")]["content"], ["en1 en2", "he1 he2"])
        self.assertEqual(documents[("BT", "BT_Berakhot_0_2a:1")]["content"], ["en1", "he1"])
        self.assertEqual(db.insert.call_count, 2)

    def test_insert_two_fields_and_skip_existing(self):
        db = Mock()
        db.exists.return_value = False
        source = SourceContent("TN_Genesis_0_1:1", ["english", "hebrew"])
        SourceContentInterfaceMixin.insert_source_content(db, source)
        db.insert.assert_called_once_with(
            CollectionObjs.TN, {"key": source.key, "content": ["english", "hebrew"]}
        )
        db.insert.reset_mock()
        db.exists.return_value = True
        SourceContentInterfaceMixin.insert_source_content(db, source)
        db.insert.assert_not_called()
        db.exists.return_value = False
        standalone = SourceContent("MS_Berakhot_0_1:1", ["english", "hebrew"])
        SourceContentInterfaceMixin.insert_source_content(db, standalone)
        db.insert.assert_called_once_with(
            CollectionObjs.MS, {"key": standalone.key, "content": standalone.content}
        )

    @patch.object(DBPopulateSourceContent, "load_references_from_local_json")
    @patch("backend_pipeline.data_pipeline.populator_scripts.DBPopulateSourceContent.SefariaFetcher")
    def test_failure_reports_original_index_and_stops_writes(self, fetcher_class, load):
        load.return_value = [{"full_ref": "first"}, {"full_ref": "bad"}, {"full_ref": "last"}]
        source = SourceContent("TN_Genesis_0_1:1", ["en", "he"])

        def fetch(ref):
            if ref["full_ref"] == "bad":
                raise ValueError("bad passage")
            return source

        fetcher_class.return_value.fetch_sefaria_passage_as_Source_from_data.side_effect = fetch
        write = Mock()
        with self.assertRaisesRegex(RuntimeError, "passage index 6"):
            DBPopulateSourceContent().fetch_and_init_process_sefaria_passages(write, 5)
        write.assert_called_once_with(source, {"full_ref": "first"}, 5)


if __name__ == "__main__":
    unittest.main()
