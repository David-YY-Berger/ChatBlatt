import json
from pathlib import Path

from backend.db.DBFactory import DBFactory
from backend.file_utils import OsFunctions
from backend.common import Paths


class DBParentClass:
    """Parent class providing db access and query loading."""

    db_api = None  # class-level attribute if needed
    queries = None

    @classmethod
    def initialize_class(cls):
        """Connect to the selected population database and load queries."""
        cls.db_api = DBFactory.get_population_db_mongo()
        cls.queries = cls._load_all_queries(
            Paths.QA_MONGO_QUERIES,
            Paths.DATA_CLEANUP_MONGO_QUERIES,
            Paths.DATA_ANALYSIS_MONGO_QUERIES
            # Add more paths here if needed
        )
        OsFunctions.create_dir_if_not_exists(Paths.TESTS_DIR)

    @staticmethod
    def _load_all_queries(*file_paths: str) -> dict:
        """Load and merge multiple JSON files into a single dict."""
        all_queries = {}
        for file_path in file_paths:
            if Path(file_path).exists():
                with open(file_path, "r", encoding="utf-8") as f:
                    queries = json.load(f)
                    all_queries.update(queries)  # merge, later files overwrite duplicates
            else:
                print(f"Warning: Query file {file_path} does not exist.")
        return all_queries

    def get_query(self, name: str) -> dict:
        """Retrieve a query by name."""
        if name not in self.queries:
            raise ValueError(f"Query '{name}' not found in queries.json")
        return self.queries[name]

    def setup(self):
        """Prepare an individual population operation."""

    def close(self):
        """Disconnect the population database."""
        self.db_api.disconnect()