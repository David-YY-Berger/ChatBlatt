"""Preview or replace the application databases from another cluster or a backup."""
import argparse
import gzip
import json
import os
from urllib.parse import urlsplit

from bson import json_util
from pymongo import MongoClient

from backend.common import Paths
from backend.db.DBFactory import DBFactory
from backend.db.DBWriteGuard import require_database_writes
from backend_pipeline.data_pipeline.backup_scripts.BackupDB import APP_DATABASES, archive_hash, backup_databases
from backend_pipeline.data_pipeline.backup_scripts.mongo_tools import require_tool, run_tool


def _cluster_id(client: MongoClient) -> str:
    identity = client.admin.command("hello").get("setName")
    if not identity:
        raise RuntimeError("Cannot verify cluster identity; an Atlas replica set is required.")
    return identity


def _require_atlas_admin(client: MongoClient) -> None:
    status = client.admin.command("connectionStatus")
    roles = status.get("authInfo", {}).get("authenticatedUserRoles", [])
    if not any(role.get("role") == "atlasAdmin" and role.get("db") == "admin" for role in roles):
        raise RuntimeError(
            "The destination must use a temporary Atlas admin database user for mongorestore."
        )


def _databases(client: MongoClient) -> list[str]:
    existing = set(client.list_database_names())
    return [name for name in APP_DATABASES if name in existing]


def _display_target(label: str, uri: str, client: MongoClient) -> list[str]:
    names = _databases(client)
    print(f"{label}: {urlsplit(uri).hostname}, replica set {_cluster_id(client)}")
    for name in APP_DATABASES:
        collections = client[name].list_collection_names()
        print(f"  {name}: {', '.join(sorted(collections)) or '(empty or absent)'}")
    return names


def _confirm(destination: str) -> None:
    print("Pause writes to BOTH source and destination; verify Atlas capacity and local backup space.")
    if input("Type PAUSED AND CAPACITY VERIFIED to continue: ").strip() != "PAUSED AND CAPACITY VERIFIED":
        raise RuntimeError("Cancelled: writes and capacity were not confirmed.")
    phrase = "REPLACE PRODUCTION" if destination == "prod" else "REPLACE TEST"
    if input(f"Type {phrase} to replace the application databases: ").strip() != phrase:
        raise RuntimeError("Cancelled: destination replacement was not confirmed.")


def _snapshot(client: MongoClient) -> dict:
    result = {}
    for db_name in APP_DATABASES:
        db = client[db_name]
        collections = {}
        for info in db.list_collections():
            name = info["name"]
            if name.startswith("system."):
                continue
            kind = info.get("type", "collection")
            if kind == "view":
                collections[name] = {"type": kind, "options": info.get("options", {})}
                continue
            indexes = []
            for index in db[name].list_indexes():
                definition = {key: value for key, value in index.items() if key not in ("v", "ns", "key")}
                definition["key"] = list(index["key"].items())
                indexes.append(json_util.dumps(definition, sort_keys=True))
            collections[name] = {
                "type": kind, "count": db[name].count_documents({}), "indexes": sorted(indexes)
            }
        result[db_name] = collections
    return result


def _backup_files(path: str) -> dict[str, tuple[str, bool]]:
    manifest_path = Paths.get_db_backup_manifest(path)
    result = {}
    if os.path.isfile(manifest_path):
        with open(manifest_path, encoding="utf-8") as file:
            manifest = json.load(file)
        if (manifest.get("format") != 1 or not isinstance(manifest.get("databases"), list)
                or not isinstance(manifest.get("scope"), list)
                or not isinstance(manifest.get("sha256"), dict)
                or not set(APP_DATABASES).issubset(manifest["scope"])):
            raise ValueError("Invalid backup manifest.")
        for name in APP_DATABASES:
            if name in manifest["databases"]:
                archive = Paths.get_db_backup_archive(path, name)
                if not os.path.isfile(archive) or os.path.getsize(archive) == 0:
                    raise ValueError(f"Backup archive for {name} is missing or empty.")
                if archive_hash(archive) != manifest["sha256"].get(name):
                    raise ValueError(f"Backup archive checksum mismatch for {name}.")
                with gzip.open(archive, "rb") as stream:
                    while stream.read(1024 * 1024):
                        pass
                result[name] = (archive, True)
    else:
        for name in APP_DATABASES:
            directory = Paths.get_db_backup_legacy_database(path, name)
            if not os.path.isdir(directory):
                continue
            files = os.listdir(directory)
            compressed = any(item.endswith(".bson.gz") for item in files)
            uncompressed = any(item.endswith(".bson") for item in files)
            if compressed and uncompressed:
                raise ValueError(f"{name} backup mixes compressed and uncompressed BSON.")
            if not compressed and not uncompressed:
                raise ValueError(f"{name} backup contains no BSON files.")
            suffix = ".bson.gz" if compressed else ".bson"
            metadata_suffix = ".metadata.json.gz" if compressed else ".metadata.json"
            for item in files:
                if item.endswith(suffix) and item[:-len(suffix)] + metadata_suffix not in files:
                    raise ValueError(f"{name} backup is missing collection metadata for {item}.")
            result[name] = (path, compressed)
    if not os.path.isfile(manifest_path) and set(result) != set(APP_DATABASES):
        raise ValueError("Backup must contain all three application databases.")
    return result


def _restore_args(name: str, path: str, compressed: bool) -> list[str]:
    args = ["--stopOnError", f"--nsInclude={name}.*"]
    if path.endswith(".archive.gz"):
        args.append(f"--archive={path}")
    else:
        args.append(path)
    if compressed:
        args.append("--gzip")
    return args


def _replace(client: MongoClient, uri: str, backup_path: str) -> None:
    files = _backup_files(backup_path)
    require_database_writes()
    require_tool("mongorestore")
    _require_atlas_admin(client)
    for name, (path, compressed) in files.items():
        run_tool("mongorestore", uri, [*_restore_args(name, path, compressed), "--dryRun"])
    for name in APP_DATABASES:
        db = client[name]
        for collection in db.list_collection_names():
            if not collection.startswith("system."):
                db.drop_collection(collection)
    for name in APP_DATABASES:
        if name not in files:
            continue
        path, compressed = files[name]
        run_tool("mongorestore", uri, _restore_args(name, path, compressed))
    print("Restore completed. Verify collection counts, indexes, GridFS and application searches.")


def copy(source: str, destination: str, apply: bool) -> None:
    DBFactory.get_target()
    if source == destination:
        raise ValueError("Source and destination must be different.")
    if apply:
        require_database_writes()
        require_tool("mongodump")
        require_tool("mongorestore")
    source_uri = DBFactory.get_mongo_uri(source)
    destination_uri = DBFactory.get_mongo_uri(destination, write=apply)
    with MongoClient(source_uri, serverSelectionTimeoutMS=10000) as src, \
            MongoClient(destination_uri, serverSelectionTimeoutMS=10000) as dst:
        if _cluster_id(src) == _cluster_id(dst):
            raise ValueError("Source and destination resolve to the same replica set.")
        if apply:
            _require_atlas_admin(dst)
        source_names = _display_target(f"Source ({source})", source_uri, src)
        destination_names = _display_target(f"Destination ({destination})", destination_uri, dst)
        if set(source_names) != set(APP_DATABASES):
            raise RuntimeError("Source must contain all three application databases.")
        if not apply:
            print("Preview only; use --apply to begin a guarded replacement.")
            return
        _confirm(destination)
        expected = _snapshot(src)
        source_backup = backup_databases(source_uri, source_names, f"copy source {source}", APP_DATABASES)
        destination_backup = backup_databases(
            destination_uri, destination_names, f"before replacing {destination}", APP_DATABASES
        )
        print(f"Destination recovery backup: {destination_backup}")
        _replace(dst, destination_uri, source_backup)
        actual = _snapshot(dst)
        if expected != actual:
            raise RuntimeError(
                f"Copied collection counts, indexes, or views do not match the source. "
                f"Destination backup: {destination_backup}"
            )
        print("Collection counts, indexes, and views match the source.")


def restore(path: str, apply: bool) -> None:
    target = DBFactory.get_target()
    _backup_files(path)
    if apply:
        require_database_writes()
        require_tool("mongodump")
        require_tool("mongorestore")
    uri = DBFactory.get_mongo_uri(target, write=apply)
    with MongoClient(uri, serverSelectionTimeoutMS=10000) as client:
        if apply:
            _require_atlas_admin(client)
        names = _display_target(f"Restore destination ({target})", uri, client)
        print(f"Backup to restore: {os.path.abspath(path)}")
        if not apply:
            print("Preview only; use --apply to begin a guarded replacement.")
            return
        _confirm(target)
        destination_backup = backup_databases(uri, names, f"before restoring {target}", APP_DATABASES)
        print(f"Destination recovery backup: {destination_backup}")
        _replace(client, uri, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    copy_parser = commands.add_parser("copy")
    copy_parser.add_argument("--source", required=True, choices=("prod", "test"))
    copy_parser.add_argument("--destination", required=True, choices=("prod", "test"))
    copy_parser.add_argument("--apply", action="store_true")
    restore_parser = commands.add_parser("restore")
    restore_parser.add_argument("backup_directory")
    restore_parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.command == "copy":
        copy(args.source, args.destination, args.apply)
    else:
        restore(args.backup_directory, args.apply)


if __name__ == "__main__":
    main()
