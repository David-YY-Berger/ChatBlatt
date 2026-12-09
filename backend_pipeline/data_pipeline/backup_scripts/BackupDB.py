"""Back up all accessible non-system databases on the selected deployment.

Run from the repository root:
    python -m backend_pipeline.data_pipeline.backup_scripts.BackupDB
"""
import json
import hashlib
import os
from datetime import datetime

from pymongo import MongoClient

from backend.common import Paths
from backend.db.DBFactory import DBFactory
from backend_pipeline.data_pipeline.backup_scripts.mongo_tools import run_tool

SYSTEM_DATABASES = frozenset(("admin", "config", "local"))
APP_DATABASES = ("Sources", "Graphs", "Faiss")


def archive_hash(path: str) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def backup_databases(uri: str, db_names: list[str], label: str, scope: tuple[str, ...]) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    backup_dir = Paths.get_db_backup_dir(stamp)
    os.makedirs(backup_dir, exist_ok=False)
    hashes = {}
    for db_name in sorted(db_names):
        archive = Paths.get_db_backup_archive(backup_dir, db_name)
        run_tool("mongodump", uri, [f"--db={db_name}", f"--archive={archive}", "--gzip"])
        if not os.path.isfile(archive) or os.path.getsize(archive) == 0:
            raise RuntimeError(f"Backup archive missing or empty for {db_name}; backup is incomplete.")
        hashes[db_name] = archive_hash(archive)

    manifest = {
        "format": 1, "databases": sorted(db_names), "scope": sorted(scope),
        "sha256": hashes, "label": label,
    }
    with open(Paths.get_db_backup_manifest(backup_dir), "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)
    with open(Paths.get_db_backup_readme(backup_dir), "w", encoding="utf-8") as file:
        file.write(f"# Backup {stamp}\n\nPurpose: {label}\n\nDatabases: "
                   + (", ".join(sorted(db_names)) or "(none)") + "\n")
    print(f"Backup completed: {backup_dir}")
    return backup_dir


def backup_all() -> str:
    target = DBFactory.get_target()
    uri = DBFactory.get_mongo_uri(target)
    with MongoClient(uri, serverSelectionTimeoutMS=10000) as client:
        names = [name for name in client.list_database_names() if name not in SYSTEM_DATABASES]
        for name in APP_DATABASES:
            client[name].list_collection_names()
    return backup_databases(uri, names, f"{target} selected deployment", tuple(set(names) | set(APP_DATABASES)))


if __name__ == "__main__":
    backup_all()
