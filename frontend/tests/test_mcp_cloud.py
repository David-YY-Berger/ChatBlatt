import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import requests
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
ENTRYPOINT = ROOT / "mcp_cloud" / "app.py"
PAGE = ROOT / "mcp_cloud" / "page.py"


class McpCloudTests(unittest.TestCase):
    def test_standalone_page_reuses_translated_mcp_page(self):
        with patch.dict(os.environ, {"DEPLOYMENT_SETUP": "streamlit_testing", "MCP_ENABLED": "true"}):
            page = AppTest.from_file(str(PAGE)).run(timeout=30)
            self.assertFalse(page.exception)
            self.assertEqual(page.code[0].value, "https://eitz-habina-mcp-testing.streamlit.app/")
            self.assertEqual(page.subheader[0].value, "What is an MCP?")
            page.radio[0].set_value("he").run(timeout=30)
            self.assertFalse(page.exception)
            self.assertNotEqual(page.subheader[0].value, "What is an MCP?")
            self.assertEqual(page.code[0].value, "https://eitz-habina-mcp-testing.streamlit.app/")
        with patch.dict(os.environ, {"DEPLOYMENT_SETUP": "streamlit_testing", "MCP_ENABLED": "false"}):
            page = AppTest.from_file(str(PAGE)).run(timeout=30)
            self.assertFalse(page.exception)
            self.assertTrue(page.warning)
            self.assertFalse(page.code)

    def test_research_tool_call_through_cloud_router(self):
        script = """
from unittest.mock import patch
from starlette.testclient import TestClient
import research_mcp
from mcp_cloud.app import app
from backend.monitoring import config

with patch.object(config, "redis_url", return_value=None), \
     patch.object(research_mcp, "db"), patch.object(research_mcp, "options", return_value=[]):
    with TestClient(app, base_url="http://127.0.0.1:8501") as client:
        response = client.post("/", headers={"Accept": "application/json, text/event-stream"}, json={
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "find_entities", "arguments": {"entity_type": "people", "name": "none"}},
        })
        assert response.status_code == 200, response.text
        assert not response.json()["result"]["isError"], response.text
"""
        env = os.environ.copy()
        env.update({"DEPLOYMENT_SETUP": "streamlit_testing", "MCP_ENABLED": "true"})
        result = subprocess.run(
            [sys.executable, "-c", script], cwd=ROOT, env=env,
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_streamlit_server_serves_browser_and_existing_mcp(self):
        expected_tools = {
            "find_entities", "get_entity", "search_sources", "get_source_text",
            "search_number", "list_units", "search_unit", "places_visited",
            "family_tree", "lineage_candidates", "lineage",
        }
        for setup, public_host, enabled in (
            ("streamlit_prod", "eitz-habina-mcp.streamlit.app", "true"),
            ("streamlit_testing", "eitz-habina-mcp-testing.streamlit.app", "true"),
            ("streamlit_testing", "eitz-habina-mcp-testing.streamlit.app", "false"),
        ):
            with self.subTest(setup=setup, enabled=enabled), socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
                sock.close()
                env = os.environ.copy()
                env.update({
                    "DEPLOYMENT_SETUP": setup,
                    "MCP_ENABLED": enabled,
                    "EITZ_DB_READ_ONLY": "true",
                    "GA4_API_SECRET": "",
                })
                bootstrap = """
import runpy
import sys
from backend.monitoring import config
from backend.db.DBFactory import DBFactory

def no_database():
    raise RuntimeError("Database access disabled in this test")

config.redis_url = lambda setup=None: None
DBFactory.get_prod_db_mongo = staticmethod(no_database)
DBFactory.get_population_db_mongo = staticmethod(no_database)
sys.argv = ["streamlit", *sys.argv[1:]]
runpy.run_module("streamlit", run_name="__main__")
"""
                with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as output:
                    process = subprocess.Popen(
                        [sys.executable, "-c", bootstrap, "run", str(ENTRYPOINT),
                         "--server.address=127.0.0.1", f"--server.port={port}",
                         "--server.headless=true"],
                        cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT,
                    )
                    try:
                        url = f"http://127.0.0.1:{port}/"
                        for _ in range(120):
                            if process.poll() is not None:
                                output.seek(0)
                                self.fail(f"Streamlit exited before startup:\n{output.read()}")
                            try:
                                health = requests.get(url + "_stcore/health", timeout=1)
                                if health.status_code == 200:
                                    break
                            except requests.RequestException:
                                pass
                            time.sleep(0.5)
                        else:
                            self.fail("Streamlit did not become ready")

                        headers = {"Accept": "application/json, text/event-stream", "Host": public_host}
                        def rpc(method, params):
                            return requests.post(
                                url + "?admin=true", headers=headers, timeout=30,
                                json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                            )

                        initialized = rpc("initialize", {
                            "protocolVersion": "2025-03-26", "capabilities": {},
                            "clientInfo": {"name": "test", "version": "1"},
                        })
                        if enabled == "false":
                            self.assertEqual(initialized.status_code, 503)
                            page = requests.get(url, headers={"Accept": "text/html"}, timeout=5)
                            self.assertEqual(page.status_code, 200)
                            continue
                        self.assertEqual(initialized.status_code, 200, initialized.text)
                        self.assertEqual(initialized.json()["result"]["serverInfo"]["name"], "Eitz Habina")
                        listing = rpc("tools/list", {})
                        self.assertEqual(listing.status_code, 200, listing.text)
                        self.assertEqual({tool["name"] for tool in listing.json()["result"]["tools"]}, expected_tools)
                        invalid = rpc("tools/call", {
                            "name": "search_sources", "arguments": {"text": "hello שלום"},
                        })
                        self.assertEqual(invalid.status_code, 200, invalid.text)
                        self.assertTrue(invalid.json()["result"]["isError"])
                        rejected = requests.post(url, headers={**headers, "Host": "invalid.example"},
                                                 json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
                        self.assertEqual(rejected.status_code, 421)
                        rejected_origin = requests.post(
                            url, headers={**headers, "Origin": "https://invalid.example"},
                            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                        )
                        self.assertEqual(rejected_origin.status_code, 403)
                        with requests.get(url, headers=headers, timeout=5, stream=True) as stream:
                            self.assertEqual(stream.status_code, 200)
                            self.assertIn("text/event-stream", stream.headers["Content-Type"])
                        page = requests.get(url, headers={"Accept": "text/html"}, timeout=5)
                        self.assertEqual(page.status_code, 200)
                        self.assertIn("text/html", page.headers["Content-Type"])
                    finally:
                        process.terminate()
                        try:
                            process.wait(timeout=15)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()


if __name__ == "__main__":
    unittest.main()
