import json
import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from backend.db.Collections import CollectionObjs
from backend.db.DBFactory import DBFactory
from backend.db.DBapiMongoDB import DBapiMongoDB
from backend.db.mongo_parts.similarity_index_mixin import SimilarityIndexMongoMixin
from backend_pipeline.data_pipeline.backup_scripts import TransferDB
from backend_pipeline.data_pipeline.backup_scripts import mongo_tools
from backend_pipeline.data_pipeline.backup_scripts.BackupDB import archive_hash


class DatabaseConfigurationTests(unittest.TestCase):
    def test_selected_environment_needs_only_its_reader_settings(self):
        for setup, target, prefix in (
            ("streamlit_prod", "prod", "DB"),
            ("railway_prod", "prod", "DB"),
            ("streamlit_testing", "test", "TEST_DB"),
        ):
            settings = {
                "DEPLOYMENT_SETUP": setup,
                f"{prefix}_URI": f"mongodb+srv://{target}.example.invalid/",
                f"{prefix}_READ_ONLY_USERNAME": "reader@name",
                f"{prefix}_READ_ONLY_PASSWORD": "p@ss word",
            }
            with self.subTest(setup=setup), patch("backend.db.DBFactory.get_secret", side_effect=settings.get):
                uri = DBFactory.get_prod_mongo_uri()
                self.assertIn(f"reader%40name:p%40ss+word@{target}.example.invalid", uri)
                self.assertIn("authSource=admin", uri)

    def test_missing_and_invalid_deployment_never_selects_production(self):
        for setup in (None, "", "testing", "null"):
            with self.subTest(setup=setup), \
                 patch("backend.db.DBFactory.get_secret", return_value=setup), \
                 self.assertRaisesRegex(ValueError, "DEPLOYMENT_SETUP"):
                DBFactory.get_target()

    def test_uri_cannot_contain_embedded_credentials(self):
        settings = {"DB_URI": "mongodb+srv://user:password@prod.example.invalid/",
                    "DB_READ_ONLY_USERNAME": "reader", "DB_READ_ONLY_PASSWORD": "password"}
        with patch("backend.db.DBFactory.get_secret", side_effect=settings.get), \
             self.assertRaisesRegex(ValueError, "must not contain credentials"):
            DBFactory.get_mongo_uri("prod")

    def test_missing_selected_settings_fail_without_using_other_target(self):
        settings = {"DEPLOYMENT_SETUP": "streamlit_testing",
                    "DB_URI": "mongodb+srv://prod.example.invalid/",
                    "DB_READ_ONLY_USERNAME": "reader", "DB_READ_ONLY_PASSWORD": "password"}
        with patch("backend.db.DBFactory.get_secret", side_effect=settings.get), \
             self.assertRaisesRegex(ValueError, "TEST_DB_URI"):
            DBFactory.get_prod_mongo_uri()

    def test_incorrect_authentication_database_is_rejected(self):
        settings = {"DB_URI": "mongodb+srv://prod.example.invalid/?authSource=Sources",
                    "DB_READ_ONLY_USERNAME": "reader", "DB_READ_ONLY_PASSWORD": "password"}
        with patch("backend.db.DBFactory.get_secret", side_effect=settings.get), \
             self.assertRaisesRegex(ValueError, "authSource=admin"):
            DBFactory.get_mongo_uri("prod")

    def test_writer_requires_explicit_false_and_selected_credentials(self):
        settings = {"TEST_DB_URI": "mongodb+srv://test.example.invalid/",
                    "TEST_DB_USERNAME": "writer", "TEST_DB_PASSWORD": "password"}
        with patch("backend.db.DBFactory.get_secret", side_effect=settings.get):
            for value in (None, "", "true", "null"):
                with self.subTest(value=value), \
                     patch("backend.db.DBWriteGuard.get_secret", return_value=value), \
                     self.assertRaisesRegex(RuntimeError, "EITZ_DB_READ_ONLY"):
                    DBFactory.get_mongo_uri("test", write=True)
            with patch("backend.db.DBWriteGuard.get_secret", return_value="false"):
                self.assertIn("writer:password@test.example.invalid",
                              DBFactory.get_mongo_uri("test", write=True))

    def test_collection_writes_and_gridfs_writes_obey_lock(self):
        instance = DBapiMongoDB.__wrapped__(ensure_indexes=False)
        raw = MagicMock()
        instance.dbs["Graphs"] = {"entities": raw}
        collection = instance.get_collection(CollectionObjs.ENTITIES)
        with patch("backend.db.DBWriteGuard.get_secret", return_value="true"):
            collection.find_one({})
            with self.assertRaises(RuntimeError):
                collection.delete_many({})
            with self.assertRaises(RuntimeError):
                collection.aggregate([{"$out": "other"}])
            with self.assertRaises(RuntimeError):
                SimilarityIndexMongoMixin().clear_similarity_index("faiss")
        raw.find_one.assert_called_once()
        raw.delete_many.assert_not_called()
        raw.aggregate.assert_not_called()

    def test_population_production_requires_confirmation(self):
        with patch.object(DBFactory, "get_target", return_value="prod"), \
             patch.object(DBFactory, "get_mongo_uri", return_value="uri"), \
             patch("builtins.input", return_value="no"), \
             self.assertRaisesRegex(RuntimeError, "not confirmed"):
            DBFactory.get_population_mongo_uri()


class TransferSafetyTests(unittest.TestCase):
    def test_destination_requires_atlas_admin_before_any_write(self):
        client = MagicMock()
        client.admin.command.return_value = {"authInfo": {
            "authenticatedUserRoles": [{"role": "readWrite", "db": "Sources"}]
        }}
        with self.assertRaisesRegex(RuntimeError, "temporary Atlas admin"):
            TransferDB._require_atlas_admin(client)
        client.admin.command.return_value["authInfo"]["authenticatedUserRoles"] = [
            {"role": "atlasAdmin", "db": "admin"}
        ]
        TransferDB._require_atlas_admin(client)

    def test_copy_rejects_non_admin_before_backup_or_replacement(self):
        src, dst = MagicMock(), MagicMock()
        src.__enter__.return_value, dst.__enter__.return_value = src, dst
        src.admin.command.return_value = {"setName": "source"}
        dst.admin.command.side_effect = lambda command: (
            {"setName": "destination"} if command == "hello" else
            {"authInfo": {"authenticatedUserRoles": [{"role": "readWrite", "db": "Sources"}]}}
        )
        with patch.object(DBFactory, "get_target", return_value="test"), \
             patch.object(DBFactory, "get_mongo_uri", return_value="mongodb://example.invalid"), \
             patch.object(TransferDB, "require_database_writes"), \
             patch.object(TransferDB, "require_tool"), \
             patch.object(TransferDB, "MongoClient", side_effect=[src, dst]), \
             patch.object(TransferDB, "backup_databases") as backup, \
             patch.object(TransferDB, "_replace") as replace, \
             self.assertRaisesRegex(RuntimeError, "temporary Atlas admin"):
            TransferDB.copy("prod", "test", True)
        backup.assert_not_called()
        replace.assert_not_called()
        dst.drop_database.assert_not_called()

    def test_same_replica_set_is_rejected_before_backup(self):
        src, dst = MagicMock(), MagicMock()
        src.admin.command.return_value = {"setName": "same"}
        dst.admin.command.return_value = {"setName": "same"}
        with patch.object(DBFactory, "get_target", return_value="test"), \
             patch.object(DBFactory, "get_mongo_uri", return_value="mongodb://example.invalid"), \
             patch.object(TransferDB, "MongoClient", side_effect=[src, dst]), \
             patch.object(TransferDB, "backup_databases") as backup, \
             self.assertRaisesRegex(ValueError, "same replica set"):
            src.__enter__.return_value = src
            dst.__enter__.return_value = dst
            TransferDB.copy("prod", "test", False)
        backup.assert_not_called()

    def test_destination_backup_failure_prevents_replacement(self):
        src, dst = MagicMock(), MagicMock()
        src.__enter__.return_value, dst.__enter__.return_value = src, dst
        src.admin.command.return_value = {"setName": "source"}
        dst.admin.command.return_value = {"setName": "destination"}
        with patch.object(DBFactory, "get_target", return_value="test"), \
             patch.object(DBFactory, "get_mongo_uri", return_value="mongodb://example.invalid"), \
             patch.object(TransferDB, "require_database_writes"), \
             patch.object(TransferDB, "require_tool"), \
             patch.object(TransferDB, "_require_atlas_admin"), \
             patch.object(TransferDB, "MongoClient", side_effect=[src, dst]), \
             patch.object(TransferDB, "_display_target", return_value=list(TransferDB.APP_DATABASES)), \
             patch.object(TransferDB, "_confirm"), \
             patch.object(TransferDB, "_snapshot", return_value={}), \
             patch.object(TransferDB, "backup_databases", side_effect=["source-backup", OSError("disk full")]), \
             patch.object(TransferDB, "_replace") as replace, \
             self.assertRaisesRegex(OSError, "disk full"):
            TransferDB.copy("prod", "test", True)
        replace.assert_not_called()
        dst.drop_database.assert_not_called()

    def test_copy_reports_snapshot_mismatch_after_replacement(self):
        src, dst = MagicMock(), MagicMock()
        src.__enter__.return_value, dst.__enter__.return_value = src, dst
        src.admin.command.return_value = {"setName": "source"}
        dst.admin.command.return_value = {"setName": "destination"}
        with patch.object(DBFactory, "get_target", return_value="test"), \
             patch.object(DBFactory, "get_mongo_uri", return_value="mongodb://example.invalid"), \
             patch.object(TransferDB, "require_database_writes"), \
             patch.object(TransferDB, "require_tool"), \
             patch.object(TransferDB, "_require_atlas_admin"), \
             patch.object(TransferDB, "MongoClient", side_effect=[src, dst]), \
             patch.object(TransferDB, "_display_target", return_value=list(TransferDB.APP_DATABASES)), \
             patch.object(TransferDB, "_confirm"), \
             patch.object(TransferDB, "_snapshot", side_effect=[{"count": 1}, {"count": 2}]), \
             patch.object(TransferDB, "backup_databases", side_effect=["source-backup", "destination-backup"]), \
             patch.object(TransferDB, "_replace") as replace, \
             self.assertRaisesRegex(RuntimeError, "Destination backup: destination-backup"):
            TransferDB.copy("prod", "test", True)
        replace.assert_called_once()

    def test_production_requires_distinct_confirmation(self):
        with patch("builtins.input", side_effect=["PAUSED AND CAPACITY VERIFIED", "REPLACE TEST"]), \
             self.assertRaisesRegex(RuntimeError, "not confirmed"):
            TransferDB._confirm("prod")

    def test_replace_drops_only_application_collections_and_restores_present_archives(self):
        files = {"Sources": ("sources.archive.gz", True), "Graphs": ("graphs.archive.gz", True)}
        client = MagicMock()
        databases = {name: MagicMock() for name in TransferDB.APP_DATABASES}
        client.__getitem__.side_effect = databases.__getitem__
        for db in databases.values():
            db.list_collection_names.return_value = ["old", "system.views"]
        with patch.object(TransferDB, "_backup_files", return_value=files), \
             patch.object(TransferDB, "require_database_writes"), \
             patch.object(TransferDB, "require_tool"), \
             patch.object(TransferDB, "_require_atlas_admin"), \
             patch.object(TransferDB, "run_tool") as run:
            TransferDB._replace(client, "secret-uri", "backup")
        client.drop_database.assert_not_called()
        for db in databases.values():
            db.drop_collection.assert_called_once_with("old")
        self.assertEqual(run.call_count, 4)
        self.assertIn("--dryRun", run.call_args_list[0].args[2])
        self.assertIn("--nsInclude=Sources.*", run.call_args_list[2].args[2])
        self.assertIn("--stopOnError", run.call_args_list[2].args[2])

    def test_invalid_archive_preflight_never_drops_collections(self):
        client = MagicMock()
        with patch.object(TransferDB, "_backup_files", return_value={"Sources": ("bad.archive.gz", True)}), \
             patch.object(TransferDB, "require_database_writes"), \
             patch.object(TransferDB, "require_tool"), \
             patch.object(TransferDB, "_require_atlas_admin"), \
             patch.object(TransferDB, "run_tool", side_effect=RuntimeError("invalid archive")), \
             self.assertRaisesRegex(RuntimeError, "invalid archive"):
            TransferDB._replace(client, "unused", "backup")
        client.__getitem__.assert_not_called()

    def test_legacy_and_partial_destination_backups_are_recognized(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in TransferDB.APP_DATABASES:
                (root / name).mkdir()
                (root / name / "example.bson").write_bytes(b"bson")
                (root / name / "example.metadata.json").write_text("{}", encoding="utf-8")
            self.assertEqual(set(TransferDB._backup_files(directory)), set(TransferDB.APP_DATABASES))
            (root / "Graphs" / "example.metadata.json").unlink()
            with self.assertRaisesRegex(ValueError, "missing collection metadata"):
                TransferDB._backup_files(directory)
            archive = root / "Sources.archive.gz"
            archive.write_bytes(gzip.compress(b"archive"))
            (root / "manifest.json").write_text(json.dumps({
                "format": 1, "scope": list(TransferDB.APP_DATABASES), "databases": ["Sources"],
                "sha256": {"Sources": archive_hash(str(archive))},
            }), encoding="utf-8")
            self.assertEqual(set(TransferDB._backup_files(directory)), {"Sources"})
            archive.write_bytes(gzip.compress(b"tampered"))
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                TransferDB._backup_files(directory)

    def test_tool_credentials_are_not_in_command_line_and_file_is_removed(self):
        secret_uri = "mongodb://username:secret@example.invalid"
        observed = []

        def run(args, check):
            config = Path(args[1].split("=", 1)[1])
            observed.append(config)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8"))["uri"], secret_uri)
            self.assertNotIn(secret_uri, " ".join(args))
            self.assertTrue(check)

        with patch.object(mongo_tools.shutil, "which", return_value="mongodump"), \
             patch.object(mongo_tools.subprocess, "run", side_effect=run):
            mongo_tools.run_tool("mongodump", secret_uri, ["--db=Sources"])
        self.assertFalse(observed[0].exists())


if __name__ == "__main__":
    unittest.main()
