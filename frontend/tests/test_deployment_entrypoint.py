import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from streamlit.runtime.pages_manager import PagesManager
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from frontend import app


def _page_hash(page_name):
    return calc_hash(page_name)


@patch("backend.monitoring.audit.get_action_log", new=MagicMock())
class DeploymentEntrypointTests(unittest.TestCase):
    def test_mcp_instructions_load_in_both_languages(self):
        for lang, expected in (("en", "What is an MCP?"), ("he", "מהו MCP?")):
            with self.subTest(lang=lang):
                test_app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
                test_app._page_hash = _page_hash("mcp_setup")
                test_app.session_state["lang"] = lang
                with patch.dict(os.environ, {"MCP_ENABLED": "true", "DEPLOYMENT_SETUP": "railway_prod"}), \
                     patch.object(PagesManager, "uses_pages_directory", None):
                    test_app.run(timeout=30)
                self.assertFalse(test_app.exception)
                self.assertEqual(test_app.code[0].value, "https://eitz-habina-prod.up.railway.app/mcp")
                self.assertEqual(len(test_app.code), 1)
                self.assertEqual(test_app.subheader[0].value, expected)

    def test_mode_banners_and_single_url_on_shared_mcp_page(self):
        from system_common.DeploymentSetup import MCP_URLS, DeploymentSetup
        for lang in ("en", "he"):
            for admin in (False, True):
                for setup in DeploymentSetup:
                    testing = setup is DeploymentSetup.STREAMLIT_TESTING
                    with self.subTest(lang=lang, admin=admin, setup=setup.value):
                        test_app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
                        test_app._page_hash = _page_hash("mcp_setup")
                        test_app.session_state["lang"] = lang
                        test_app.query_params["admin"] = "true" if admin else "false"
                        with patch.dict(os.environ, {"MCP_ENABLED": "true", "DEPLOYMENT_SETUP": setup.value}), \
                             patch.object(PagesManager, "uses_pages_directory", None):
                            test_app.run(timeout=30)
                        self.assertFalse(test_app.exception)
                        warnings = [warning.value for warning in test_app.warning]
                        self.assertEqual(len(warnings), int(admin) + int(testing))
                        if admin:
                            self.assertIn(app.get_text("ui.admin_banner", lang), warnings)
                        if testing:
                            self.assertIn(app.get_text("ui.testing_banner", lang), warnings)
                        self.assertEqual([code.value for code in test_app.code], [MCP_URLS[setup]])
    def test_disabled_mcp_page_shows_unavailable_in_both_languages(self):
        for lang in ("en", "he"):
            with self.subTest(lang=lang):
                test_app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
                test_app._page_hash = _page_hash("mcp_setup")
                test_app.session_state["lang"] = lang
                with patch.dict(os.environ, {"MCP_ENABLED": "false", "DEPLOYMENT_SETUP": "railway_prod"}), \
                     patch.object(PagesManager, "uses_pages_directory", None):
                    test_app.run(timeout=30)
                self.assertFalse(test_app.exception)
                self.assertEqual(len(test_app.warning), 1)
                self.assertFalse(test_app.code)

    def test_home_load_runs_shared_app(self):
        test_app = AppTest.from_file(str(ROOT / "streamlit_app.py"))

        with patch.dict(os.environ, {"DEPLOYMENT_SETUP": "railway_prod"}), \
             patch.object(PagesManager, "uses_pages_directory", None), \
             patch.object(app.home, "render") as render:
            test_app.run(timeout=30)
            self.assertFalse(test_app.exception)
            self.assertFalse(PagesManager.uses_pages_directory)
            render.assert_called_once_with("en")

    def test_direct_page_load_runs_shared_app_before_renderer(self):
        test_app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
        test_app._page_hash = _page_hash("source_search")

        with patch.dict(os.environ, {"DEPLOYMENT_SETUP": "railway_prod"}), \
             patch.object(PagesManager, "uses_pages_directory", None), \
             patch.object(app.source_search, "render") as render:
            test_app.run(timeout=30)
            self.assertFalse(test_app.exception)
            self.assertFalse(PagesManager.uses_pages_directory)
            render.assert_called_once_with("en")


if __name__ == "__main__":
    unittest.main()
