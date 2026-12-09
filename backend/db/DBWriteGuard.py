from system_common.SystemFunctions import get_secret


def require_database_writes() -> None:
    value = get_secret("EITZ_DB_READ_ONLY")
    if not isinstance(value, str) or value.strip().lower() != "false":
        raise RuntimeError("Database writes require EITZ_DB_READ_ONLY=false.")
