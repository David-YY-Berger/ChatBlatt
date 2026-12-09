import contextlib
import io
import runpy
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from backend.db.DBFactory import DBFactory
from backend.db.data_names.Books import Books
from backend_pipeline.QA.Tests.test_populate_lmm_data import TestsPopulateEntityRelGraphFromJson
from backend_pipeline.data_pipeline.populator_scripts import run_populator
from backend_pipeline.data_pipeline.populator_scripts import EntityPipelineRunner as pipeline
from backend_pipeline.data_pipeline.populator_scripts.merge_scripts.DBApplyMergeDecisions import DBApplyMergeDecisions


SCRIPTS = Path(__file__).resolve().parents[2] / "data_pipeline" / "one_time_scripts"


class MaintenanceEntrypointTests(unittest.TestCase):
    def test_pipeline_runs_operation_without_unittest_constructor(self):
        populator = MagicMock()
        cls = MagicMock(return_value=populator)
        runner = pipeline.EntityPipelineRunner(books=[Books.GENESIS])
        with patch.dict(pipeline._STEP_CLASS, {pipeline.Step.ENTITY_REL_GRAPH: cls}), \
             contextlib.redirect_stdout(io.StringIO()):
            runner.run_step(pipeline.Step.ENTITY_REL_GRAPH, pipeline.Stage.POPULATE_ONLY)
        cls.assert_called_once_with()
        cls.initialize_class.assert_called_once_with()
        populator.setup.assert_called_once_with()
        populator.populate_entities_and_rels_from_jsons.assert_called_once_with()
        populator.pydantic_caller.close.assert_called_once_with()
        self.assertTrue(runner.results[0].ok)

    def test_populator_command_runs_explicit_operation_and_closes(self):
        class_path = (
            "backend_pipeline.data_pipeline.populator_scripts.merge_scripts."
            "DBApplyMergeDecisions.DBApplyMergeDecisions"
        )
        for apply in (False, True):
            with self.subTest(apply=apply):
                db = MagicMock()
                with patch.object(DBApplyMergeDecisions, "db_api", db), \
                     patch.object(DBApplyMergeDecisions, "initialize_class") as initialize, \
                     patch.object(DBApplyMergeDecisions, "apply_merge_decisions", autospec=True) as operation:
                    run_populator.main([class_path, "apply_merge_decisions"] + (["--apply"] if apply else []))
                initialize.assert_called_once_with()
                self.assertEqual(operation.call_args.args[0].dry_run, not apply)
                db.disconnect.assert_called_once_with()

    def test_populator_command_rejects_lifecycle_before_connection(self):
        class_path = (
            "backend_pipeline.data_pipeline.populator_scripts.merge_scripts."
            "DBApplyMergeDecisions.DBApplyMergeDecisions"
        )
        with patch.object(DBApplyMergeDecisions, "initialize_class") as initialize, \
             contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run_populator.main([class_path, "close"])
        initialize.assert_not_called()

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

    def test_live_checks_are_skipped_before_setup(self):
        from backend_pipeline.QA.Tests.test_db_health import DatabaseHealthTests
        from backend_pipeline.QA.Tests.test_questions_from_csv import QuerysFromCSVTests

        for cls, method in (
            (DatabaseHealthTests, "test_basic_functions_with_db"),
            (QuerysFromCSVTests, "test_print_query_from_csv"),
        ):
            with self.subTest(test=method), patch.object(cls, "setUpClass") as setup:
                result = unittest.TestResult()
                unittest.TestSuite([cls(method)]).run(result)
                setup.assert_not_called()
                self.assertEqual(len(result.skipped), 1)


if __name__ == "__main__":
    unittest.main()
