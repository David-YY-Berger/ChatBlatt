"""Run the isolated unit and integration test suites."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEST_DIRECTORIES = (
    ROOT / "frontend" / "tests",
    ROOT / "backend_pipeline" / "QA" / "Tests",
    ROOT / "backend_pipeline" / "data_pipeline" / "populator_scripts" / "merge_scripts",
)


def main() -> int:
    os.chdir(ROOT)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    os.environ["DEPLOYMENT_SETUP"] = "streamlit_testing"
    os.environ["EITZ_DB_READ_ONLY"] = "true"
    os.environ["GA4_API_SECRET"] = ""
    for name in tuple(os.environ):
        if name.startswith(("DB_", "TEST_DB_")):
            os.environ.pop(name, None)

    node = shutil.which("node")
    if node is None:
        print("Node.js is required to run the browser metrics tests.", file=sys.stderr)
        return 1

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for test_directory in TEST_DIRECTORIES:
        if not test_directory.is_dir():
            raise FileNotFoundError(f"Test directory does not exist: {test_directory}")
        suite.addTests(loader.discover(str(test_directory), pattern="test_*.py"))

    result = unittest.TextTestRunner(verbosity=2).run(suite)
    client_tests = ROOT / "frontend" / "components" / "metrics_client" / "metrics.test.js"
    node_result = subprocess.run(
        [node, "--test", str(client_tests)],
        cwd=ROOT,
        check=False,
    )
    return 0 if result.wasSuccessful() and node_result.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
