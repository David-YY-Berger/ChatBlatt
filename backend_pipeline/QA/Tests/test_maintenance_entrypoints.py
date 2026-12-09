import contextlib
import io
import runpy
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from backend.db.DBFactory import DBFactory
from backend_pipeline.QA.Tests.test_populate_lmm_data import TestsPopulateEntityRelGraphFromJson


SCRIPTS = Path(__file__).resolve().parents[2] / "data_pipeline" / "one_time_scripts"


class MaintenanceEntrypointTests(unittest.TestCase):
    def test_graph_cleanup_requires_apply(self):
        for flag in (False, True):
            with self.subTest(apply=flag):
                db = MagicMock()
                argv = ["script"] + (["--apply"] if flag else [])
                with patch("sys.argv", argv), \
                     patch.object(DBFactory, "get_population_db_mongo", return_value=db) as connect, \
                     contextlib.redirect_stdout(io.StringIO()):
                    runpy.run_path(str(SCRIPTS / "clean_entity_rel_graph.py"), run_name="__main__")
                self.assertEqual(connect.call_count, int(flag))
                self.assertEqual(db.drop_all_entities.call_count, int(flag))
                self.assertEqual(db.drop_all_rels.call_count, int(flag))
                self.assertEqual(db.drop_all_source_metadata.call_count, int(flag))

    def test_source_trimming_requires_apply(self):
        for flag in (False, True):
            with self.subTest(apply=flag):
                db = MagicMock()
                collection = db.get_collection.return_value
                collection.count_documents.return_value = 1
                argv = ["script"] + (["--apply"] if flag else [])
                with patch("sys.argv", argv), \
                     patch.object(DBFactory, "get_population_db_mongo", return_value=db), \
                     contextlib.redirect_stdout(io.StringIO()):
                    runpy.run_path(str(SCRIPTS / "trim_source_content_to_en_heb.py"), run_name="__main__")
                self.assertEqual(collection.update_many.call_count, 2 * int(flag))

    def test_family_cleanup_requires_apply_and_explicit_key(self):
        for flag in (False, True):
            with self.subTest(apply=flag):
                db = MagicMock()
                db.get_collection.return_value.find_one.return_value = {"key": "target"}
                db.get_collection.return_value.find.return_value = []
                db.run_in_transaction.side_effect = lambda callback: callback()
                argv = ["script", "target"] + (["--apply"] if flag else [])
                with patch("sys.argv", argv), \
                     patch.object(DBFactory, "get_population_mongo_uri", return_value="unused"), \
                     patch.object(DBFactory, "get_prod_mongo_uri", return_value="unused"), \
                     patch("backend.db.DBapiMongoDB.DBapiMongoDB", return_value=db), \
                     contextlib.redirect_stdout(io.StringIO()):
                    runpy.run_path(str(SCRIPTS / "remove_entity_family_relationships.py"), run_name="__main__")
                self.assertEqual(db.run_in_transaction.call_count, int(flag))

        with patch("sys.argv", ["script", "--apply"]), \
             patch.object(DBFactory, "get_population_mongo_uri", return_value="unused"), \
             patch.object(DBFactory, "get_prod_mongo_uri", return_value="unused"), \
             patch("backend.db.DBapiMongoDB.DBapiMongoDB", return_value=MagicMock()), \
             self.assertRaisesRegex(ValueError, "entity key"):
            runpy.run_path(str(SCRIPTS / "remove_entity_family_relationships.py"), run_name="__main__")

    def test_destructive_graph_test_is_skipped_before_setup(self):
        suite = unittest.TestSuite([TestsPopulateEntityRelGraphFromJson("test_populate_graph")])
        result = unittest.TestResult()
        with patch.object(TestsPopulateEntityRelGraphFromJson, "setUpClass") as setup:
            suite.run(result)
        setup.assert_not_called()
        self.assertEqual(len(result.skipped), 1)


if __name__ == "__main__":
    unittest.main()
