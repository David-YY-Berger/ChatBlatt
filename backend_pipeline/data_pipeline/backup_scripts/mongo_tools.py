"""Run MongoDB Database Tools without placing connection secrets in process arguments."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from backend.common import Paths


def require_tool(name: str) -> str:
    executable = shutil.which(name)
    if executable is None:
        raise FileNotFoundError(f"{name} was not found on PATH; install MongoDB Database Tools.")
    if os.name == "nt" and sys.version_info < (3, 13):
        raise RuntimeError("Python 3.13+ is required on Windows to protect temporary credentials.")
    return executable


def run_tool(name: str, uri: str, args: list[str]) -> None:
    executable = require_tool(name)
    # mkdtemp uses mode 0700, including a restricted Windows ACL on Python 3.13+.
    with tempfile.TemporaryDirectory(prefix="chatblatt-mongo-") as directory:
        config_path = Paths.get_mongo_tool_config(directory)
        with open(config_path, "x", encoding="utf-8") as config:
            json.dump({"uri": uri}, config)
        subprocess.run([executable, f"--config={config_path}", *args], check=True)
