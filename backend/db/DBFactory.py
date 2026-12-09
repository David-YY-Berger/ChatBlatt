# bs'd
from urllib.parse import parse_qsl, quote_plus, urlsplit, urlunsplit

from backend.db.DBapiMongoDB import DBapiMongoDB
from backend.db.DBWriteGuard import require_database_writes
from system_common.SystemFunctions import get_secret


_DEPLOYMENTS = {
    "streamlit_prod": "prod",
    "railway_prod": "prod",
    "streamlit_testing": "test",
}
_SETTINGS = {
    "prod": ("DB_URI", "DB_BT_USERNAME", "DB_BT_PASSWORD",
             "DB_READ_ONLY_USERNAME", "DB_READ_ONLY_PASSWORD"),
    "test": ("TEST_DB_URI", "TEST_DB_USERNAME", "TEST_DB_PASSWORD",
             "TEST_DB_READ_ONLY_USERNAME", "TEST_DB_READ_ONLY_PASSWORD"),
}


class DBFactory:
    @staticmethod
    def get_target() -> str:
        setup = get_secret("DEPLOYMENT_SETUP")
        if not isinstance(setup, str) or setup.strip() not in _DEPLOYMENTS:
            raise ValueError(
                "DEPLOYMENT_SETUP must be streamlit_prod, streamlit_testing, or railway_prod."
            )
        return _DEPLOYMENTS[setup.strip()]

    @staticmethod
    def get_mongo_uri(target: str, *, write: bool = False) -> str:
        if target not in _SETTINGS:
            raise ValueError("Database target must be prod or test.")
        if write:
            require_database_writes()
        uri_name, writer_name, writer_password, reader_name, reader_password = _SETTINGS[target]
        username_name, password_name = (
            (writer_name, writer_password) if write else (reader_name, reader_password)
        )
        uri = get_secret(uri_name)
        username = get_secret(username_name)
        password = get_secret(password_name)
        for name, value in ((uri_name, uri), (username_name, username), (password_name, password)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Missing database setting: {name}")

        parts = urlsplit(uri.strip())
        if parts.scheme not in ("mongodb", "mongodb+srv") or not parts.netloc:
            raise ValueError(f"{uri_name} must be a MongoDB connection URI.")
        if "@" in parts.netloc:
            raise ValueError(f"{uri_name} must not contain credentials.")
        auth_sources = [value for key, value in parse_qsl(parts.query, keep_blank_values=True)
                        if key.lower() == "authsource"]
        if auth_sources and auth_sources != ["admin"]:
            raise ValueError(f"{uri_name} must use authSource=admin for Atlas password users.")
        query = parts.query
        if not auth_sources:
            query = f"{query}&authSource=admin" if query else "authSource=admin"
        netloc = f"{quote_plus(username)}:{quote_plus(password)}@{parts.netloc}"
        return urlunsplit((parts.scheme, netloc, parts.path or "/", query, parts.fragment))

    @staticmethod
    def get_prod_mongo_uri() -> str:
        return DBFactory.get_mongo_uri(DBFactory.get_target())

    @staticmethod
    def get_population_mongo_uri() -> str:
        target = DBFactory.get_target()
        uri = DBFactory.get_mongo_uri(target, write=True)
        if target == "prod":
            print("Population credentials can create indexes and modify production data.")
            if input("Type WRITE PRODUCTION to continue: ").strip() != "WRITE PRODUCTION":
                raise RuntimeError("Cancelled: production writes were not confirmed.")
        return uri

    @staticmethod
    def get_prod_db_mongo() -> DBapiMongoDB:
        return DBapiMongoDB(DBFactory.get_prod_mongo_uri(), ensure_indexes=False)

    @staticmethod
    def get_population_db_mongo() -> DBapiMongoDB:
        return DBapiMongoDB(DBFactory.get_population_mongo_uri(), ensure_indexes=True)

    @staticmethod
    def run_mongo_dump():
        from backend_pipeline.data_pipeline.backup_scripts.BackupDB import backup_all

        return backup_all()
