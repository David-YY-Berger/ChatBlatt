import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frontend.pages import mcp_setup


class McpSetupTests(unittest.TestCase):
    def test_page_only_shows_the_standard_server_url(self):
        streamlit = MagicMock()
        with patch.object(mcp_setup, "st", streamlit), \
             patch.dict("os.environ", {"MCP_ENABLED": "true", "DEPLOYMENT_SETUP": "railway_prod"}):
            mcp_setup.render("en")

        self.assertEqual(
            streamlit.code.call_args_list,
            [call("https://eitz-habina-prod.up.railway.app/mcp", language=None)],
        )
        rendered_text = " ".join(
            str(call.args[0])
            for name in ("markdown", "subheader", "caption")
            for call in getattr(streamlit, name).call_args_list
        )
        self.assertNotIn("admin=true", rendered_text.lower())
        self.assertIn("Try a prompt to see the full Gemini answer", rendered_text)
        self.assertIn("Full answers from the shared Gemini chats", rendered_text)
        example_expanders = streamlit.expander.call_args_list[4:]
        self.assertEqual(len(example_expanders), 7)
        self.assertTrue(
            all(call.args[0].startswith("@Eitz Habina") for call in example_expanders)
        )
        rendered_markdown = " ".join(
            str(call.args[0]) for call in streamlit.markdown.call_args_list
        )
        self.assertIn("Eitz Habina records **13 people**", rendered_markdown)
        self.assertIn("**Soulmates:**", rendered_markdown)
        self.assertIn("15. **Lost Train of Thought", rendered_markdown)
        self.assertIn("Here are the key biblical prophecies", rendered_markdown)
        self.assertIn("### Children of King David", rendered_markdown)
        self.assertIn("**Sefaria links:**", rendered_markdown)
        self.assertIn(
            "**which people are recorded as having visited Tiberias?** "
            "List the sources and briefly explain the context.",
            example_expanders[0].args[0],
        )
        self.assertTrue(
            all("**" in call.args[0] for call in example_expanders)
        )
        self.assertIn(
            "Sukkah 27a–27b ([View in Sefaria](https://www.sefaria.org/Sukkah.27a-27b))",
            rendered_markdown,
        )
        self.assertTrue(
            all(
                f"https://share.gemini.google/{chat_id}" in rendered_markdown
                for chat_id in (
                    "qVSh4WzowedW",
                    "bcizArvSiCVo",
                    "HwGJTvmIafug",
                    "AbJuQxcYd4NN",
                    "ezmiyUw5TI3S",
                    "P7ieEWnCcoLp",
                    "berPNzSE30Ni",
                )
            )
        )
        self.assertEqual(
            [
                (call.args[0], call.kwargs["anchor"])
                for call in streamlit.subheader.call_args_list
            ],
            [
                ("What is an MCP?", "what-is-mcp"),
                ("MCP at a glance", "mcp-tool-map"),
                ("Real examples", "real-examples"),
                ("Set up your own free MCP", "set-up-your-own-free-mcp"),
            ],
        )
        rendered_markdown = " ".join(
            str(call.args[0]) for call in streamlit.markdown.call_args_list
        )
        self.assertIn("[What is an MCP?](#what-is-mcp)", rendered_markdown)
        self.assertIn("[MCP at a glance](#mcp-tool-map)", rendered_markdown)
        self.assertIn("[Real examples](#real-examples)", rendered_markdown)
        self.assertIn(
            "[Set up your own free MCP](#set-up-your-own-free-mcp)",
            rendered_markdown,
        )
        streamlit.image.assert_not_called()

    def test_hebrew_content_is_rtl_and_server_url_remains_ltr(self):
        streamlit = MagicMock()
        with patch.object(mcp_setup, "st", streamlit), \
             patch.dict("os.environ", {"MCP_ENABLED": "true", "DEPLOYMENT_SETUP": "railway_prod"}):
            mcp_setup.render("he")

        style = streamlit.markdown.call_args_list[0].args[0]
        self.assertIn(".st-key-mcp_page { direction: rtl; text-align: right; }", style)
        self.assertIn('[data-testid="stCodeBlock"] { direction: ltr; text-align: left; }', style)
        self.assertIn('[data-testid="stCode"] { direction: ltr; text-align: left; }', style)
        self.assertIn('[class*="st-key-mcp_example_answer_"] { direction: ltr; text-align: left; }', style)
        self.assertEqual(
            [call.kwargs["key"] for call in streamlit.container.call_args_list],
            ["mcp_page"]
            + [f"mcp_map_{group}" for group in mcp_setup.MCP_TOOL_GROUPS]
            + [f"mcp_example_answer_{example}" for example in mcp_setup.SEFARIA_EXAMPLE_SOURCES],
        )
        self.assertEqual(streamlit.code.call_args.args[0], "https://eitz-habina-prod.up.railway.app/mcp")
        rendered_text = " ".join(
            str(call.args[0])
            for name in ("markdown", "subheader", "caption")
            for call in getattr(streamlit, name).call_args_list
        )
        self.assertIn("נסו הנחיה ופתחו כדי לראות את התשובה המלאה של Gemini", rendered_text)
        self.assertIn("התשובות המלאות מהשיחות המשותפות עם Gemini מוצגות באנגלית", rendered_text)
        rendered_markdown = " ".join(
            str(call.args[0]) for call in streamlit.markdown.call_args_list
        )
        self.assertIn("**קישורים לספריא:**", rendered_markdown)
        self.assertIn(
            "Sukkah 27a–27b ([לצפייה בספריא](https://www.sefaria.org/Sukkah.27a-27b))",
            rendered_markdown,
        )
        self.assertTrue(
            all(call.args[0].startswith("@Eitz Habina") for call in streamlit.expander.call_args_list[4:])
        )

    def test_tool_map_matches_server_and_has_translations(self):
        source = (Path(__file__).resolve().parents[2] / "research_mcp.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        server_tools = {
            node.name for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and any(
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Attribute)
                and isinstance(decorator.func.value, ast.Name)
                and decorator.func.value.id == "mcp"
                and decorator.func.attr == "tool"
                for decorator in node.decorator_list
            )
        }
        displayed_tools = [name for group in mcp_setup.MCP_TOOL_GROUPS.values() for name in group]
        self.assertEqual(len(displayed_tools), len(set(displayed_tools)))
        self.assertEqual(set(displayed_tools), server_tools)
        for lang in ("en", "he"):
            streamlit = MagicMock()
            with self.subTest(lang=lang), patch.object(mcp_setup, "st", streamlit):
                mcp_setup._render_tool_map(lang)
                tables = [c.args[0] for c in streamlit.markdown.call_args_list if c.args[0].startswith("|")]
                self.assertEqual(len(tables), len(mcp_setup.MCP_TOOL_GROUPS))
                for name in displayed_tools:
                    self.assertEqual(sum(f"`{name}` |" in table for table in tables), 1)
                    for field in ("use", "input", "output"):
                        key = f"mcp_map.{name}_{field}"
                        self.assertNotEqual(mcp_setup.get_text(key, lang), key)

    def test_page_shows_only_the_url_of_the_deployment_setup(self):
        from system_common.DeploymentSetup import MCP_URLS
        for setup, url in MCP_URLS.items():
            for lang in ("en", "he"):
                with self.subTest(setup=setup.value, lang=lang):
                    streamlit = MagicMock()
                    with patch.object(mcp_setup, "st", streamlit), \
                         patch.dict("os.environ", {"MCP_ENABLED": "true", "DEPLOYMENT_SETUP": setup.value}):
                        mcp_setup.render(lang)
                    self.assertEqual(streamlit.code.call_args_list, [call(url, language=None)])


if __name__ == "__main__":
    unittest.main()
