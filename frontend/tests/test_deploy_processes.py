import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BASH = os.environ.get("TEST_BASH", "bash")


class DeploymentProcessTests(unittest.TestCase):
    def setUp(self):
        if os.name == "nt" and shutil.which("cygpath") is None:
            self.skipTest("Deployment shell tests on Windows require Git Bash and cygpath.")

    def run_entrypoint(self, enabled=None, setup="railway_prod"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = root / "app"
            bin_dir = root / "bin"
            (app / ".venv" / "bin").mkdir(parents=True)
            (app / "deploy").mkdir()
            bin_dir.mkdir()
            shutil.copy(ROOT / "deploy" / "nginx.conf.template", app / "deploy")

            def shell_path(path):
                if os.name == "nt":
                    return subprocess.check_output(
                        [BASH, "-c", 'cygpath -u "$1"', "test", str(path)],
                        text=True,
                    ).strip()
                return str(path)

            app_path = shell_path(app)
            config_path = shell_path(root / "nginx.conf")
            log_path = shell_path(root / "started")
            script = (ROOT / "deploy" / "start.sh").read_text()
            script = script.replace("/app", app_path).replace(
                "/tmp/eitz-nginx.conf", config_path
            )
            (root / "start.sh").write_text(script, newline="\n")

            def stub(path, name, delay):
                path.write_text(
                    f'#!/usr/bin/env bash\nprintf "%s\\n" "{name}" >> "{log_path}"\nsleep {delay}\n',
                    newline="\n",
                )
                path.chmod(0o755)

            stub(app / ".venv" / "bin" / "streamlit", "streamlit", 3)
            stub(app / ".venv" / "bin" / "python", "mcp", 3)
            stub(bin_dir / "nginx", "nginx", 1)
            env = os.environ.copy()
            for name in (
                "DB_URI", "DB_READ_ONLY_USERNAME", "DB_READ_ONLY_PASSWORD",
                "TEST_DB_URI", "TEST_DB_READ_ONLY_USERNAME", "TEST_DB_READ_ONLY_PASSWORD",
            ):
                env.pop(name, None)
            env.update({
                "DEPLOYMENT_SETUP": setup,
                "PORT": "8080",
                "PATH": str(bin_dir) + os.pathsep + env["PATH"],
            })
            prefix = "TEST_DB" if setup == "streamlit_testing" else "DB"
            env.update({
                f"{prefix}_URI": "mongodb+srv://example.invalid/",
                f"{prefix}_READ_ONLY_USERNAME": "test",
                f"{prefix}_READ_ONLY_PASSWORD": "test",
            })
            env.pop("MCP_ENABLED", None)
            if enabled is not None:
                env["MCP_ENABLED"] = enabled
            result = subprocess.run(
                [BASH, shell_path(root / "start.sh")],
                env=env, capture_output=True, text=True, timeout=15,
            )
            started = (root / "started").read_text().splitlines() if (root / "started").exists() else []
            config = (root / "nginx.conf").read_text() if (root / "nginx.conf").exists() else ""
            return result, started, config

    def test_disabled_starts_only_website_and_nginx(self):
        result, started, config = self.run_entrypoint("false")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertCountEqual(started, ["streamlit", "nginx"])
        self.assertIn("return 503;", config)
        self.assertIn("proxy_pass http://127.0.0.1:8501;", config)
        self.assertIn("MCP is disabled", result.stdout)

    def test_enabled_starts_mcp_and_preserves_routing(self):
        for enabled in (None, "true"):
            with self.subTest(enabled=enabled):
                result, started, config = self.run_entrypoint(enabled)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertCountEqual(started, ["streamlit", "mcp", "nginx"])
                self.assertIn("proxy_pass http://127.0.0.1:8502;", config)
                self.assertIn("proxy_pass http://127.0.0.1:8501;", config)

    def test_invalid_setting_fails_before_starting_children(self):
        for enabled in ("no", ""):
            with self.subTest(enabled=enabled):
                result, started, _ = self.run_entrypoint(enabled)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("MCP_ENABLED must be true or false", result.stderr)
                self.assertEqual(started, [])

    def test_testing_deployment_needs_only_test_reader(self):
        result, started, _ = self.run_entrypoint("false", setup="streamlit_testing")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertCountEqual(started, ["streamlit", "nginx"])

    def test_invalid_deployment_fails_before_starting_children(self):
        result, started, _ = self.run_entrypoint("false", setup="invalid")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Invalid DEPLOYMENT_SETUP", result.stderr)
        self.assertEqual(started, [])


if __name__ == "__main__":
    unittest.main()
